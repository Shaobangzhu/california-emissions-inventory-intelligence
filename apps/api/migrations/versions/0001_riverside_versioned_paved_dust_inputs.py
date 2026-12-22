"""versioned paved dust inputs

Revision ID: 0001_riverside
Revises:
Create Date: 2026-12-22 18:30:27.974451

"""

import os
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001_riverside"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "dataset_version",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("edition", sa.Text(), nullable=False),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.Column("contract", sa.Text(), nullable=False),
        sa.Column("transformation", sa.Text(), nullable=False),
        sa.Column(
            "loaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("dataset ~ '^[a-f0-9]{64}$'"),
        sa.PrimaryKeyConstraint("dataset"),
    )
    op.create_table(
        "source_artifact",
        sa.Column("artifact", sa.Text(), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("parent", sa.Text(), nullable=True),
        sa.Column("registry", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.CheckConstraint("sha256 ~ '^[a-f0-9]{64}$' AND artifact ~ '^[a-f0-9]{64}$'"),
        sa.CheckConstraint("parent IS NULL OR parent <> artifact"),
        sa.ForeignKeyConstraint(
            ["parent"],
            ["source_artifact.artifact"],
        ),
        sa.PrimaryKeyConstraint("artifact"),
        sa.UniqueConstraint("path", "version", "sha256"),
    )
    op.create_table(
        "county_activity",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("geoid", sa.Text(), nullable=False),
        sa.Column("county", sa.Text(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("unit", sa.Text(), nullable=False),
        sa.Column("million_vmt_year", sa.Numeric(), nullable=False),
        sa.CheckConstraint(
            "million_vmt_year > 0 AND million_vmt_year < 'Infinity'::numeric"
        ),
        sa.Column("wet_days", sa.Numeric(), nullable=False),
        sa.CheckConstraint("wet_days >= 0 AND wet_days < 'Infinity'::numeric"),
        sa.Column("tons", sa.Numeric(), nullable=False),
        sa.CheckConstraint("tons > 0 AND tons < 'Infinity'::numeric"),
        sa.Column("k", sa.Numeric(), nullable=False),
        sa.CheckConstraint("k > 0 AND k < 'Infinity'::numeric"),
        sa.Column("days", sa.Numeric(), nullable=False),
        sa.CheckConstraint("days > 0 AND days < 'Infinity'::numeric"),
        sa.Column("profile10", sa.Numeric(), nullable=False),
        sa.CheckConstraint("profile10 > 0 AND profile10 <= 1"),
        sa.Column("profile25", sa.Numeric(), nullable=False),
        sa.CheckConstraint("profile25 >= 0 AND profile25 <= 1"),
        sa.CheckConstraint(
            "geoid ~ '^[0-9]{5}$' AND geoid='06065' AND county='Riverside' AND year=2023"
        ),
        sa.CheckConstraint("unit='US short tons/year'"),
        sa.CheckConstraint(
            "days = 365 AND wet_days <= days AND profile25 <= profile10"
        ),
        sa.ForeignKeyConstraint(
            ["dataset"],
            ["dataset_version.dataset"],
        ),
        sa.PrimaryKeyConstraint("dataset"),
    )
    op.create_table(
        "dataset_source",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("artifact", sa.Text(), nullable=False),
        sa.CheckConstraint("role IN ('method','pilot','context')"),
        sa.ForeignKeyConstraint(
            ["artifact"],
            ["source_artifact.artifact"],
        ),
        sa.ForeignKeyConstraint(
            ["dataset"],
            ["dataset_version.dataset"],
        ),
        sa.PrimaryKeyConstraint("dataset", "role"),
        sa.UniqueConstraint("dataset", "artifact"),
    )
    op.create_table(
        "validation_evidence",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.CheckConstraint("status IN ('pass','limitation','unresolved')"),
        sa.ForeignKeyConstraint(
            ["dataset"],
            ["dataset_version.dataset"],
        ),
        sa.PrimaryKeyConstraint("dataset", "code"),
    )
    op.create_table(
        "region_input",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("basin", sa.Text(), nullable=False),
        sa.Column("district", sa.Text(), nullable=False),
        sa.Column("region_fraction", sa.Numeric(), nullable=False),
        sa.CheckConstraint("region_fraction >= 0 AND region_fraction <= 1"),
        sa.Column("pm10", sa.Numeric(), nullable=False),
        sa.CheckConstraint("pm10 >= 0 AND pm10 < 'Infinity'::numeric"),
        sa.Column("pm25", sa.Numeric(), nullable=False),
        sa.CheckConstraint("pm25 >= 0 AND pm25 < 'Infinity'::numeric"),
        sa.CheckConstraint(
            "(basin,district) IN (('MD','MOJ'),('MD','SC'),('SC','SC'),('SS','SC'))"
        ),
        sa.CheckConstraint("pm25 <= pm10"),
        sa.ForeignKeyConstraint(
            ["dataset"],
            ["county_activity.dataset"],
        ),
        sa.PrimaryKeyConstraint("dataset", "basin", "district"),
    )
    op.create_table(
        "road_input",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("road", sa.Text(), nullable=False),
        sa.Column("road_fraction", sa.Numeric(), nullable=False),
        sa.CheckConstraint("road_fraction >= 0 AND road_fraction <= 1"),
        sa.Column("silt_g_m2", sa.Numeric(), nullable=False),
        sa.CheckConstraint("silt_g_m2 >= 0 AND silt_g_m2 < 'Infinity'::numeric"),
        sa.CheckConstraint("road IN ('Freeway','Major','Collector','Local')"),
        sa.ForeignKeyConstraint(
            ["dataset"],
            ["county_activity.dataset"],
        ),
        sa.PrimaryKeyConstraint("dataset", "road"),
    )
    op.create_table(
        "published_cell",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("basin", sa.Text(), nullable=False),
        sa.Column("district", sa.Text(), nullable=False),
        sa.Column("road", sa.Text(), nullable=False),
        sa.Column("pm10_lb_per_million_vmt", sa.Numeric(), nullable=False),
        sa.CheckConstraint(
            "pm10_lb_per_million_vmt >= 0 AND pm10_lb_per_million_vmt < 'Infinity'::numeric"
        ),
        sa.Column("pm10", sa.Numeric(), nullable=False),
        sa.CheckConstraint("pm10 >= 0 AND pm10 < 'Infinity'::numeric"),
        sa.Column("pm25", sa.Numeric(), nullable=False),
        sa.CheckConstraint("pm25 >= 0 AND pm25 < 'Infinity'::numeric"),
        sa.Column("pages", sa.Text(), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.CheckConstraint("pm25 <= pm10"),
        sa.CheckConstraint("source_row BETWEEN 2 AND 17"),
        sa.ForeignKeyConstraint(
            ["dataset", "basin", "district"],
            ["region_input.dataset", "region_input.basin", "region_input.district"],
        ),
        sa.ForeignKeyConstraint(
            ["dataset", "road"],
            ["road_input.dataset", "road_input.road"],
        ),
        sa.PrimaryKeyConstraint("dataset", "basin", "district", "road"),
        sa.UniqueConstraint("dataset", "source_row"),
    )
    op.create_index("ix_cell_road", "published_cell", ["dataset", "road"], unique=False)


def downgrade() -> None:
    """Reverse only on a designated disposable project."""
    if not os.environ.get("COMPOSE_PROJECT_NAME", "").startswith("ceii02reversal"):
        raise RuntimeError("Downgrade requires an isolated reversal project")
    op.drop_index("ix_cell_road", table_name="published_cell")
    op.drop_table("published_cell")
    op.drop_table("road_input")
    op.drop_table("region_input")
    op.drop_table("validation_evidence")
    op.drop_table("dataset_source")
    op.drop_table("county_activity")
    op.drop_table("source_artifact")
    op.drop_table("dataset_version")
