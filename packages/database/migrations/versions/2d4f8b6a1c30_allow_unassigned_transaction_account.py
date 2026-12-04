import sqlalchemy as sa
from alembic import op

revision = "2d4f8b6a1c30"
down_revision = "eb3c2148da70"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "transactions", "account_id", existing_type=sa.Uuid(), nullable=True
    )


def downgrade() -> None:
    op.alter_column(
        "transactions", "account_id", existing_type=sa.Uuid(), nullable=False
    )
