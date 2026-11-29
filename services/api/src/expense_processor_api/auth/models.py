from pydantic import BaseModel


class RegisterRequest(BaseModel):
    email: str
    password: str
    base_currency: str


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
