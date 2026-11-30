"""prevent duplicate statement uploads per user"""

from alembic import op

revision = "c8a4e1d2f901"
down_revision = "b307ec64a251"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_statement_uploads_user_hash",
        "statement_uploads",
        ["user_id", "file_hash"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_statement_uploads_user_hash", "statement_uploads", type_="unique"
    )
