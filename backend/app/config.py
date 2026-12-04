"""Configuration loader for PuneGo."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = ROOT_DIR / "config" / "punego.yaml"


@lru_cache(maxsize=1)
def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load YAML configuration from config/punego.yaml."""
    path = Path(config_path) if config_path else Path(os.environ.get("PUNEGO_CONFIG", DEFAULT_CONFIG_PATH))
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def get_gemini_api_key() -> str | None:
    """Return GEMINI_API_KEY from environment if set and non-empty."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    return key or None


def get_router_backend() -> str:
    """Return configured router backend ('raptor' or 'otp')."""
    return os.environ.get("PUNEGO_ROUTER_BACKEND", "raptor").strip().lower()


def get_otp_base_url() -> str:
    """Return OpenTripPlanner base URL if OTP mode is enabled."""
    return os.environ.get("OTP_BASE_URL", "http://localhost:8080/otp/routers/default").rstrip("/")
