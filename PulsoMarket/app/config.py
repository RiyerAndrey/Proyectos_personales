from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY", "").strip()
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "").strip()
HISTORY_CACHE_TTL = int(os.getenv("HISTORY_CACHE_TTL", "21600"))
QUOTE_CACHE_TTL = int(os.getenv("QUOTE_CACHE_TTL", "90"))
NEWS_CACHE_TTL = int(os.getenv("NEWS_CACHE_TTL", "600"))

APP_NAME = "PulsoMarket"
APP_VERSION = "0.1.0"
