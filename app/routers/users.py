"""app/routers/users.py"""
from fastapi import APIRouter, Depends
from app.dependencies import get_current_user
from app.schemas.users import UserResponse, UserUpdate
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/me", response_model=UserResponse)
async def get_me(current_user=Depends(get_current_user)):
    return UserResponse.model_validate(current_user)

@router.patch("/me", response_model=UserResponse)
async def update_me(data: UserUpdate, current_user=Depends(get_current_user)):
    if data.full_name is not None:
        current_user.full_name = data.full_name
    if data.phone is not None:
        current_user.phone = data.phone
    if data.preferred_lang is not None:
        current_user.preferred_lang = data.preferred_lang
    return UserResponse.model_validate(current_user)
