from typing import Optional, List
from datetime import datetime
import uuid
from pydantic import BaseModel


class PointsBalanceResponse(BaseModel):
    balance: int
    active_blocks: List[dict]
    total_blocks: int


class LedgerEntryResponse(BaseModel):
    id: str
    delta: int
    balance_after: int
    entry_type: str
    note: Optional[str]
    created_at: str


class LedgerHistoryResponse(BaseModel):
    history: List[LedgerEntryResponse]
    limit: int
    offset: int


class GrantPointsResponse(BaseModel):
    status: str
    points: int
    new_balance: Optional[int] = None
    block_id: Optional[str] = None
    reason: Optional[str] = None