"""add upload owners"""

import sqlalchemy as sa
from alembic import op

revision = "4f82d1c7a903"
down_revision = "9a1b2c3d4e5f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("statement_uploads", sa.Column("user_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_statement_uploads_user_id_users",
        "statement_uploads",
        "users",
        ["user_id"],
        ["id"],
    )
    op.create_index(
        op.f("ix_statement_uploads_user_id"),
        "statement_uploads",
        ["user_id"],
        unique=False,
    )
    op.execute(
        sa.text(
            "UPDATE statement_uploads AS uploads "
            "SET user_id = statements.user_id "
            "FROM statements "
            "WHERE statements.upload_id = uploads.id"
        )
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_statement_uploads_user_id"), table_name="statement_uploads")
    op.drop_constraint(
        "fk_statement_uploads_user_id_users", "statement_uploads", type_="foreignkey"
    )
    op.drop_column("statement_uploads", "user_id")
