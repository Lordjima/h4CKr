"""Client HTTP vers l'API FastAPI."""
import httpx
from typing import Optional
from client.core.settings import Settings


class APIClient:
    def __init__(self, settings: Settings):
        self.base = settings.API_BASE_URL
        self.timeout = settings.API_TIMEOUT
        self.token: Optional[str] = None

    def _headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def post(self, path: str, data: dict) -> Optional[dict]:
        try:
            r = httpx.post(f"{self.base}{path}", json=data,
                           headers=self._headers(), timeout=self.timeout)
            if r.status_code in (200, 201):
                return r.json()
            detail = r.json().get("detail", "Erreur serveur")
            # Pydantic 422 : detail est une liste [{loc, msg, type}, ...]
            if isinstance(detail, list):
                msgs = [d.get("msg", str(d)) for d in detail]
                detail = " | ".join(msgs)
            return {"error": str(detail), "status": r.status_code}
        except Exception as e:
            return {"error": str(e)}

    def get(self, path: str, params: dict = None) -> Optional[dict]:
        try:
            r = httpx.get(f"{self.base}{path}", params=params,
                          headers=self._headers(), timeout=self.timeout)
            if r.status_code == 200:
                return r.json()
            return None
        except Exception:
            return None

    def put(self, path: str, data: dict) -> Optional[dict]:
        try:
            r = httpx.put(f"{self.base}{path}", json=data,
                          headers=self._headers(), timeout=self.timeout)
            if r.status_code == 200:
                return r.json()
            return None
        except Exception:
            return None

    def check_health(self) -> bool:
        try:
            r = httpx.get(f"{self.base.replace('/api', '')}/health", timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    # ── Auth shortcuts ────────────────────────────────────────────
    def register(self, username: str, email: str, password: str, confirm: str) -> dict:
        return self.post("/auth/register", {
            "username": username, "email": email,
            "password": password, "confirm_password": confirm,
        }) or {"error": "Connexion impossible"}

    def login(self, username_or_email: str, password: str) -> dict:
        return self.post("/auth/login", {
            "username_or_email": username_or_email,
            "password": password,
        }) or {"error": "Connexion impossible"}

    def get_oauth_url(self, provider: str) -> Optional[dict]:
        return self.get(f"/auth/{provider}")

    def poll_oauth(self, state: str) -> dict:
        return self.get(f"/auth/poll/{state}") or {"status": "pending"}

    # ── Game shortcuts ────────────────────────────────────────────
    def start_session(self, user_id: int, mode: str) -> Optional[dict]:
        return self.post("/h4ckr/session/start", {"user_id": user_id, "mode": mode})

    def complete_level(self, session_id: int, level_num: int, points: int,
                       hint_used: bool = False, time_taken: int = 0) -> Optional[dict]:
        return self.put(f"/h4ckr/session/{session_id}/level", {
            "level_num": level_num, "points": points,
            "hint_used": hint_used, "time_taken": time_taken,
        })

    def complete_session(self, session_id: int) -> Optional[dict]:
        return self.post(f"/h4ckr/session/{session_id}/complete", {})

    def get_progress(self, user_id: int) -> Optional[dict]:
        return self.get(f"/h4ckr/progress/{user_id}")

    def get_leaderboard(self, mode: str) -> Optional[list]:
        return self.get(f"/h4ckr/leaderboard/{mode}")

    def send_contact(self, email: str, subject: str, message: str,
                     user_id: Optional[int] = None) -> dict:
        return self.post("/h4ckr/contact", {
            "email": email, "subject": subject,
            "message": message, "user_id": user_id,
        }) or {"error": "Connexion impossible"}
