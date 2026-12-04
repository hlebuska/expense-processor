from fastapi import APIRouter, Query

from ..auth.dependencies import CurrentUser
from .models import TransactionResponse
from .service import list_transactions

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=list[TransactionResponse])
def get_transactions(
    current_user: CurrentUser,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[TransactionResponse]:
    return list_transactions(current_user.id, limit)
