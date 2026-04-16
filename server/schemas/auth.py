"""Schémas Pydantic — Authentification."""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str
    password: str = Field(..., min_length=6)
    confirm_password: str

    model_config = {"json_schema_extra": {
        "example": {
            "username": "h4ckR_user",
            "email": "user@example.com",
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
        }
    }}


class LoginRequest(BaseModel):
    username_or_email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    username: str
    email: str
    avatar_url: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    oauth_provider: Optional[str] = None
    avatar_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
