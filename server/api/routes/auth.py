"""Routes FastAPI — Authentification (register, login, OAuth Google/Twitter)."""
import secrets
import webbrowser
from datetime import timedelta
from typing import Optional
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.orm import Session

from server.db.database import get_db
from server.models.user import User
from server.core.security import hash_password, verify_password, create_access_token
from server.core.config import settings
from server.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse

router = APIRouter()

# ── Stockage temporaire des états OAuth ─────────────────────────────────────────
_oauth_states: dict = {}
_oauth_tokens: dict = {}   # state → token (pour polling depuis Pygame)


# ── Register ─────────────────────────────────────────────────────────────────────

@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Inscription d'un nouvel utilisateur."""
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Les mots de passe ne correspondent pas.")

    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Ce nom d'utilisateur est déjà pris.")

    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Cet email est déjà utilisé.")

    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "username": user.username})
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        username=user.username,
        email=user.email,
    )


# ── Login ─────────────────────────────────────────────────────────────────────────

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Connexion avec username/email + mot de passe."""
    user = (
        db.query(User)
        .filter(
            (User.username == payload.username_or_email)
            | (User.email == payload.username_or_email)
        )
        .first()
    )
    if not user or not user.password_hash:
        raise HTTPException(status_code=401, detail="Identifiants incorrects.")
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Identifiants incorrects.")

    token = create_access_token({"sub": str(user.id), "username": user.username})
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        username=user.username,
        email=user.email,
        avatar_url=user.avatar_url,
    )


# ── OAuth Google ──────────────────────────────────────────────────────────────────

@router.get("/google")
def oauth_google_start():
    """Génère l'URL d'autorisation Google et la retourne pour que Pygame l'ouvre."""
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=503, detail="OAuth Google non configuré.")

    state = secrets.token_urlsafe(16)
    _oauth_states[state] = "google"

    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "offline",
    }
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)
    return {"auth_url": url, "state": state}


@router.get("/callback/google")
async def oauth_google_callback(code: str, state: str, db: Session = Depends(get_db)):
    """Callback Google — échange le code contre un token."""
    import httpx
    if state not in _oauth_states:
        raise HTTPException(status_code=400, detail="État OAuth invalide.")

    # Échange code → access_token
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
    token_data = token_resp.json()
    access_token_google = token_data.get("access_token")

    # Récupère infos utilisateur
    async with httpx.AsyncClient() as client:
        user_info = (
            await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token_google}"},
            )
        ).json()

    email = user_info.get("email", "")
    google_id = user_info.get("id", "")
    name = user_info.get("name", email.split("@")[0])
    avatar = user_info.get("picture", None)

    # Créer ou récupérer le user
    user = db.query(User).filter(User.oauth_id == google_id, User.oauth_provider == "google").first()
    if not user:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.oauth_provider = "google"
            user.oauth_id = google_id
        else:
            username = _make_unique_username(db, name)
            user = User(username=username, email=email, oauth_provider="google",
                        oauth_id=google_id, avatar_url=avatar)
            db.add(user)
        db.commit()
        db.refresh(user)

    jwt_token = create_access_token({"sub": str(user.id), "username": user.username})
    _oauth_tokens[state] = {
        "access_token": jwt_token,
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "avatar_url": user.avatar_url,
    }
    del _oauth_states[state]

    return RedirectResponse(url=f"http://localhost:8000/oauth-success?state={state}")


# ── OAuth Twitter ─────────────────────────────────────────────────────────────────

@router.get("/twitter")
def oauth_twitter_start():
    """Génère l'URL d'autorisation Twitter/X."""
    if not settings.TWITTER_CLIENT_ID:
        raise HTTPException(status_code=503, detail="OAuth Twitter non configuré.")

    state = secrets.token_urlsafe(16)
    _oauth_states[state] = "twitter"
    code_verifier = secrets.token_urlsafe(43)
    _oauth_states[f"{state}_verifier"] = code_verifier

    import hashlib, base64
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode()).digest()
    ).rstrip(b"=").decode()

    params = {
        "response_type": "code",
        "client_id": settings.TWITTER_CLIENT_ID,
        "redirect_uri": settings.TWITTER_REDIRECT_URI,
        "scope": "tweet.read users.read offline.access",
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    url = "https://twitter.com/i/oauth2/authorize?" + urlencode(params)
    return {"auth_url": url, "state": state}


@router.get("/callback/twitter")
async def oauth_twitter_callback(code: str, state: str, db: Session = Depends(get_db)):
    """Callback Twitter — échange code contre token."""
    import httpx, base64
    if state not in _oauth_states:
        raise HTTPException(status_code=400, detail="État OAuth invalide.")

    verifier = _oauth_states.get(f"{state}_verifier", "")
    credentials = base64.b64encode(
        f"{settings.TWITTER_CLIENT_ID}:{settings.TWITTER_CLIENT_SECRET}".encode()
    ).decode()

    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://api.twitter.com/2/oauth2/token",
            headers={"Authorization": f"Basic {credentials}",
                     "Content-Type": "application/x-www-form-urlencoded"},
            data={
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": settings.TWITTER_REDIRECT_URI,
                "code_verifier": verifier,
            },
        )
    token_data = token_resp.json()
    twitter_token = token_data.get("access_token")

    async with httpx.AsyncClient() as client:
        user_info = (
            await client.get(
                "https://api.twitter.com/2/users/me?user.fields=name,profile_image_url",
                headers={"Authorization": f"Bearer {twitter_token}"},
            )
        ).json()

    tw_data = user_info.get("data", {})
    twitter_id = tw_data.get("id", "")
    name = tw_data.get("name", "TwitterUser")
    avatar = tw_data.get("profile_image_url", None)
    email = f"twitter_{twitter_id}@h4ckr.local"

    user = db.query(User).filter(User.oauth_id == twitter_id, User.oauth_provider == "twitter").first()
    if not user:
        username = _make_unique_username(db, name)
        user = User(username=username, email=email, oauth_provider="twitter",
                    oauth_id=twitter_id, avatar_url=avatar)
        db.add(user)
        db.commit()
        db.refresh(user)

    jwt_token = create_access_token({"sub": str(user.id), "username": user.username})
    _oauth_tokens[state] = {
        "access_token": jwt_token,
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "avatar_url": avatar,
    }
    for k in [state, f"{state}_verifier"]:
        _oauth_states.pop(k, None)

    return RedirectResponse(url=f"http://localhost:8000/oauth-success?state={state}")


# ── Polling endpoint (Pygame attend ce résultat) ──────────────────────────────────

@router.get("/poll/{state}")
def poll_oauth_result(state: str):
    """Pygame appelle cette route en boucle pour savoir si le login OAuth est terminé."""
    if state in _oauth_tokens:
        data = _oauth_tokens.pop(state)
        return {"status": "success", **data}
    return {"status": "pending"}


# ── Helpers ───────────────────────────────────────────────────────────────────────

def _make_unique_username(db: Session, base: str) -> str:
    base = "".join(c for c in base if c.isalnum() or c == "_")[:20] or "user"
    username = base
    i = 1
    while db.query(User).filter(User.username == username).first():
        username = f"{base}{i}"
        i += 1
    return username
