"""add statement uploads"""

from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision = "9a1b2c3d4e5f"
down_revision = "35b8a7d193c4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "statement_uploads",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("file_key", sa.String(length=1024), nullable=False),
        sa.Column("file_hash", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_statement_uploads_file_hash"),
        "statement_uploads",
        ["file_hash"],
        unique=False,
    )
    op.add_column("statements", sa.Column("upload_id", sa.Uuid(), nullable=True))
    connection = op.get_bind()
    existing_statements = connection.execute(
        sa.text("SELECT id, file_key, file_hash, status, uploaded_at FROM statements")
    ).mappings()
    for statement in existing_statements:
        upload_id = uuid4()
        connection.execute(
            sa.text(
                "INSERT INTO statement_uploads "
                "(id, file_key, file_hash, status, uploaded_at) "
                "VALUES (:id, :file_key, :file_hash, :status, :uploaded_at)"
            ),
            {
                "id": upload_id,
                "file_key": statement["file_key"],
                "file_hash": statement["file_hash"],
                "status": statement["status"],
                "uploaded_at": statement["uploaded_at"],
            },
        )
        connection.execute(
            sa.text("UPDATE statements SET upload_id = :upload_id WHERE id = :id"),
            {"upload_id": upload_id, "id": statement["id"]},
        )
    op.create_foreign_key(
        "fk_statements_upload_id_statement_uploads",
        "statements",
        "statement_uploads",
        ["upload_id"],
        ["id"],
    )
    op.create_index(
        op.f("ix_statements_upload_id"), "statements", ["upload_id"], unique=True
    )
    op.drop_index(op.f("ix_statements_file_hash"), table_name="statements")
    op.drop_column("statements", "file_key")
    op.drop_column("statements", "file_hash")
    op.drop_column("statements", "period_start")
    op.drop_column("statements", "period_end")
    op.drop_column("statements", "parser_type")
    op.drop_column("statements", "parser_version")
    op.drop_column("transactions", "categorizer_version")
    op.create_index(
        op.f("ix_statement_uploads_status"),
        "statement_uploads",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.add_column(
        "transactions", sa.Column("categorizer_version", sa.String(length=100))
    )
    op.add_column("statements", sa.Column("parser_version", sa.String(length=100)))
    op.add_column("statements", sa.Column("parser_type", sa.String(length=100)))
    op.add_column("statements", sa.Column("period_end", sa.Date()))
    op.add_column("statements", sa.Column("period_start", sa.Date()))
    op.add_column("statements", sa.Column("file_key", sa.String(length=1024)))
    op.add_column("statements", sa.Column("file_hash", sa.String(length=128)))
    connection = op.get_bind()
    connection.execute(
        sa.text(
            "UPDATE statements SET file_key = uploads.file_key, "
            "file_hash = uploads.file_hash FROM statement_uploads AS uploads "
            "WHERE statements.upload_id = uploads.id"
        )
    )
    op.create_index(
        op.f("ix_statements_file_hash"), "statements", ["file_hash"], unique=False
    )
    op.drop_index(op.f("ix_statements_upload_id"), table_name="statements")
    op.drop_constraint(
        "fk_statements_upload_id_statement_uploads", "statements", type_="foreignkey"
    )
    op.drop_column("statements", "upload_id")
    op.drop_index(op.f("ix_statement_uploads_status"), table_name="statement_uploads")
    op.drop_index(
        op.f("ix_statement_uploads_file_hash"), table_name="statement_uploads"
    )
    op.drop_table("statement_uploads")
