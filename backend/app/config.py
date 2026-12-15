from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[2]
STATE = Path(os.environ.get("UMEX_STATE_DIR", str(ROOT / ".local"))).resolve()
STATE.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.environ.get("UMEX_DATABASE_URL", f"sqlite:///{STATE / 'umex.db'}")
BASE_URL = os.environ.get("UMEX_BASE_URL", "http://localhost:8000").rstrip("/")
ALLOWED_ORIGINS = {BASE_URL, "http://127.0.0.1:8000", "http://localhost:5173", "http://127.0.0.1:5173"}
COOKIE_SECURE = BASE_URL.startswith("https://")
WEB_DIST = ROOT / "user_web_portal" / "dist"
LIVE_TRADING_ENABLED = False  # No runtime switch or broker execution route exists.
