from datetime import datetime, timezone
from app.core.exceptions import AppException
from app.core.security import (
    hash_password, verify_password, create_access_token,
    create_refresh_token, hash_token, create_email_token, decode_email_token,
)
from app.repositories.user_repository import UserRepository
from app.schemas.auth import UserRegisterRequest, UserLoginRequest, TokenResponse


class AuthService:
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    async def register(self, data: UserRegisterRequest):
        existing = await self.user_repo.get_by_email(data.email)
        if existing:
            raise AppException("Email already registered", status_code=409)

        hashed_pw = hash_password(data.password)
        user = await self.user_repo.create(data.email, hashed_pw, data.full_name)

        verify_token = create_email_token(user.email, purpose="verify_email")
        return user, verify_token

    async def login(self, data: UserLoginRequest) -> TokenResponse:
        user = await self.user_repo.get_by_email(data.email)
        if not user or not user.hashed_password or not verify_password(data.password, user.hashed_password):
            raise AppException("Invalid email or password", status_code=401)
        if not user.is_active:
            raise AppException("Account is disabled", status_code=403)

        return await self._issue_tokens(user)

    async def _issue_tokens(self, user) -> TokenResponse:
        roles = [r.name for r in user.roles]
        access_token = create_access_token(subject=str(user.id), roles=roles)
        raw_refresh, refresh_hash, expires_at = create_refresh_token()
        await self.user_repo.save_refresh_token(user.id, refresh_hash, expires_at)
        return TokenResponse(access_token=access_token, refresh_token=raw_refresh)

    async def refresh(self, raw_refresh_token: str) -> TokenResponse:
        token_hash = hash_token(raw_refresh_token)
        rt = await self.user_repo.get_refresh_token(token_hash)
        if not rt or rt.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
            raise AppException("Invalid or expired refresh token", status_code=401)

        await self.user_repo.revoke_refresh_token(rt)
        user = await self.user_repo.get_by_id(rt.user_id)
        return await self._issue_tokens(user)

    async def verify_email(self, token: str):
        email = decode_email_token(token, expected_purpose="verify_email")
        if not email:
            raise AppException("Invalid or expired verification token", status_code=400)
        user = await self.user_repo.get_by_email(email)
        if not user:
            raise AppException("User not found", status_code=404)
        await self.user_repo.set_verified(user)
        return user

    async def forgot_password(self, email: str):
        user = await self.user_repo.get_by_email(email)
        if not user:
            return None
        reset_token = create_email_token(email, purpose="reset_password", expire_minutes=30)
        return reset_token

    async def reset_password(self, token: str, new_password: str):
        email = decode_email_token(token, expected_purpose="reset_password")
        if not email:
            raise AppException("Invalid or expired reset token", status_code=400)
        user = await self.user_repo.get_by_email(email)
        if not user:
            raise AppException("User not found", status_code=404)
        await self.user_repo.update_password(user, hash_password(new_password))
        return user