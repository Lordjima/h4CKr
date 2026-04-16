"""Gestionnaire de session locale (stockage token/user en mémoire + fichier JSON)."""
import json
from pathlib import Path
from typing import Optional


SESSION_FILE = Path(__file__).parent.parent.parent / "session.json"


class AuthManager:
    def __init__(self):
        self.token:      Optional[str] = None
        self.user_id:    Optional[int] = None
        self.username:   Optional[str] = None
        self.email:      Optional[str] = None
        self.avatar_url: Optional[str] = None
        self._load()

    @property
    def is_logged_in(self) -> bool:
        return self.token is not None and self.user_id is not None

    def login(self, token: str, user_id: int, username: str,
              email: str, avatar_url: Optional[str] = None):
        self.token      = token
        self.user_id    = user_id
        self.username   = username
        self.email      = email
        self.avatar_url = avatar_url
        self._save()

    def logout(self):
        self.token      = None
        self.user_id    = None
        self.username   = None
        self.email      = None
        self.avatar_url = None
        if SESSION_FILE.exists():
            SESSION_FILE.unlink()

    def _save(self):
        try:
            data = {
                "token":      self.token,
                "user_id":    self.user_id,
                "username":   self.username,
                "email":      self.email,
                "avatar_url": self.avatar_url,
            }
            with open(SESSION_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def _load(self):
        try:
            if SESSION_FILE.exists():
                with open(SESSION_FILE) as f:
                    data = json.load(f)
                self.token      = data.get("token")
                self.user_id    = data.get("user_id")
                self.username   = data.get("username")
                self.email      = data.get("email")
                self.avatar_url = data.get("avatar_url")
        except Exception:
            pass
