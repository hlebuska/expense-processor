from typing import Annotated

from expense_processor_db.models import User
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from .service import verify_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    user_id = verify_access_token(credentials.credentials)
    if user_id is None:
        raise unauthorized

    with Session(settings.engine) as session:
        user = session.scalar(select(User).where(User.id == user_id))
        if user is None:
            raise unauthorized
        session.expunge(user)
        return user


CurrentUser = Annotated[User, Depends(get_current_user)]
