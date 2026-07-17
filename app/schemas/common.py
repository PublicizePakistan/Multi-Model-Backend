"""app/schemas/common.py — shared response shapes"""
from typing import Optional, Dict, List, Any,  Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")

class MessageResponse(BaseModel):
    message: str

class PaginatedResponse(BaseModel, Generic[T]):
    data: List[T]
    total: int
    page: int
    limit: int
    pages: int
