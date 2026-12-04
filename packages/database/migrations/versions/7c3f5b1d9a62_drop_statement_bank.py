import sqlalchemy as sa
from alembic import op

revision = "7c3f5b1d9a62"
down_revision = "2d4f8b6a1c30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("statements", "bank")


def downgrade() -> None:
    op.add_column(
        "statements",
        sa.Column(
            "bank", sa.String(length=255), nullable=False, server_default="Unknown bank"
        ),
    )
    op.alter_column("statements", "bank", server_default=None)
