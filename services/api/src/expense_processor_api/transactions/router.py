from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from ..auth.dependencies import CurrentUser
from .models import TransactionResponse
from .service import find_transaction, list_transactions

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=list[TransactionResponse])
def get_transactions(
    current_user: CurrentUser,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[TransactionResponse]:
    return list_transactions(current_user.id, limit)


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: UUID, current_user: CurrentUser
) -> TransactionResponse:
    transaction = find_transaction(transaction_id, current_user.id)
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    return transaction
