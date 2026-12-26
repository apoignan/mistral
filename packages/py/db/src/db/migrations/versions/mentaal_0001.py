from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "mentaal_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mentaal_results",
        sa.Column("source_url", sa.String(), nullable=False),
        sa.Column("patient_url", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("content", sa.String(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("source_url"),
    )
    op.create_index(op.f("ix_mentaal_results_patient_url"), "mentaal_results", ["patient_url"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_mentaal_results_patient_url"), table_name="mentaal_results")
    op.drop_table("mentaal_results")
