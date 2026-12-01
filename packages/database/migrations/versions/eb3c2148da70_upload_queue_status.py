"""distinguish uploads awaiting queue acknowledgement"""

from alembic import op

revision = "eb3c2148da70"
down_revision = "ed2f6a8c1b40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        UPDATE statement_uploads AS u
        SET status = 'awaiting_queue'
        WHERE u.status = 'queued' AND NOT EXISTS (
            SELECT 1 FROM outbox_events AS e
            WHERE e.message_key = u.id::text AND e.status = 'published'
              AND e.payload->>'event_type' = 'statement.uploaded'
        )
    """)


def downgrade() -> None:
    op.execute(
        "UPDATE statement_uploads SET status = 'queued' WHERE status = 'awaiting_queue'"
    )
