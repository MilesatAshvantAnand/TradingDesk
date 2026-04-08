"""
In-memory cache shared across all services.
  - latest_prices  : {symbol: float}
  - price_history  : {symbol: deque(maxlen=500)}   — OHLCV bars
  - news_feed      : deque(maxlen=200)              — recent news items
  - signals        : deque(maxlen=200)              — emitted trade signals
  - open_orders    : {order_id: dict}
"""
from collections import deque
from typing import Dict, Deque, Any

latest_prices: Dict[str, float] = {}
price_history: Dict[str, Deque[dict]] = {}
news_feed:     Deque[dict] = deque(maxlen=200)
signals:       Deque[dict] = deque(maxlen=200)
open_orders:   Dict[str, dict] = {}


def init_symbols(symbols: list[str]) -> None:
    """Pre-create history deques for known symbols."""
    for sym in symbols:
        price_history.setdefault(sym, deque(maxlen=500))
        latest_prices.setdefault(sym, 0.0)


def push_bar(symbol: str, bar: dict) -> None:
    price_history[symbol].append(bar)
    latest_prices[symbol] = float(bar.get("close", bar.get("c", 0)))


def push_news(item: dict) -> None:
    news_feed.appendleft(item)


def push_signal(signal: dict) -> None:
    signals.appendleft(signal)
