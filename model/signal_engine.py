"""
Signal engine — combines sentiment score with last-known price
to decide whether to emit a BUY or SELL signal.

Signal format:
    {
        "symbol":    "AAPL",
        "action":    "buy" | "sell",
        "sentiment": "positive" | "negative",
        "score":     0.94,
        "price":     185.30,
        "stop_loss": 181.59,
        "take_profit": 192.71,
        "news_headline": "...",
        "timestamp": "..."
    }
"""
from datetime import datetime, timezone
from loguru import logger
import config
import data.data_store as store
from execution.order_manager import place_signal


def evaluate_signal(
    symbol: str,
    label: str,
    score: float,
    news: dict,
) -> None:
    """
    Evaluate whether a sentiment event should become a trade signal.
    If threshold is met, the signal is emitted and sent to order_manager.
    """
    price = store.latest_prices.get(symbol, 0.0)
    if price == 0.0:
        logger.warning(f"No price data yet for {symbol}, skipping signal")
        return

    action = None
    if label == "positive" and score >= config.SENTIMENT_BUY_THRESH:
        action = "buy"
    elif label == "negative" and score >= config.SENTIMENT_SELL_THRESH:
        action = "sell"

    if action is None:
        return  # Sentiment below threshold — no trade

    stop_loss   = round(price * (1 - config.STOP_LOSS_PCT),   2) if action == "buy" else round(price * (1 + config.STOP_LOSS_PCT),   2)
    take_profit = round(price * (1 + config.TAKE_PROFIT_PCT), 2) if action == "buy" else round(price * (1 - config.TAKE_PROFIT_PCT), 2)

    signal = {
        "symbol":        symbol,
        "action":        action,
        "sentiment":     label,
        "score":         round(score, 4),
        "price":         price,
        "stop_loss":     stop_loss,
        "take_profit":   take_profit,
        "news_headline": news.get("headline", "")[:120],
        "timestamp":     datetime.now(timezone.utc).isoformat(),
    }

    store.push_signal(signal)
    logger.success(f"SIGNAL ▶ {action.upper()} {symbol} @ {price}  SL={stop_loss}  TP={take_profit}")
    place_signal(signal)
