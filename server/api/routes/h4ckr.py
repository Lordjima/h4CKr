"""Routes FastAPI — Progression H4ckR (sessions, niveaux, badges, certificats, contact)."""
import random
import string
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from server.db.database import get_db
from server.models.user import User
from server.models.progress import GameSession, LevelResult, Badge, Certificate, ContactMessage
from server.schemas.progress import (
    SessionStartRequest, SessionStartResponse,
    LevelCompleteRequest, LevelCompleteResponse,
    SessionCompleteResponse, ContactRequest,
    PlayerProgressResponse, CertificateResponse,
)

router = APIRouter()

# ── Constantes points ─────────────────────────────────────────────────────────────
DEBUTANT_POINTS_PER_LEVEL = 100
EXPERT_POINTS_PER_LEVEL   = 250
HINT_PENALTY              = 30
BADGE_MID_DEBUTANT        = "cyber_initie"      # badge mi-parcours débutant
BADGE_DEBUTANT_COMPLETE   = "cyber_guerrier"    # certificat débutant
BADGE_EXPERT_COMPLETE     = "elite_hacker"      # certificat expert


# ── Démarrer une session ──────────────────────────────────────────────────────────

@router.post("/session/start", response_model=SessionStartResponse)
def start_session(payload: SessionStartRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")

    if payload.mode not in ("debutant", "expert"):
        raise HTTPException(status_code=400, detail="Mode invalide. Choisir 'debutant' ou 'expert'.")

    session = GameSession(user_id=payload.user_id, mode=payload.mode)
    db.add(session)
    db.commit()
    db.refresh(session)

    return SessionStartResponse(
        session_id=session.id,
        mode=session.mode,
        message=f"Session {session.mode} démarrée pour {user.username} !",
    )


# ── Valider un niveau ─────────────────────────────────────────────────────────────

@router.put("/session/{session_id}/level", response_model=LevelCompleteResponse)
def complete_level(session_id: int, payload: LevelCompleteRequest, db: Session = Depends(get_db)):
    session = db.query(GameSession).filter(GameSession.id == session_id).first()
    if not session or session.completed:
        raise HTTPException(status_code=404, detail="Session introuvable ou déjà terminée.")

    pts = payload.points
    if payload.hint_used:
        pts = max(0, pts - HINT_PENALTY)

    result = LevelResult(
        session_id=session_id,
        level_num=payload.level_num,
        points=pts,
        hint_used=payload.hint_used,
        time_taken=payload.time_taken,
    )
    db.add(result)

    session.score += pts
    session.levels_done = payload.level_num
    db.commit()

    badge_earned = None
    # Badge mi-parcours débutant (après niveau 5)
    if session.mode == "debutant" and payload.level_num == 5:
        existing = db.query(Badge).filter(
            Badge.user_id == session.user_id,
            Badge.badge_type == BADGE_MID_DEBUTANT,
            Badge.session_id == session_id,
        ).first()
        if not existing:
            b = Badge(user_id=session.user_id, session_id=session_id, badge_type=BADGE_MID_DEBUTANT)
            db.add(b)
            db.commit()
            badge_earned = BADGE_MID_DEBUTANT

    return LevelCompleteResponse(
        session_id=session_id,
        levels_done=session.levels_done,
        total_score=session.score,
        badge_earned=badge_earned,
    )


# ── Compléter une session ─────────────────────────────────────────────────────────

@router.post("/session/{session_id}/complete", response_model=SessionCompleteResponse)
def complete_session(session_id: int, db: Session = Depends(get_db)):
    session = db.query(GameSession).filter(GameSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session introuvable.")

    session.completed = True
    session.ended_at = datetime.utcnow()
    duration_td = datetime.utcnow() - session.started_at.replace(tzinfo=None)
    session.duration = int(duration_td.total_seconds())

    # Badge final
    badge_type = BADGE_DEBUTANT_COMPLETE if session.mode == "debutant" else BADGE_EXPERT_COMPLETE
    b = Badge(user_id=session.user_id, session_id=session_id, badge_type=badge_type)
    db.add(b)

    # Certificat
    code = _gen_cert_code()
    cert = Certificate(
        user_id=session.user_id,
        session_id=session_id,
        mode=session.mode,
        score=session.score,
        unique_code=code,
    )
    db.add(cert)
    db.commit()

    user = db.query(User).filter(User.id == session.user_id).first()
    return SessionCompleteResponse(
        session_id=session_id,
        mode=session.mode,
        score=session.score,
        duration=session.duration,
        certificate_code=code,
        message=f"Félicitations {user.username} ! Certificat : {code}",
    )


# ── Progression joueur ────────────────────────────────────────────────────────────

@router.get("/progress/{user_id}", response_model=PlayerProgressResponse)
def get_progress(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")

    sessions = db.query(GameSession).filter(GameSession.user_id == user_id).all()
    deb_completed = [s for s in sessions if s.mode == "debutant" and s.completed]
    exp_completed = [s for s in sessions if s.mode == "expert" and s.completed]
    badges = db.query(Badge).filter(Badge.user_id == user_id).all()

    return PlayerProgressResponse(
        user_id=user_id,
        username=user.username,
        total_sessions=len(sessions),
        debutant_completed=len(deb_completed),
        expert_completed=len(exp_completed),
        badges=[b.badge_type for b in badges],
        best_debutant_score=max((s.score for s in deb_completed), default=0),
        best_expert_score=max((s.score for s in exp_completed), default=0),
    )


# ── Contact ───────────────────────────────────────────────────────────────────────

@router.post("/contact", status_code=201)
def send_contact(payload: ContactRequest, db: Session = Depends(get_db)):
    msg = ContactMessage(
        user_id=payload.user_id,
        email=payload.email,
        subject=payload.subject,
        message=payload.message,
    )
    db.add(msg)
    db.commit()
    return {"status": "ok", "message": "Message envoyé. Nous vous répondrons sous 48h."}


# ── Leaderboard ───────────────────────────────────────────────────────────────────

@router.get("/leaderboard/{mode}")
def leaderboard(mode: str, limit: int = 20, db: Session = Depends(get_db)):
    if mode not in ("debutant", "expert"):
        raise HTTPException(status_code=400, detail="Mode invalide.")

    sessions = (
        db.query(GameSession)
        .filter(GameSession.mode == mode, GameSession.completed == True)
        .order_by(GameSession.score.desc())
        .limit(limit)
        .all()
    )
    result = []
    for rank, s in enumerate(sessions, 1):
        user = db.query(User).filter(User.id == s.user_id).first()
        result.append({
            "rank": rank,
            "username": user.username if user else "???",
            "score": s.score,
            "duration": s.duration,
            "avatar_url": user.avatar_url if user else None,
        })
    return result


# ── Helpers ───────────────────────────────────────────────────────────────────────

def _gen_cert_code() -> str:
    return "H4CKR-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=10))
