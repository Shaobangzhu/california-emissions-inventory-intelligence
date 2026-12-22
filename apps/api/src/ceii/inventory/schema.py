"""The pilot dataset key functionally determines county, year and units."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

metadata = sa.MetaData()
PREVIOUS = "0001_riverside"
HEAD = "0002_estimation"


def string(name: str) -> sa.Column[str]:
    return sa.Column(name, sa.Text, nullable=False)


def key(name: str) -> sa.Column[str]:
    return sa.Column(name, sa.Text, primary_key=True)


def dataset_key() -> sa.Column[str]:
    return sa.Column(
        "dataset", sa.Text, sa.ForeignKey("dataset_version.dataset"), primary_key=True
    )


def number(
    name: str, *, positive: bool = False, fraction: bool = False
) -> sa.Column[object]:
    op = ">" if positive else ">="
    limit = "<= 1" if fraction else "< 'Infinity'::numeric"
    return sa.Column(
        name,
        sa.Numeric,
        sa.CheckConstraint(f"{name} {op} 0 AND {name} {limit}"),
        nullable=False,
    )


def pair() -> list[sa.Column[object] | sa.CheckConstraint]:
    return [number("pm10"), number("pm25"), sa.CheckConstraint("pm25 <= pm10")]


artifact = sa.Table(
    "source_artifact",
    metadata,
    key("artifact"),
    string("path"),
    string("version"),
    string("sha256"),
    sa.Column("parent", sa.Text, sa.ForeignKey("source_artifact.artifact")),
    sa.Column("registry", JSONB, nullable=False),
    sa.CheckConstraint("sha256 ~ '^[a-f0-9]{64}$' AND artifact ~ '^[a-f0-9]{64}$'"),
    sa.CheckConstraint("parent IS NULL OR parent <> artifact"),
    sa.UniqueConstraint("path", "version", "sha256"),
)
version = sa.Table(
    "dataset_version",
    metadata,
    key("dataset"),
    string("edition"),
    string("scope"),
    string("contract"),
    string("transformation"),
    sa.Column(
        "loaded_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    ),
    sa.CheckConstraint("dataset ~ '^[a-f0-9]{64}$'"),
)
lineage = sa.Table(
    "dataset_source",
    metadata,
    dataset_key(),
    key("role"),
    sa.Column(
        "artifact", sa.Text, sa.ForeignKey("source_artifact.artifact"), nullable=False
    ),
    sa.CheckConstraint("role IN ('method','pilot','context')"),
    sa.UniqueConstraint("dataset", "artifact"),
)
county = sa.Table(
    "county_activity",
    metadata,
    dataset_key(),
    string("geoid"),
    string("county"),
    sa.Column("year", sa.Integer, nullable=False),
    string("unit"),
    number("million_vmt_year", positive=True),
    number("wet_days"),
    number("tons", positive=True),
    number("k", positive=True),
    number("days", positive=True),
    number("profile10", positive=True, fraction=True),
    number("profile25", fraction=True),
    sa.CheckConstraint(
        "geoid ~ '^[0-9]{5}$' AND geoid='06065' AND county='Riverside' AND year=2023"
    ),
    sa.CheckConstraint("days = 365 AND wet_days <= days AND profile25 <= profile10"),
    sa.CheckConstraint("unit='US short tons/year'"),
)
road = sa.Table(
    "road_input",
    metadata,
    key("dataset"),
    key("road"),
    number("road_fraction", fraction=True),
    number("silt_g_m2"),
    sa.ForeignKeyConstraint(["dataset"], ["county_activity.dataset"]),
    sa.CheckConstraint("road IN ('Freeway','Major','Collector','Local')"),
)
region = sa.Table(
    "region_input",
    metadata,
    key("dataset"),
    key("basin"),
    key("district"),
    number("region_fraction", fraction=True),
    *pair(),
    sa.ForeignKeyConstraint(["dataset"], ["county_activity.dataset"]),
    sa.CheckConstraint(
        "(basin,district) IN (('MD','MOJ'),('MD','SC'),('SC','SC'),('SS','SC'))"
    ),
)
cell = sa.Table(
    "published_cell",
    metadata,
    key("dataset"),
    key("basin"),
    key("district"),
    key("road"),
    number("pm10_lb_per_million_vmt"),
    *pair(),
    string("pages"),
    sa.Column("source_row", sa.Integer, nullable=False),
    sa.CheckConstraint("source_row BETWEEN 2 AND 17"),
    sa.UniqueConstraint("dataset", "source_row"),
    sa.ForeignKeyConstraint(
        ["dataset", "road"], ["road_input.dataset", "road_input.road"]
    ),
    sa.ForeignKeyConstraint(
        ["dataset", "basin", "district"],
        ["region_input.dataset", "region_input.basin", "region_input.district"],
    ),
)
sa.Index("ix_cell_road", cell.c.dataset, cell.c.road)
evidence = sa.Table(
    "validation_evidence",
    metadata,
    dataset_key(),
    key("code"),
    string("status"),
    string("detail"),
    sa.CheckConstraint("status IN ('pass','limitation','unresolved')"),
)
