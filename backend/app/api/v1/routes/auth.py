from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.schemas.auth import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenResponse,
    RefreshRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    VerifyEmailRequest,
    UserResponse,
)
from app.utils.response import success_response
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_auth_service(
    db: Annotated[AsyncSession, Depends(get_db)]
) -> AuthService:
    return AuthService(UserRepository(db))


# ----------------------------
# Register
# ----------------------------
@router.post("/register")
async def register(
    data: UserRegisterRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    user, verify_token = await service.register(data)

    user_response = UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_verified=user.is_verified,
        roles=[role.name for role in user.roles],
    )

    return success_response(
        data={
            "user": user_response,
            "verify_token": verify_token,
        },
        message="Registration successful. Please verify your email.",
    )


# ----------------------------
# Login (JSON)
# ----------------------------
@router.post("/login", response_model=None)
async def login(
    data: UserLoginRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    tokens: TokenResponse = await service.login(data)

    return success_response(
        data=tokens,
        message="Login successful",
    )


# ----------------------------
# Refresh Token
# ----------------------------
@router.post("/refresh")
async def refresh(
    data: RefreshRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    tokens = await service.refresh(data.refresh_token)

    return success_response(
        data=tokens,
        message="Token refreshed",
    )


# ----------------------------
# Verify Email
# ----------------------------
@router.post("/verify-email")
async def verify_email(
    data: VerifyEmailRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    await service.verify_email(data.token)

    return success_response(
        message="Email verified successfully",
    )


# ----------------------------
# Forgot Password
# ----------------------------
@router.post("/forgot-password")
async def forgot_password(
    data: ForgotPasswordRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    await service.forgot_password(data.email)

    return success_response(
        message="If the email exists, a reset link has been sent",
    )


# ----------------------------
# Reset Password
# ----------------------------
@router.post("/reset-password")
async def reset_password(
    data: ResetPasswordRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    await service.reset_password(
        data.token,
        data.new_password,
    )

    return success_response(
        message="Password reset successful",
    )


# ----------------------------
# Current User
# ----------------------------
@router.get("/me")
async def get_me(
    current_user=Depends(get_current_user),
):
    user_response = UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        roles=[role.name for role in current_user.roles],
    )

    return success_response(
        data=user_response,
        message="User profile fetched successfully",
    )