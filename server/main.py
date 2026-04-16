"""
FastAPI — Point d'entrée du serveur h4ckR
Lance : uvicorn server.main:app --reload --host 0.0.0.0 --port 8000
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from server.core.config import settings
from server.db.database import engine, Base
from server.api.routes import auth, h4ckr

# ── Création des tables ──────────────────────────────────────────────────────────
def init_db():
    from server.models import user, progress  # noqa: import side effects
    Base.metadata.create_all(bind=engine)

# ── Application ──────────────────────────────────────────────────────────────────
app = FastAPI(
    title="h4ckR API",
    description="API REST pour la plateforme h4ckR — cyber game, auth, progression.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ─────────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Startup ──────────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    init_db()
    print("[OK] Base de donnees h4ckR initialisee")
    print(f"[h4ckR] API v1.0 -- {settings.API_HOST}:{settings.API_PORT}")

# ── Routers ──────────────────────────────────────────────────────────────────────
app.include_router(auth.router,   prefix="/api/auth",  tags=["Auth"])
app.include_router(h4ckr.router,  prefix="/api/h4ckr", tags=["H4ckR"])

# ── Page succès OAuth ────────────────────────────────────────────────────────────
@app.get("/oauth-success", response_class=HTMLResponse)
def oauth_success(state: str = ""):
    return """
    <!DOCTYPE html>
    <html>
    <head>
      <title>h4ckR — Connexion réussie</title>
      <style>
        body { background: #080816; color: #3cdc78; font-family: monospace;
               display: flex; align-items: center; justify-content: center; height: 100vh; margin:0; }
        .box { text-align: center; border: 2px solid #3cdc78; padding: 40px; border-radius: 12px; }
        h1 { font-size: 2rem; margin-bottom: 10px; }
        p { color: #aaa; }
      </style>
    </head>
    <body>
      <div class="box">
        <h1>✅ Connexion réussie !</h1>
        <p>Retournez dans le jeu h4ckR.</p>
        <p style="color:#3cdc78; font-size:0.9rem;">Vous pouvez fermer cette fenêtre.</p>
      </div>
      <script>setTimeout(() => window.close(), 3000);</script>
    </body>
    </html>
    """

# ── Routes utilitaires ───────────────────────────────────────────────────────────
@app.get("/health", tags=["Santé"])
async def health_check():
    return {"status": "ok", "service": "h4ckR API", "version": "1.0.0"}

@app.get("/", tags=["Root"])
async def root():
    return {"message": "🔐 h4ckR API", "docs": "/docs", "health": "/health"}
