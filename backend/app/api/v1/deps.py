from typing import Annotated
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.core.security import decode_access_token
from app.core.exceptions import AppException
from app.repositories.user_repository import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    payload = decode_access_token(token)
    if not payload or payload.get("type") != "access":
        raise AppException("Invalid or expired token", status_code=401)

    repo = UserRepository(db)
    user = await repo.get_by_id(payload["sub"])
    if not user or not user.is_active:
        raise AppException("User not found or inactive", status_code=401)
    return user


def require_roles(*allowed_roles: str):
    async def checker(current_user=Depends(get_current_user)):
        user_roles = {r.name for r in current_user.roles}
        if not user_roles.intersection(allowed_roles):
            raise AppException("Insufficient permissions", status_code=403)
        return current_user
    return checker