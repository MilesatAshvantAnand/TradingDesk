"""
Real-time price stream via Alpaca Data API v2 WebSocket.
Subscribes to 1-minute bars for all WATCH_SYMBOLS and writes into data_store.

Docs: https://docs.alpaca.markets/docs/real-time-stock-pricing-data
"""
import asyncio
from loguru import logger
from alpaca.data.live import StockDataStream
from alpaca.data.models import Bar
import config
import data.data_store as store


async def bar_handler(bar: Bar) -> None:
    """Called by Alpaca SDK for every new 1-min bar."""
    payload = {
        "symbol":    bar.symbol,
        "open":      float(bar.open),
        "high":      float(bar.high),
        "low":       float(bar.low),
        "close":     float(bar.close),
        "volume":    int(bar.volume),
        "timestamp": bar.timestamp.isoformat(),
    }
    store.push_bar(bar.symbol, payload)
    logger.debug(f"Bar  {bar.symbol}  close={bar.close}")


async def run() -> None:
    """Start the market data WebSocket. Runs indefinitely."""
    wss = StockDataStream(
        api_key=config.ALPACA_API_KEY,
        secret_key=config.ALPACA_SECRET_KEY,
        feed="iex",     # free tier; change to 'sip' on paid plan
    )
    wss.subscribe_bars(bar_handler, *config.WATCH_SYMBOLS)
    logger.info(f"Market stream started for {config.WATCH_SYMBOLS}")
    await wss._run_forever()
