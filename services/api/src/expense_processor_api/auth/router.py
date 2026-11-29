# TODO: Implement authentication endpoints and JWT handling.

from fastapi import APIRouter, HTTPException

from .models import LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register")
def register(request: RegisterRequest) -> None:
    raise HTTPException(status_code=501, detail="Not implemented")


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest) -> TokenResponse:
    raise HTTPException(status_code=501, detail="Not implemented")
