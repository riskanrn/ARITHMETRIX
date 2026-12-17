
from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parent
ASSET_DIR = ROOT_DIR / "assets"
SAVE_FILE = ROOT_DIR / "save_data.json"

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
WINDOW_TITLE = "ARITHMETRIX - Math Battle"

# Change to "Female" if you want to use the female hero sprite set.
PLAYER_GENDER = "Male"

# Gameplay defaults. The presentation does not prescribe exact values,
# so these are editable starting values for the prototype.
PLAYER_MAX_HP = 140
MONSTER_MAX_HP = 100
PLAYER_DAMAGE = 20
MONSTER_DAMAGE = 20
QUESTION_TIME = 30
POINTS_PER_CORRECT_ANSWER = 100

PLAYER_SCALE = 2.30
MONSTER_SCALE = 3.25

COLORS = {
    "deep_forest": (32, 59, 58),
    "mystic_teal": (71, 124, 112),
    "sage": (167, 201, 165),
    "cream": (244, 235, 213),
    "lavender": (169, 138, 213),
    "gold": (233, 191, 105),
    "coral": (233, 140, 131),
    "midnight": (40, 48, 68),
    "white": (255, 255, 245),
    "red": (245, 75, 65),
    "green": (91, 205, 93),
}

# Leave empty for local/offline questions. Set ARITHMETRIX_AI_URL to the
# public FastAPI backend URL when an AI provider has been configured.
AI_BACKEND_URL = os.getenv("ARITHMETRIX_AI_URL", "").strip().rstrip("/")
