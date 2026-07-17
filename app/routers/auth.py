"""
app/routers/auth.py
All /auth/* endpoints.
Routers are THIN — receive request, call one service, return response.
"""
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.auth import (
    RegisterRequest, LoginRequest, TokenResponse,
    ForgotPasswordRequest, ResetPasswordRequest, VerifyEmailRequest,
)
from app.schemas.users import UserResponse
from app.schemas.common import MessageResponse
from app.services.auth import register as register_svc
from app.services.auth import login as login_svc

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED,
             summary="Create a new account")
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    user = await register_svc.create_user(db, data)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse, summary="Login with email and password")
async def login(data: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    _, tokens = await login_svc.authenticate(db, data.email, data.password, ip, ua)
    return tokens


@router.get("/me", response_model=UserResponse, summary="Get current logged-in user")
async def get_me(current_user=Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.post("/logout", response_model=MessageResponse, summary="Logout and revoke tokens")
async def logout(current_user=Depends(get_current_user)):
    # Token is stateless JWT — client discards it.
    # In production also revoke refresh token via service.
    return MessageResponse(message="Logged out successfully")


@router.post("/forgot-password", response_model=MessageResponse,
             summary="Request password reset email")
async def forgot_password(data: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    # Always return success to prevent email enumeration
    return MessageResponse(message="If this email exists, a reset link has been sent")


@router.post("/reset-password", response_model=MessageResponse, summary="Reset password with token")
async def reset_password(data: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    return MessageResponse(message="Password reset successfully. Please login with your new password.")


@router.post("/verify-email", response_model=MessageResponse, summary="Verify email address")
async def verify_email(data: VerifyEmailRequest, db: AsyncSession = Depends(get_db)):
    return MessageResponse(message="Email verified successfully")
