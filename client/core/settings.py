"""Configuration globale du client Pygame h4ckR."""
from pathlib import Path

BASE_DIR   = Path(__file__).parent.parent
ASSETS_DIR = BASE_DIR / "assets"


class Settings:
    # ── Fenêtre ──────────────────────────────────────────────────
    SCREEN_WIDTH:  int   = 1280
    SCREEN_HEIGHT: int   = 720
    FPS:           int   = 60
    TITLE:         str   = "h4ckR"
    FULLSCREEN:    bool  = False

    # ── API ──────────────────────────────────────────────────────
    API_BASE_URL:  str   = "http://localhost:8080/api"
    API_TIMEOUT:   int   = 8

    # ── Audio ────────────────────────────────────────────────────
    MUSIC_VOLUME:   float = 0.4
    SFX_VOLUME:     float = 0.7
    MUSIC_ENABLED:  bool  = True
    SFX_ENABLED:    bool  = True

    # ── Palette Cyber ────────────────────────────────────────────
    COLOR_BG:         tuple = (6,   6,  18)
    COLOR_PRIMARY:    tuple = (0,  230, 120)   # vert hacker
    COLOR_SECONDARY:  tuple = (100, 60, 255)   # violet
    COLOR_ACCENT:     tuple = (60, 220, 255)   # cyan
    COLOR_DANGER:     tuple = (255,  60,  60)  # rouge
    COLOR_WARNING:    tuple = (255, 190,  50)  # orange
    COLOR_TEXT:       tuple = (220, 255, 220)
    COLOR_TEXT_DIM:   tuple = (100, 150, 100)
    COLOR_SUCCESS:    tuple = (0,   200, 100)
    COLOR_ERROR:      tuple = (255,  60,  60)
    COLOR_PANEL:      tuple = (12,  18,  12)
    COLOR_BORDER:     tuple = (0,  180,  80)

    # ── Chemins assets ───────────────────────────────────────────
    ASSETS_DIR:    Path = ASSETS_DIR
    FONTS_DIR:     Path = ASSETS_DIR / "fonts"
    IMAGES_DIR:    Path = ASSETS_DIR / "images"
    SOUNDS_DIR:    Path = ASSETS_DIR / "sounds"
    PUZZLES_DIR:   Path = ASSETS_DIR / "puzzles"
    CERTS_DIR:     Path = ASSETS_DIR / "certificates"

    def load_font(self, size: int):
        """Charge Orbitron ou fallback monospace."""
        import pygame
        path = self.FONTS_DIR / "Orbitron-Regular.ttf"
        if path.exists():
            return pygame.font.Font(str(path), size)
        return pygame.font.SysFont("Consolas", size, bold=True)
