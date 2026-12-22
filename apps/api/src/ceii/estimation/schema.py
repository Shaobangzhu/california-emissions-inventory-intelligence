"""Relational calculation facts. No published masses or aggregated results copied."""

import sqlalchemy as sa

from ceii.inventory.schema import key, metadata, number, pair, string

run = sa.Table(
    "calculation_run",
    metadata,
    key("run"),
    string("dataset"),
    string("edition"),
    string("engine"),
    string("contract"),
    string("policy"),
    string("status"),
    sa.Column(
        "executed_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    ),
    sa.UniqueConstraint("dataset", "run"),
    sa.ForeignKeyConstraint(["dataset"], ["county_activity.dataset"]),
    sa.CheckConstraint(
        "run ~ '^[a-f0-9]{64}$' AND status='VERIFIED' AND edition='September 2026'"
    ),
)

execution = sa.Table(
    "calculation_scenario",
    metadata,
    key("dataset"),
    key("run"),
    key("path"),
    key("scenario"),
    string("title"),
    string("parameter"),
    string("parameter_unit"),
    number("original"),
    number("modified"),
    string("interpretation"),
    sa.ForeignKeyConstraint(
        ["dataset", "run"], ["calculation_run.dataset", "calculation_run.run"]
    ),
    sa.CheckConstraint("path IN ('published_factor','engineering_equation')"),
    sa.CheckConstraint("scenario='baseline' OR scenario ~ '^S0[1-8]_[a-z0-9_]+$'"),
    sa.CheckConstraint(
        "path='engineering_equation' OR scenario='baseline' OR left(scenario,3) IN ('S01','S05','S06','S07')"
    ),
)

fact = sa.Table(
    "calculated_cell",
    metadata,
    key("dataset"),
    key("run"),
    key("path"),
    key("scenario"),
    key("basin"),
    key("district"),
    key("road"),
    number("annual_vmt_million"),
    number("pm10_lb_per_million_vmt"),
    *pair(),
    sa.ForeignKeyConstraint(
        ["dataset", "run", "path", "scenario"],
        [
            "calculation_scenario.dataset",
            "calculation_scenario.run",
            "calculation_scenario.path",
            "calculation_scenario.scenario",
        ],
    ),
    sa.ForeignKeyConstraint(
        ["dataset", "basin", "district", "road"],
        [
            "published_cell.dataset",
            "published_cell.basin",
            "published_cell.district",
            "published_cell.road",
        ],
    ),
)

finding = sa.Table(
    "calculation_finding",
    metadata,
    key("run"),
    key("code"),
    string("scope"),
    string("category"),
    string("severity"),
    string("result"),
    string("detail"),
    sa.Column("evidence", sa.Numeric),
    string("unit"),
    sa.ForeignKeyConstraint(["run"], ["calculation_run.run"]),
    sa.CheckConstraint("severity IN ('info','warning')"),
    sa.CheckConstraint(
        "result IN ('VERIFIED','CONSISTENT_WITH_ROUNDING','DISCREPANCY','LIMITATION','UNRESOLVED','ZERO_REFERENCE')"
    ),
    sa.CheckConstraint(
        "evidence > '-Infinity'::numeric AND evidence < 'Infinity'::numeric"
    ),
)
