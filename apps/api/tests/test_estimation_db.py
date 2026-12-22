"""PostgreSQL integration using isolated artificial versions, never pilot rows."""

import hashlib
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from decimal import Decimal as D
from decimal import localcontext
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import Connection, select
from sqlalchemy.exc import IntegrityError

from ceii.estimation import schema as s
from ceii.estimation import storage
from ceii.estimation.domain import EDITION, close
from ceii.estimation.service import Batch, Source, batch, inputs
from ceii.inventory import schema as original
from ceii.inventory import storage as inventory
from ceii.inventory.normalize import normalize
from ceii.inventory.sources import CONTEXT, METHOD, PILOT, Row
from ceii.local_db import connection


@pytest.fixture
def sources(
    synthetic: tuple[dict[str, Row], dict[str, bytes]],
) -> Iterator[list[Source]]:
    records, raw = synthetic
    label = "synthetic-" + uuid4().hex
    raw[METHOD] += label.encode()
    # An artificial zero Freeway factor and zero fine fraction exercise SQL NULLs.
    raw[PILOT] = raw[PILOT].replace(b"0.0123400,2,", b"0.0123400,0,") + b"\n"
    raw[CONTEXT] = raw[CONTEXT].replace(b'"5"', b'"15"').replace(b'"0.12"', b'"0"')
    # Distinguish synthetic artifacts even in concurrent CI processes.
    for name, item in records.items():
        item.update(
            version=EDITION,
            sha256=hashlib.sha256(raw[name]).hexdigest(),
            bytes=len(raw[name]),
        )
    examples = [
        Source(normalize(records, raw, label + suffix), ()) for suffix in ("a", "b")
    ]
    ids = [x.candidate.dataset for x in examples]
    try:
        for x in examples:
            inventory.ingest(x.candidate)
        yield examples
    finally:
        with connection(write=True) as db:
            runs = select(s.run.c.run).where(s.run.c.dataset.in_(ids))
            for t in (s.finding, s.fact, s.execution):
                db.execute(t.delete().where(t.c.run.in_(runs)))
            db.execute(s.run.delete().where(s.run.c.dataset.in_(ids)))
            for table in reversed(list(inventory.tables(examples[0].candidate))):
                db.execute(table.delete().where(table.c.dataset.in_(ids)))
            db.execute(
                original.artifact.delete().where(
                    original.artifact.c.artifact.in_(
                        [
                            a["artifact"]
                            for a in inventory.artifacts(examples[0].candidate)
                        ]
                    ),
                    original.artifact.c.registry["agency"].astext == "Synthetic",
                    ~original.artifact.c.artifact.in_(
                        select(original.lineage.c.artifact)
                    ),
                )
            )


def test_concurrent_replay(sources: list[Source]) -> None:
    barrier = Barrier(2)

    def worker(src: Source) -> Row:
        barrier.wait(timeout=10)
        return storage.persist(src)

    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = pool.map(worker, [sources[0]] * 2)
    assert sorted([a["action"], b["action"]]) == ["identical replay", "inserted"]
    assert a["run"] == b["run"]
    assert a["counts"]["calculated_cell"] == 480
    with connection() as db:
        actual = batch(db, sources[0])
        storage.verify(db, actual, a["run"])
        assert db.scalar(select(s.run.c.executed_at).where(s.run.c.run == a["run"]))


def test_calculation_rollback(
    sources: list[Source], monkeypatch: pytest.MonkeyPatch
) -> None:
    def failure(db: Connection, result: Batch, run: str) -> Row:
        assert db.scalar(select(s.fact.c.run).where(s.fact.c.run == run))
        raise RuntimeError("injected after final insert")

    monkeypatch.setattr(storage, "verify", failure)
    with pytest.raises(RuntimeError, match="injected"):
        storage.persist(sources[0])
    with connection() as db:
        assert not db.scalar(
            select(s.run.c.run).where(s.run.c.dataset == sources[0].candidate.dataset)
        )
        inventory.compare(db, sources[0].candidate)


def test_input_integrity(sources: list[Source]) -> None:
    data = sources[0].candidate
    with connection(write=True) as db:
        other = deepcopy(data)
        other.sources[CONTEXT]["version"] = "unreviewed"
        with pytest.raises(ValueError, match="September"):
            inputs(db, other)
        db.execute(
            original.evidence.delete().where(
                original.evidence.c.dataset == data.dataset
            )
        )
        with pytest.raises(ValueError, match="validation_evidence"):
            inputs(db, data)
        db.rollback()
    with connection(write=True) as db:
        db.execute(
            original.cell.update()
            .where(original.cell.c.dataset == data.dataset)
            .values(pm10_lb_per_million_vmt=4)
        )
        with pytest.raises(ValueError, match="published_cell"):
            inputs(db, data)
        db.rollback()


def test_conflict_and_constraints(sources: list[Source]) -> None:
    src = sources[0]
    run = storage.persist(src)["run"]
    with connection(write=True) as db:
        result = batch(db, src)
        sample = storage.tables(result)[s.fact][0]
        for patch in (
            {},
            {"dataset": sources[1].candidate.dataset},
            {"scenario": "S02_plus"},
            {"road": "Unknown"},
            {"pm25": "Infinity"},
            {"pm10": "-1"},
        ):
            with pytest.raises(IntegrityError), db.begin_nested():
                db.execute(s.fact.insert(), {**sample, **patch})
        db.execute(
            s.fact.delete().where(s.fact.c.run == run, s.fact.c.scenario == "S01_plus")
        )
        with pytest.raises(ValueError, match="calculated_cell"):
            storage.analyze(db, result, run)
        db.rollback()
    with connection(write=True) as db:
        db.execute(
            s.fact.update()
            .where(s.fact.c.run == run, s.fact.c.scenario == "baseline")
            .values(pm10=100)
        )
    with pytest.raises(ValueError, match="calculated_cell"):
        storage.persist(src)


def test_reports_and_isolation(sources: list[Source]) -> None:
    ids = [storage.persist(src)["run"] for src in sources]
    with connection(write=True) as db, localcontext() as ctx:
        ctx.prec = 80
        alternate = batch(db, sources[0], "synthetic-next")
        for table, rows in storage.tables(alternate).items():
            db.execute(table.insert(), rows)
        ids.append(alternate.header["run"])
        assert len(set(ids)) == 3
        for run, result in zip(
            ids, [batch(db, source) for source in sources] + [alternate], strict=True
        ):
            reports = storage.analyze(db, result, run)
            assert [len(r) for r in reports.values()] == [
                1500,
                120,
                16,
                56,
                len(result.checks),
            ]
            assert all(
                r["run"] == run and r["dataset"] == result.header["dataset"]
                for rows in reports.values()
                for r in rows
            )
            estimates = {(e.path, c.scenario): e for c, e in result.executions}
            for row in reports["q08"]:
                e = estimates[row["path"], row["scenario"]]
                group = [
                    c
                    for c in e.cells
                    if (not row["road"] or c.road == row["road"])
                    and (
                        not row["basin"]
                        or c.region == row["basin"] + "/" + row["district"]
                    )
                ]
                expected = sum(
                    (c.pm10 if row["pollutant"] == "PM10" else c.pm25 for c in group),
                    D(0),
                )
                assert row["mass"] == expected
                if row["county_mass"] == 0:
                    assert row["contribution_pct"] is None
                assert row["annual_vmt_million"] == sum(
                    c.annual_vmt_million for c in group
                )
                assert close(
                    row["county_mass"],
                    e.county.pm10 if row["pollutant"] == "PM10" else e.county.pm25,
                )
            for row in reports["q09"]:
                assert row["signed"] == row["calculated"] - row["reference"]
                if row["pollutant"] == "PM2.5":
                    assert row["zero_reference"] and row["relative_pct"] is None
                elif not row["basin"] and not row["road"]:
                    assert row["reference"] == (
                        D("39.96") if row["basis"] == "printed totals" else D(40)
                    )
            for row in reports["q10"]:
                assert row["signed"] == row["equation"] - row["published"]
                if row["road"] == "Freeway":
                    assert (
                        row["published"] == 0
                        and row["relative_pct"] is None
                        and row["zero_reference"]
                    )
                    continue
                assert row["published"] == 2 + (
                    "Freeway",
                    "Major",
                    "Collector",
                    "Local",
                ).index(row["road"])
            for row in reports["q11"]:
                if row["pollutant"] == "PM2.5":
                    assert row["relative_pct"] is None and row["zero_reference"]
                assert row["applicable"] and row["baseline"] == "baseline"
                assert row["absolute"] == abs(row["mass"] - row["reference"])
                for name, key in (("mass", row["scenario"]), ("reference", "baseline")):
                    expected_county = estimates[row["path"], key].county
                    assert close(
                        row[name],
                        expected_county.pm10
                        if row["pollutant"] == "PM10"
                        else expected_county.pm25,
                    )
            assert {r["result"] for r in reports["q12"]} >= {
                "LIMITATION",
                "ZERO_REFERENCE",
                "CONSISTENT_WITH_ROUNDING",
                "VERIFIED",
            }
            with pytest.raises(ValueError, match="Run"):
                storage.analyze(
                    db, result, next(other for other in ids if other != run)
                )
            with pytest.raises(ValueError, match="Unknown"):
                storage.analyze(db, result, run, "q07")
        db.rollback()
