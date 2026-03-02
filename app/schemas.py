from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class HealthResponse(BaseModel):
    status: str = "ok"


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120, description="User full name")
    password: str = Field(min_length=12, max_length=128, description="Plain text password")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128, description="Plain text password")


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TicketCreate(BaseModel):
    customer_email: EmailStr
    subject: str = Field(min_length=5, max_length=120, description="Ticket subject")
    body: str = Field(min_length=20, max_length=4000, description="Ticket body")


class TicketResponse(TicketCreate):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_by_user_id: str
    created_at: datetime


class TicketTriageDraft(BaseModel):
    summary: str = Field(min_length=10, max_length=400, description="Operational summary")
    category: str = Field(min_length=3, max_length=40, description="Ticket category")
    priority: str = Field(min_length=2, max_length=16, description="Priority level")
    reply_suggestion: str = Field(
        min_length=10, max_length=500, description="Suggested first reply"
    )


class TicketTriageResponse(TicketTriageDraft):
    model_config = ConfigDict(from_attributes=True)

    id: str
    support_ticket_id: str
    created_at: datetime
