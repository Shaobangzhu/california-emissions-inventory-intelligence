"""Bind an offline-verified candidate to immutable request snapshots."""

from dataclasses import dataclass

from sqlalchemy import text

# Hash complete scoped rows, including evidence and registry entries. C order
# avoids locale-dependent collation. Exclude unrelated retained versions.
_TABLES = {
    "dataset_version": "dataset=:dataset",
    "dataset_source": "dataset=:dataset",
    "source_artifact": "artifact IN (SELECT artifact FROM dataset_source WHERE dataset=:dataset)",
    "county_activity": "dataset=:dataset",
    "road_input": "dataset=:dataset",
    "region_input": "dataset=:dataset",
    "published_cell": "dataset=:dataset",
    "validation_evidence": "dataset=:dataset",
    "calculation_run": "run=:run",
    "calculation_scenario": "run=:run",
    "calculated_cell": "run=:run",
    "calculation_finding": "run=:run",
}
_PARTS = ",\n".join(
    f"""(SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text COLLATE "C")
          FROM public.{table} t WHERE {scope})"""
    for table, scope in _TABLES.items()
)
FINGERPRINT = text(f"""
SELECT encode(sha256(convert_to(jsonb_build_array({_PARTS})::text,'UTF8')),'hex')
FROM public.calculation_run r JOIN public.dataset_version v USING(dataset)
JOIN public.county_activity c USING(dataset)
WHERE dataset=:dataset AND run=:run AND r.status='VERIFIED'
 AND r.engine='prd-1' AND r.policy='decimal50-even-1' AND r.contract='riverside-1'
 AND r.edition=v.edition AND v.edition='September 2026' AND v.contract='pilot-1'
 AND v.scope='06065/2023/Section 7.9/uncontrolled primary paved road dust/PM10/PM2.5/US short tons per year'
 AND c.geoid='06065' AND c.year=2023 AND c.unit='US short tons/year'
 AND (SELECT array_agg(version_num) FROM public.alembic_version)=ARRAY['0002_estimation']::varchar[]
 AND (SELECT count(*) FROM public.calculation_scenario WHERE run=:run)=30
 AND (SELECT count(*) FROM public.calculated_cell WHERE run=:run)=480
 AND (SELECT count(*) FROM public.calculation_finding WHERE run=:run)=30
 AND current_database()='ceii_test' AND current_user='ceii_test'
 AND inet_server_port()=5432 AND current_setting('server_version_num')::int/10000=18
 AND current_setting('transaction_read_only')='on'
""")


@dataclass(frozen=True)
class Selection:
    dataset: str
    run: str
    fingerprint: str

    @property
    def version(self) -> str:
        return self.dataset + "." + self.run

    @property
    def params(self) -> dict[str, str]:
        return {"dataset": self.dataset, "run": self.run}
