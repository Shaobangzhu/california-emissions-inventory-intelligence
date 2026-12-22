"""Real PostgreSQL, artificial inputs. Never modify non-fixture versions."""

import hashlib
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from decimal import Decimal as D
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import Connection, Table, inspect, select, text
from sqlalchemy.exc import IntegrityError

from ceii import local_db
from ceii.inventory import schema as s
from ceii.inventory import storage
from ceii.inventory.analytics import SQL, analyze, query, reconcile
from ceii.inventory.normalize import Candidate, normalize
from ceii.inventory.sources import CONTEXT, Row
from ceii.local_db import connection


@pytest.fixture
def candidates(
    synthetic: tuple[dict[str, Row], dict[str, bytes]],
) -> Iterator[list[Candidate]]:
    records, raw = synthetic
    run = "synthetic-" + uuid4().hex
    for record in records.values():
        record["version"] = run
    first = normalize(records, raw, run)
    second_raw = {**raw, CONTEXT: raw[CONTEXT].replace(b'"123"', b'"246"')}

    second_records = deepcopy(records)
    second_records[CONTEXT]["sha256"] = hashlib.sha256(second_raw[CONTEXT]).hexdigest()
    other = normalize(second_records, second_raw, run)
    try:
        yield [first, other]
    finally:
        with connection(write=True) as db:
            ids = list(
                db.scalars(
                    select(s.version.c.dataset).where(
                        s.version.c.transformation == run,
                        s.version.c.dataset.in_([first.dataset, other.dataset]),
                    )
                )
            )
            for table in reversed(list(storage.tables(first))):
                db.execute(table.delete().where(table.c.dataset.in_(ids)))
            db.execute(
                s.artifact.delete().where(
                    s.artifact.c.version == run,
                    s.artifact.c.registry["agency"].astext == "Synthetic",
                )
            )


def test_migration() -> None:
    with connection() as db:
        assert db.scalar(text("select version_num from alembic_version")) == s.HEAD
        inspector = inspect(db)
        assert set(s.metadata.tables) <= set(inspector.get_table_names())
        assert len(inspector.get_foreign_keys("published_cell")) == 2
        assert (
            len(inspector.get_pk_constraint("published_cell")["constrained_columns"])
            == 4
        )
        assert len(inspector.get_check_constraints("published_cell")) >= 5
        assert "ix_cell_road" in {
            x["name"] for x in inspector.get_indexes("published_cell")
        }
    with pytest.raises(ValueError, match="ownership"):
        local_db.guard(1)


def snapshot(dataset: str) -> list[tuple[object, ...]]:
    with connection() as db:
        return [
            tuple(x)
            for x in db.execute(
                text(
                    "SELECT d.loaded_at,x.xmin::text,x.source_row FROM published_cell x JOIN dataset_version d USING (dataset) WHERE dataset=:id ORDER BY source_row"
                ),
                {"id": dataset},
            )
        ]


def test_replay_and_isolation(candidates: list[Candidate]) -> None:
    first, other = candidates
    assert storage.ingest(first)["action"] == "inserted"
    before = snapshot(first.dataset)
    assert len(before) == 16
    assert storage.ingest(first)["action"] == "identical replay"
    assert before == snapshot(first.dataset)
    assert first.dataset != other.dataset
    assert storage.ingest(other)["action"] == "inserted"
    with connection() as db:
        assert query(db, other.dataset, "q03")[0]["county_vmt"] == 246
        assert query(db, first.dataset, "q03")[0]["county_vmt"] == 123
    conflict = deepcopy(first)
    conflict.cells[0]["pm10"] = D(100)
    with pytest.raises(ValueError, match="published_cell"):
        storage.ingest(conflict)
    assert before == snapshot(first.dataset)


def test_concurrency(candidates: list[Candidate]) -> None:
    barrier = Barrier(2)

    def load(data: Candidate) -> str:
        barrier.wait(timeout=10)
        return str(storage.ingest(data)["action"])

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(load, [candidates[0]] * 2)) == [
            "identical replay",
            "inserted",
        ]
    assert len(snapshot(candidates[0].dataset)) == 16


def test_rollback(candidates: list[Candidate], monkeypatch: pytest.MonkeyPatch) -> None:
    retained, failed = candidates
    storage.ingest(retained)
    before = snapshot(retained.dataset)

    def fail(db: Connection, data: Candidate) -> None:
        assert len(query(db, data.dataset, "q06")) == 8
        raise RuntimeError("injected after inserts")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "compare", fail)
        with pytest.raises(RuntimeError, match="injected"):
            storage.ingest(failed)
    with connection() as db:
        for table in storage.tables(failed):
            assert not db.scalar(
                select(table.c.dataset).where(table.c.dataset == failed.dataset)
            )
        assert not db.scalar(
            select(s.artifact.c.artifact).where(
                s.artifact.c.sha256 == failed.sources[CONTEXT]["sha256"],
                s.artifact.c.version == failed.sources[CONTEXT]["version"],
            )
        )
        storage.compare(db, retained)
    assert before == snapshot(retained.dataset)


def test_constraints(candidates: list[Candidate]) -> None:
    first, other = candidates
    storage.ingest(first)
    with connection(write=True) as db:
        # The second version exists but has no county or dimensions.
        db.execute(s.version.insert(), other.version)
        cases: list[tuple[Table, Row]] = [
            (s.cell, {"dataset": other.dataset}),
            (s.cell, {"pm10": None}),
            (s.cell, {"pm25": 99}),
            (s.region, {"pm25": 99}),
            (s.region, {"region_fraction": 2}),
            (s.road, {"road_fraction": -1}),
            (s.road, {"road": "Other"}),
            (s.county, {"unit": "kg"}),
            (s.county, {"geoid": "6065"}),
            (s.county, {"year": 2022}),
            (s.county, {"million_vmt_year": 0}),
            (s.county, {"wet_days": 366}),
            (s.county, {"profile25": 1}),
            *[(s.cell, {"pm10": v}) for v in ["NaN", "Infinity", "-Infinity", "-1"]],
        ]
        for table, values in cases:
            with pytest.raises(IntegrityError), db.begin_nested():
                db.execute(
                    table.update()
                    .where(table.c.dataset == first.dataset)
                    .values(values)
                )
        for table, record in [
            (s.cell, first.cells[0]),
            (s.county, first.county),
            (s.region, first.regions[0]),
        ]:
            with pytest.raises(IntegrityError), db.begin_nested():
                db.execute(table.insert(), dict(record, dataset=first.dataset))


def test_reports(candidates: list[Candidate]) -> None:
    data = candidates[0]
    storage.ingest(data)
    with connection() as db:
        results = analyze(db, data.dataset)
        reconcile(data, results)
        assert [len(v) for v in results.values()] == [3, 0, 16, 8, 2, 8, 4]
        assert all(x["region_sum"] == 1 for x in results["q03"])
        assert results["q05"][0]["cell_sum"] == 40
        assert results["q05"][0]["printed"] == D("39.96")
        assert results["q05"][1]["relative_pct"] is None
        assert results["q06"][0]["contribution_pct"] == 40
        assert all(
            x["contribution_pct"] is None and x["ranking"] == 1
            for x in results["q06"][4:]
        )
        with pytest.raises(ValueError, match="Unknown dataset"):
            analyze(db, "' OR TRUE --")
        with pytest.raises(ValueError, match="Unknown report"):
            analyze(db, data.dataset, "q00")


@pytest.mark.parametrize(
    ("change", "issue"),
    [
        ("CASE WHEN source_row=2 THEN 'Unknown' ELSE road END", "unexpected"),
        ("CASE WHEN source_row=2 THEN 'Major' ELSE road END", "duplicate"),
    ],
)
def test_equal_counts_wrong_keys(
    candidates: list[Candidate], change: str, issue: str
) -> None:
    data = candidates[0]
    storage.ingest(data)
    # A test-only CTE shadows the relation. The production checks stay intact.
    fixture = (
        "WITH published_cell AS (SELECT dataset,basin,district,"
        + change
        + " AS road,pm10,CASE WHEN source_row=4 THEN NULL ELSE pm25 END AS pm25 FROM public.published_cell), "
    )
    with connection() as db:
        rows = db.execute(
            text(SQL["q02"].replace("WITH regions", fixture + "regions")),
            {"dataset": data.dataset},
        )
        assert {r.issue for r in rows} == {"missing", issue, "incomplete pair"}


def test_exceptions(candidates: list[Candidate]) -> None:
    data = candidates[0]
    storage.ingest(data)
    with connection(write=True) as db:
        match = s.cell.c.dataset == data.dataset
        db.execute(
            s.cell.update()
            .where(match, s.cell.c.source_row == 2)
            .values(pm10=9, pm10_lb_per_million_vmt=12)
        )
        db.execute(
            s.road.update()
            .where(s.road.c.dataset == data.dataset)
            .values(road_fraction=0)
        )
        issues = {
            r["issue"]
            for r in query(db, data.dataset, "q07")
            if r["category"] == "integrity"
        }
        assert issues == {"published residual", "contradictory factor", "share sum"}
        db.execute(s.cell.delete().where(match, s.cell.c.source_row == 3))
        assert len(query(db, data.dataset, "q02")) == 2
        with pytest.raises(ValueError, match="Incomplete"):
            analyze(db, data.dataset, "q05")
        db.rollback()
