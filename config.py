"""Central config — reads from .env via python-dotenv."""
from dotenv import load_dotenv
import os

load_dotenv()

# ── Alpaca ────────────────────────────────────────────────────────────────────
ALPACA_API_KEY    = os.getenv("ALPACA_API_KEY", "")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY", "")
ALPACA_BASE_URL   = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
IS_PAPER          = "paper" in ALPACA_BASE_URL

# ── Strategy ──────────────────────────────────────────────────────────────────
WATCH_SYMBOLS         = [s.strip() for s in os.getenv("WATCH_SYMBOLS", "AAPL,TSLA,NVDA").split(",")]
SENTIMENT_BUY_THRESH  = float(os.getenv("SENTIMENT_BUY_THRESHOLD",  "0.75"))
SENTIMENT_SELL_THRESH = float(os.getenv("SENTIMENT_SELL_THRESHOLD", "0.75"))
RISK_PER_TRADE_PCT    = float(os.getenv("RISK_PER_TRADE_PCT",       "0.01"))
STOP_LOSS_PCT         = float(os.getenv("STOP_LOSS_PCT",            "0.02"))
TAKE_PROFIT_PCT       = float(os.getenv("TAKE_PROFIT_PCT",          "0.04"))

# ── Portal ────────────────────────────────────────────────────────────────────
PORTAL_HOST = os.getenv("PORTAL_HOST", "0.0.0.0")
PORTAL_PORT = int(os.getenv("PORTAL_PORT", "8000"))
