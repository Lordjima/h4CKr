"""Schémas Pydantic — Progression h4ckR."""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class SessionStartRequest(BaseModel):
    user_id: int
    mode: str   # "debutant" | "expert"


class SessionStartResponse(BaseModel):
    session_id: int
    mode: str
    message: str


class LevelCompleteRequest(BaseModel):
    level_num: int
    points: int
    hint_used: bool = False
    time_taken: int = 0


class LevelCompleteResponse(BaseModel):
    session_id: int
    levels_done: int
    total_score: int
    badge_earned: Optional[str] = None


class SessionCompleteResponse(BaseModel):
    session_id: int
    mode: str
    score: int
    duration: int
    certificate_code: str
    message: str


class BadgeResponse(BaseModel):
    badge_type: str
    earned_at: datetime

    class Config:
        from_attributes = True


class CertificateResponse(BaseModel):
    unique_code: str
    mode: str
    score: int
    username: str
    issued_at: datetime

    class Config:
        from_attributes = True


class ContactRequest(BaseModel):
    email: str
    subject: str
    message: str
    user_id: Optional[int] = None


class PlayerProgressResponse(BaseModel):
    user_id: int
    username: str
    total_sessions: int
    debutant_completed: int
    expert_completed: int
    badges: List[str]
    best_debutant_score: int
    best_expert_score: int
