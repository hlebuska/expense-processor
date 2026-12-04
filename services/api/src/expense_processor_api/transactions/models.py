from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class TransactionResponse(BaseModel):
    transaction_id: UUID
    statement_id: UUID
    statement_name: str | None
    upload_id: UUID | None
    booked_at: date
    amount: Decimal
    currency: str
    description: str
