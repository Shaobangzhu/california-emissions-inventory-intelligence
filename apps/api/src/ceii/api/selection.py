"""Bind an offline-verified candidate to immutable request snapshots."""

from dataclasses import dataclass

from sqlalchemy import text

# Hash complete scoped rows, including evidence and registry entries. C order
# avoids locale-dependent collation. Exclude unrelated retained versions.
SCOPES = {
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
    for table, scope in SCOPES.items()
)
_SCIENTIFIC = f"""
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
 AND inet_server_port()=5432 AND current_setting('server_version_num')::int/10000=18
"""
_READ_ONLY = " AND current_setting('transaction_read_only')='on'"
FINGERPRINT = text(
    _SCIENTIFIC
    + _READ_ONLY
    + " AND current_database()='ceii_test' AND current_user='ceii_test'"
)
OWNER_FINGERPRINT = text(
    _SCIENTIFIC + " AND current_database()='ceii_prod' AND current_user='ceii_owner'"
)
DEMO_IDENTITY = """
 current_database()='ceii_prod' AND current_user='ceii_api' AND session_user='ceii_api'
 AND inet_server_port()=5432 AND current_setting('server_version_num')::int/10000=18
 AND current_setting('default_transaction_read_only')='on'
 AND pg_get_userbyid((SELECT datdba FROM pg_database WHERE datname=current_database()))='ceii_owner'
 AND NOT has_database_privilege(current_database(),'CREATE,TEMP')
 AND NOT has_schema_privilege('public','CREATE')
 AND NOT EXISTS (SELECT FROM pg_roles WHERE rolname=current_user AND
    (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls))
 AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member=current_user::regrole)
 AND NOT EXISTS (SELECT FROM pg_class WHERE relnamespace='public'::regnamespace AND relkind='r' AND
    (pg_get_userbyid(relowner) <> 'ceii_owner' OR has_table_privilege(
       oid,'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER,MAINTAIN')))
"""
DEMO_FINGERPRINT = text(_SCIENTIFIC + _READ_ONLY + " AND " + DEMO_IDENTITY)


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
