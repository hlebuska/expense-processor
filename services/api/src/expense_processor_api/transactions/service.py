from uuid import UUID

from expense_processor_db.models import Statement, StatementUpload, Transaction
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from .models import TransactionResponse


def list_transactions(user_id: UUID, limit: int = 100) -> list[TransactionResponse]:
    with Session(settings.engine) as session:
        rows = session.execute(
            select(Transaction, Statement.upload_id, StatementUpload.file_name)
            .join(Statement, Transaction.statement_id == Statement.id)
            .outerjoin(Statement.upload)
            .where(Statement.user_id == user_id)
            .order_by(Transaction.booked_at.desc(), Transaction.created_at.desc())
            .limit(limit)
        )
        return [
            TransactionResponse(
                transaction_id=transaction.id,
                statement_id=transaction.statement_id,
                statement_name=statement_name,
                upload_id=upload_id,
                booked_at=transaction.booked_at,
                amount=transaction.amount,
                currency=transaction.currency,
                description=transaction.description_raw,
            )
            for transaction, upload_id, statement_name in rows
        ]
