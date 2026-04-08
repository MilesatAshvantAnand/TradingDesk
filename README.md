# TradingDesk 🚀

A highly advanced, news-driven quant trading bot and web portal.

## Architecture

```
data/           → Real-time market + news ingestion (Alpaca WebSocket)
model/          → Sentiment (FinBERT) + signal generation
execution/      → Order manager with stop-loss/take-profit via Alpaca API
portal/         → FastAPI backend + live trading dashboard (HTML/JS)
backtest/       → Event-driven backtesting engine
```

## Broker & Data
- **Broker / Execution**: [Alpaca Markets](https://alpaca.markets) — commission-free, full REST + WebSocket API, paper trading mode
- **Market Data**: Alpaca Data API v2 (powered by Polygon.io feeds)
- **News**: Alpaca News API (powered by Benzinga) — real-time + 6yr historical
- **Sentiment Model**: FinBERT (ProsusAI/finbert via HuggingFace Transformers)

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env          # fill in your Alpaca API keys
python main.py                # start data streams + portal
```

Open `http://localhost:8000` for the trading dashboard.

## Paper Trading First
All keys default to Alpaca's **paper trading** base URL. Switch to live by setting `ALPACA_BASE_URL=https://api.alpaca.markets` in `.env`.
