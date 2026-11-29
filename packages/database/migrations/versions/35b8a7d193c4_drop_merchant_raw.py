"""drop merchant_raw from transactions"""

import sqlalchemy as sa
from alembic import op

revision = "35b8a7d193c4"
down_revision = "6eea1566f62c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("transactions", "merchant_raw")


def downgrade() -> None:
    op.add_column("transactions", sa.Column("merchant_raw", sa.Text(), nullable=True))
