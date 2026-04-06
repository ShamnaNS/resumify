import logging
import os
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)

# Resolve .env relative to the project root (parent of app/)
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"


def _load_env_manual():
    """Manually parse .env file since python-dotenv may fail in sandboxed environments."""
    if not ENV_PATH.exists():
        logger.warning(".env file not found at %s", ENV_PATH)
        return
    try:
        text = ENV_PATH.read_text(encoding="utf-8")
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and (key not in os.environ or not os.environ[key]):
                    os.environ[key] = value
        logger.info("Loaded .env from %s", ENV_PATH)
    except Exception as e:
        logger.error("Failed to read .env: %s", e)


# Load environment variables before Settings reads them
_load_env_manual()


class Settings(BaseSettings):
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"
    GEMINI_API_KEY: str = ""          # Google Gemini — optional AI analysis layer
    MAX_FILE_SIZE_MB: int = 10
    UPLOAD_DIR: str = "uploads"
    ALLOWED_EXTENSIONS: List[str] = [".pdf", ".docx"]

    class Config:
        env_file = None  # We handle .env manually above


settings = Settings()

# Debug log (safe — only shows key prefixes, never full keys)
if settings.ANTHROPIC_API_KEY:
    logger.info("Anthropic API key loaded: %s...", settings.ANTHROPIC_API_KEY[:12])
else:
    logger.warning("ANTHROPIC_API_KEY is not set — check .env at %s", ENV_PATH)

if settings.GEMINI_API_KEY:
    logger.info("Gemini API key loaded: %s... (AI analysis enabled)", settings.GEMINI_API_KEY[:12])
else:
    logger.info("GEMINI_API_KEY not set — analysis will use rule-based mock")
