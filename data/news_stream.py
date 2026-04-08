"""
Real-time news stream via Alpaca News API (Benzinga-powered).
Pushes raw news items into data_store and immediately triggers
sentiment scoring + signal emission.

Docs: https://docs.alpaca.markets/docs/real-time-news
"""
import asyncio
from datetime import datetime
from loguru import logger
from alpaca.data.live import NewsDataStream
from alpaca.data.models import News
import config
import data.data_store as store
from model.sentiment import score_text
from model.signal_engine import evaluate_signal


async def news_handler(news: News) -> None:
    """Fires for every incoming news article matching watched symbols."""
    item = {
        "id":        news.id,
        "headline":  news.headline,
        "summary":   news.summary or "",
        "symbols":   news.symbols,
        "url":       news.url,
        "timestamp": news.updated_at.isoformat() if news.updated_at else datetime.utcnow().isoformat(),
    }
    store.push_news(item)
    logger.info(f"News [{', '.join(news.symbols)}]: {news.headline[:80]}")

    # Score sentiment and decide whether to emit a trade signal
    text = item["headline"] + " " + item["summary"]
    label, score = score_text(text)
    logger.info(f"  Sentiment → {label} ({score:.3f})")

    for symbol in news.symbols:
        if symbol in config.WATCH_SYMBOLS:
            evaluate_signal(symbol=symbol, label=label, score=score, news=item)


async def run() -> None:
    """Start the news WebSocket. Runs indefinitely."""
    wss = NewsDataStream(
        api_key=config.ALPACA_API_KEY,
        secret_key=config.ALPACA_SECRET_KEY,
    )
    wss.subscribe_news(news_handler, *config.WATCH_SYMBOLS)
    logger.info(f"News stream started for {config.WATCH_SYMBOLS}")
    await wss._run_forever()
