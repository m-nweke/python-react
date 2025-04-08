from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class TransactionCreate(BaseModel):
    user_id: int
    amount: float
    category: str
    description: Optional[str] = None

class TransactionUpdate(BaseModel):
    amount: Optional[float] = None
    category: Optional[str] = None
    description: Optional[str] = None

class TransactionOut(BaseModel):
    id: int
    user_id: int
    amount: float
    category: str
    description: Optional[str]
    created_at: datetime

    class Config:
        orm_mode = True
