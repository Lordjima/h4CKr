"""
h4ckR — Point d'entrée principal du jeu.
Flux : Auth → Level Select → Jeu (Débutant/Expert) | Guide | Contact
"""
import sys
import os
import time
import threading
import subprocess
import pygame

# Ajoute la racine du projet au path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

from client.core.settings import Settings
from client.core.api_client import APIClient
from client.core.auth_manager import AuthManager


_server_process = None


def start_server():
    """Lance le serveur FastAPI en background."""
    global _server_process
    python_exe = sys.executable
    _server_process = subprocess.Popen(
        [
            python_exe, "-m", "uvicorn",
            "server.main:app",
            "--host", "0.0.0.0",
            "--port", "8080",
            "--log-level", "warning",
        ],
        cwd=ROOT_DIR,
        stdout=open(os.path.join(ROOT_DIR, "server.log"), "w"),
        stderr=subprocess.STDOUT,
    )
    print("[h4ckR] Serveur FastAPI démarré (PID:", _server_process.pid, ")")


def wait_for_server(timeout: int = 10) -> bool:
    """Attend que l'API réponde (max timeout secondes)."""
    import httpx
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get("http://localhost:8080/health", timeout=1)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def stop_server():
    """Arrête le serveur proprement."""
    if _server_process:
        _server_process.terminate()
        try:
            _server_process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            _server_process.kill()


def main():
    # ── Lancement du serveur FastAPI ─────────────────────────────────────────────
    print("[h4ckR] Démarrage du serveur API...")
    start_server()
    if not wait_for_server(timeout=10):
        print("[WARN] Le serveur n'a pas démarré à temps — l'inscription/connexion sera impossible.")
    else:
        print("[h4ckR] Serveur prêt !")

    pygame.init()
    pygame.mixer.init()

    settings = Settings()

    # Plein écran natif
    info   = pygame.display.Info()
    screen = pygame.display.set_mode(
        (info.current_w, info.current_h), pygame.RESIZABLE
    )
    pygame.display.set_caption("🔐 h4ckR — Cyber Game")

    api  = APIClient(settings)
    auth = AuthManager()

    # Charger token existant
    if auth.token:
        api.token = auth.token

    clock = pygame.time.Clock()

    # ── Boucle principale de l'application ───────────────────────────────────────
    while True:
        # 1. Auth (si pas connecté)
        if not auth.is_logged_in:
            from client.screens.auth_screen import AuthScreen
            auth_screen = AuthScreen(screen, settings, api, auth)
            ok = auth_screen.run()
            if not ok:
                pygame.quit()
                sys.exit()
            api.token = auth.token

        # 2. Level Select
        from client.screens.level_select import LevelSelectScreen
        select = LevelSelectScreen(screen, settings, api, auth)
        choice = select.run()

        if choice is None or choice == "quit":
            pygame.quit()
            sys.exit()

        elif choice == "logout":
            auth.logout()
            api.token = None
            continue

        elif choice in ("debutant", "expert"):
            from client.games.h4ckr.game_engine import H4ckRGame
            game = H4ckRGame(screen, settings, api, auth, choice)
            game.run()

        elif choice == "guide":
            from client.screens.guide_contact import GuideScreen
            GuideScreen(screen, settings).run()

        elif choice == "contact":
            from client.screens.guide_contact import ContactScreen
            ContactScreen(screen, settings, api, auth).run()

        elif choice == "leaderboard":
            _show_leaderboard(screen, settings, api)

        clock.tick(60)


def _show_leaderboard(screen: pygame.Surface, settings: Settings, api: APIClient):
    """Affichage simple du leaderboard."""
    import math
    font_title = settings.load_font(28)
    font_body  = settings.load_font(17)
    font_small = settings.load_font(14)
    clock = pygame.time.Clock()
    t = 0.0

    deb_board = api.get_leaderboard("debutant") or []
    exp_board = api.get_leaderboard("expert") or []

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        t += dt
        W, H = screen.get_size()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                running = False

        screen.fill(settings.COLOR_BG)

        # Header
        bar = pygame.Surface((W, 48), pygame.SRCALPHA); bar.fill((0,20,0,200))
        screen.blit(bar,(0,0))
        pygame.draw.line(screen, settings.COLOR_WARNING,(0,48),(W,48),1)
        ts = font_title.render("🏆 CLASSEMENTS", True, settings.COLOR_WARNING)
        screen.blit(ts, ts.get_rect(center=(W//2, 24)))

        col_w = W // 2 - 20
        for board, label, col, bx in [
            (deb_board, "DÉBUTANT", settings.COLOR_PRIMARY, 10),
            (exp_board, "EXPERT",   settings.COLOR_DANGER,  W//2+10),
        ]:
            lh = font_body.render(f"── {label} ──", True, col)
            screen.blit(lh, lh.get_rect(center=(bx + col_w//2, 75)))
            for i, entry in enumerate(board[:10]):
                y = 105 + i * 34
                rank_col = (255,190,50) if i==0 else (180,180,180) if i==1 else (150,100,50) if i==2 else settings.COLOR_TEXT_DIM
                rs = font_small.render(f"#{entry['rank']:2d}  {entry['username']:<20} {entry['score']:>6} pts", True, rank_col)
                screen.blit(rs, (bx+10, y))
            if not board:
                ns = font_small.render("Aucun score enregistré", True, settings.COLOR_TEXT_DIM)
                screen.blit(ns, (bx+10, 110))

        hint = font_small.render("[ ESPACE / ESC pour revenir ]", True, settings.COLOR_TEXT_DIM)
        hint.set_alpha(int(150 + 80 * math.sin(t*2)))
        screen.blit(hint, hint.get_rect(center=(W//2, H-20)))
        pygame.display.flip()


if __name__ == "__main__":
    try:
        main()
    finally:
        stop_server()
