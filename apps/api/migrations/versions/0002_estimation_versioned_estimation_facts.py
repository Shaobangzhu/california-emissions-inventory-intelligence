"""versioned estimation facts

Revision ID: 0002_estimation
Revises: 0001_riverside
Create Date: 2026-12-22 19:23:19.639315

"""

import os
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_estimation"
down_revision: str | Sequence[str] | None = "0001_riverside"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "calculation_run",
        sa.Column("run", sa.Text(), nullable=False),
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("edition", sa.Text(), nullable=False),
        sa.Column("engine", sa.Text(), nullable=False),
        sa.Column("contract", sa.Text(), nullable=False),
        sa.Column("policy", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column(
            "executed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "run ~ '^[a-f0-9]{64}$' AND status='VERIFIED' AND edition='September 2026'"
        ),
        sa.ForeignKeyConstraint(
            ["dataset"],
            ["county_activity.dataset"],
        ),
        sa.PrimaryKeyConstraint("run"),
        sa.UniqueConstraint("dataset", "run"),
    )
    op.create_table(
        "calculation_finding",
        sa.Column("run", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("severity", sa.Text(), nullable=False),
        sa.Column("result", sa.Text(), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Numeric(), nullable=True),
        sa.Column("unit", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "evidence > '-Infinity'::numeric AND evidence < 'Infinity'::numeric"
        ),
        sa.CheckConstraint(
            "result IN ('VERIFIED','CONSISTENT_WITH_ROUNDING','DISCREPANCY','LIMITATION','UNRESOLVED','ZERO_REFERENCE')"
        ),
        sa.CheckConstraint("severity IN ('info','warning')"),
        sa.ForeignKeyConstraint(
            ["run"],
            ["calculation_run.run"],
        ),
        sa.PrimaryKeyConstraint("run", "code"),
    )
    op.create_table(
        "calculation_scenario",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("run", sa.Text(), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("scenario", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("parameter", sa.Text(), nullable=False),
        sa.Column("parameter_unit", sa.Text(), nullable=False),
        sa.Column(
            "original",
            sa.Numeric(),
            sa.CheckConstraint("original >= 0 AND original < 'Infinity'::numeric"),
            nullable=False,
        ),
        sa.Column(
            "modified",
            sa.Numeric(),
            sa.CheckConstraint("modified >= 0 AND modified < 'Infinity'::numeric"),
            nullable=False,
        ),
        sa.Column("interpretation", sa.Text(), nullable=False),
        sa.CheckConstraint("path IN ('published_factor','engineering_equation')"),
        sa.CheckConstraint(
            "path='engineering_equation' OR scenario='baseline' OR left(scenario,3) IN ('S01','S05','S06','S07')"
        ),
        sa.CheckConstraint("scenario='baseline' OR scenario ~ '^S0[1-8]_[a-z0-9_]+$'"),
        sa.ForeignKeyConstraint(
            ["dataset", "run"],
            ["calculation_run.dataset", "calculation_run.run"],
        ),
        sa.PrimaryKeyConstraint("dataset", "run", "path", "scenario"),
    )
    op.create_table(
        "calculated_cell",
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("run", sa.Text(), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("scenario", sa.Text(), nullable=False),
        sa.Column("basin", sa.Text(), nullable=False),
        sa.Column("district", sa.Text(), nullable=False),
        sa.Column("road", sa.Text(), nullable=False),
        sa.Column(
            "annual_vmt_million",
            sa.Numeric(),
            sa.CheckConstraint(
                "annual_vmt_million >= 0 AND annual_vmt_million < 'Infinity'::numeric"
            ),
            nullable=False,
        ),
        sa.Column(
            "pm10_lb_per_million_vmt",
            sa.Numeric(),
            sa.CheckConstraint(
                "pm10_lb_per_million_vmt >= 0 AND pm10_lb_per_million_vmt < 'Infinity'::numeric"
            ),
            nullable=False,
        ),
        sa.Column(
            "pm10",
            sa.Numeric(),
            sa.CheckConstraint("pm10 >= 0 AND pm10 < 'Infinity'::numeric"),
            nullable=False,
        ),
        sa.Column(
            "pm25",
            sa.Numeric(),
            sa.CheckConstraint("pm25 >= 0 AND pm25 < 'Infinity'::numeric"),
            nullable=False,
        ),
        sa.CheckConstraint("pm25 <= pm10"),
        sa.ForeignKeyConstraint(
            ["dataset", "basin", "district", "road"],
            [
                "published_cell.dataset",
                "published_cell.basin",
                "published_cell.district",
                "published_cell.road",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["dataset", "run", "path", "scenario"],
            [
                "calculation_scenario.dataset",
                "calculation_scenario.run",
                "calculation_scenario.path",
                "calculation_scenario.scenario",
            ],
        ),
        sa.PrimaryKeyConstraint(
            "dataset", "run", "path", "scenario", "basin", "district", "road"
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    if not os.environ.get("COMPOSE_PROJECT_NAME", "").startswith("ceii02reversal"):
        raise RuntimeError("Downgrade requires an isolated reversal project")
    op.drop_table("calculated_cell")
    op.drop_table("calculation_scenario")
    op.drop_table("calculation_finding")
    op.drop_table("calculation_run")
