"""Authentication (who are you?) and role-based authorization (what may you do?)."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import Role

ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(hours=8)
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


# Compared when the email is unknown, so response time does not reveal which emails exist.
UNKNOWN_USER_HASH = hash_password("unknown-user")


def verify_password(password: str, user: User | None) -> bool:
    encoded = password.encode()
    if len(encoded) > 72:  # bcrypt raises an error above 72 bytes.
        return False
    stored = user.hashed_password if user else UNKNOWN_USER_HASH
    return bcrypt.checkpw(encoded, stored.encode()) and user is not None


def create_token(user: User) -> str:
    claims = {"sub": str(user.id), "exp": datetime.now(UTC) + TOKEN_LIFETIME}
    return jwt.encode(claims, settings.jwt_secret, algorithm=ALGORITHM)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    user = None
    if credentials:
        try:
            claims = jwt.decode(
                credentials.credentials,
                settings.jwt_secret,
                algorithms=[ALGORITHM],
                options={"require": ["exp", "sub"]},
            )
            user = db.get(User, int(claims["sub"]))
        except jwt.InvalidTokenError:
            pass
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_role(role: Role) -> Callable[[User], User]:
    """Build a dependency that lets only one role use an endpoint."""

    def check(user: Annotated[User, Depends(get_current_user)]) -> User:
        # The role comes from the database, not the token, so a role change applies at once.
        if user.role != role:
            raise HTTPException(status.HTTP_403_FORBIDDEN, f"Only an {role} can do this.")
        return user

    return check


Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
Evaluator = Annotated[User, Depends(require_role("evaluator"))]
