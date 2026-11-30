"""add upload file name"""

import sqlalchemy as sa
from alembic import op

revision = "b307ec64a251"
down_revision = "4f82d1c7a903"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "statement_uploads",
        sa.Column(
            "file_name",
            sa.String(length=1024),
            nullable=False,
            server_default=sa.text("'statement.pdf'"),
        ),
    )
    op.alter_column("statement_uploads", "file_name", server_default=None)


def downgrade() -> None:
    op.drop_column("statement_uploads", "file_name")
