"""
TradingDesk — Main entry point.

Starts three concurrent services:
  1. Market data stream  (Alpaca WebSocket → price bars)
  2. News stream         (Alpaca/Benzinga WebSocket → sentiment → signals)
  3. Portal server       (FastAPI + WebSocket push to browser)

Run:
    python main.py

Then open http://localhost:8000
"""
import asyncio
import uvicorn
from loguru import logger
import config
import data.data_store as store
from data.market_stream import run as run_market_stream
from data.news_stream import run as run_news_stream
from portal.server import app


async def start_portal():
    """Run FastAPI via uvicorn inside the existing event loop."""
    cfg = uvicorn.Config(
        app=app,
        host=config.PORTAL_HOST,
        port=config.PORTAL_PORT,
        log_level="warning",
    )
    server = uvicorn.Server(cfg)
    await server.serve()


async def main():
    logger.info("=" * 60)
    logger.info(f"  TradingDesk  |  paper={config.IS_PAPER}")
    logger.info(f"  Watching: {config.WATCH_SYMBOLS}")
    logger.info("=" * 60)

    store.init_symbols(config.WATCH_SYMBOLS)

    await asyncio.gather(
        run_market_stream(),
        run_news_stream(),
        start_portal(),
    )


if __name__ == "__main__":
    asyncio.run(main())
