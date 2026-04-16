"""Modèles SQLAlchemy — Progression h4ckR."""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from server.db.database import Base


class GameSession(Base):
    """Une partie complète (débutant ou expert)."""
    __tablename__ = "game_sessions"

    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    mode        = Column(String(20), nullable=False)    # "debutant" | "expert"
    score       = Column(Integer, default=0)
    levels_done = Column(Integer, default=0)
    completed   = Column(Boolean, default=False)
    duration    = Column(Integer, default=0)            # secondes
    started_at  = Column(DateTime(timezone=True), server_default=func.now())
    ended_at    = Column(DateTime(timezone=True), nullable=True)

    user        = relationship("User", backref="sessions")
    levels      = relationship("LevelResult", back_populates="session", cascade="all, delete-orphan")


class LevelResult(Base):
    """Résultat d'un niveau individuel."""
    __tablename__ = "level_results"

    id          = Column(Integer, primary_key=True, index=True)
    session_id  = Column(Integer, ForeignKey("game_sessions.id"), nullable=False)
    level_num   = Column(Integer, nullable=False)
    points      = Column(Integer, default=0)
    hint_used   = Column(Boolean, default=False)
    time_taken  = Column(Integer, default=0)            # secondes
    solved_at   = Column(DateTime(timezone=True), server_default=func.now())

    session     = relationship("GameSession", back_populates="levels")


class Badge(Base):
    """Badge obtenu par un joueur."""
    __tablename__ = "badges"

    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id  = Column(Integer, ForeignKey("game_sessions.id"), nullable=True)
    badge_type  = Column(String(50), nullable=False)    # "mid_debutant" | "expert_ace" ...
    earned_at   = Column(DateTime(timezone=True), server_default=func.now())

    user        = relationship("User", backref="badges")


class Certificate(Base):
    """Certificat de fin de mode."""
    __tablename__ = "certificates"

    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id  = Column(Integer, ForeignKey("game_sessions.id"), nullable=False)
    mode        = Column(String(20), nullable=False)
    score       = Column(Integer, default=0)
    unique_code = Column(String(20), unique=True, nullable=False)
    issued_at   = Column(DateTime(timezone=True), server_default=func.now())

    user        = relationship("User", backref="certificates")


class ContactMessage(Base):
    """Formulaire de contact."""
    __tablename__ = "contact_messages"

    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=True)
    subject     = Column(String(200), nullable=False)
    message     = Column(Text, nullable=False)
    email       = Column(String(120), nullable=False)
    sent_at     = Column(DateTime(timezone=True), server_default=func.now())
