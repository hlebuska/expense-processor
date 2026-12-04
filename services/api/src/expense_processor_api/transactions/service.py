from uuid import UUID

from expense_processor_db.models import Statement, StatementUpload, Transaction
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from .models import TransactionResponse


def _transactions_for_user(user_id: UUID):
    return (
        select(
            Transaction.id.label("transaction_id"),
            Transaction.statement_id,
            StatementUpload.file_name.label("statement_name"),
            Statement.upload_id,
            Transaction.booked_at,
            Transaction.amount,
            Transaction.currency,
            Transaction.description_raw.label("description"),
        )
        .join(Statement, Transaction.statement_id == Statement.id)
        .outerjoin(Statement.upload)
        .where(Statement.user_id == user_id)
    )


def list_transactions(user_id: UUID, limit: int = 100) -> list[TransactionResponse]:
    query = (
        _transactions_for_user(user_id)
        .order_by(Transaction.booked_at.desc(), Transaction.created_at.desc())
        .limit(limit)
    )
    with Session(settings.engine) as session:
        return [
            TransactionResponse.model_validate(row)
            for row in session.execute(query).mappings()
        ]


def find_transaction(transaction_id: UUID, user_id: UUID) -> TransactionResponse | None:
    query = _transactions_for_user(user_id).where(Transaction.id == transaction_id)
    with Session(settings.engine) as session:
        row = session.execute(query).mappings().one_or_none()
        return TransactionResponse.model_validate(row) if row is not None else None
