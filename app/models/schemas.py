from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class UserCreate(BaseModel):
    phone_number: str
    ms_home_account_id: Optional[str] = None
    ms_user_id: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    phone_number: str
    ms_home_account_id: Optional[str] = None
    ms_user_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class MessageLogCreate(BaseModel):
    user_id: int
    direction: str
    payload_json: dict


class MessageLogResponse(BaseModel):
    id: int
    user_id: int
    direction: str
    payload_json: dict
    created_at: datetime

    class Config:
        from_attributes = True

