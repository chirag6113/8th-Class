import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def _secret():
    """Uses SECRET_KEY if set; otherwise creates one once and keeps it out of the code."""
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = ROOT / "instance" / "secret.key"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        path.write_text(secrets.token_hex(32))
    return path.read_text().strip()


def load_config():
    load_dotenv(ROOT / ".env")
    return {
        "SECRET_KEY": _secret(),
        "MONGO_URI": os.getenv("MONGO_URI", "mongodb://localhost:27017"),
        "MONGO_DB": os.getenv("MONGO_DB", "smarthealth_ai"),
        "COOKIE_SECURE": os.getenv("COOKIE_SECURE", "0") == "1",   # set to 1 when served over HTTPS
        "TOKEN_HOURS": 12,
        "MAX_CONTENT_LENGTH": 5 * 1024 * 1024,
    }
