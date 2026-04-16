"""Modèles SQLAlchemy — User."""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from server.db.database import Base


class User(Base):
    __tablename__ = "users"

    id             = Column(Integer, primary_key=True, index=True)
    username       = Column(String(50), unique=True, index=True, nullable=False)
    email          = Column(String(120), unique=True, index=True, nullable=False)
    password_hash  = Column(String(255), nullable=True)   # null si OAuth
    oauth_provider = Column(String(20), nullable=True)    # "google" | "twitter" | None
    oauth_id       = Column(String(255), nullable=True)
    avatar_url     = Column(Text, nullable=True)
    is_active      = Column(Boolean, default=True)
    created_at     = Column(DateTime(timezone=True), server_default=func.now())
    updated_at     = Column(DateTime(timezone=True), onupdate=func.now())
