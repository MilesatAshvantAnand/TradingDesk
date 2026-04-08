"""
FastAPI portal server.

Endpoints:
  GET  /              → trading dashboard HTML
  GET  /api/prices    → latest prices snapshot
  GET  /api/news      → recent news feed
  GET  /api/signals   → recent trade signals
  GET  /api/orders    → open orders
  GET  /api/account   → Alpaca account summary
  WS   /ws            → WebSocket push: prices + signals every second
  POST /api/cancel    → cancel all open orders (emergency stop)
"""
import asyncio
import json
from pathlib import Path
from datetime import datetime, timezone
from loguru import logger
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import data.data_store as store
from execution.order_manager import get_client, cancel_all

app = FastAPI(title="TradingDesk Portal")

# ── Serve static files ────────────────────────────────────────────────────────
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    html_file = STATIC_DIR / "index.html"
    return HTMLResponse(content=html_file.read_text(), status_code=200)


@app.get("/api/prices")
async def get_prices():
    return {"prices": store.latest_prices, "ts": datetime.now(timezone.utc).isoformat()}


@app.get("/api/news")
async def get_news(limit: int = 20):
    return {"news": list(store.news_feed)[:limit]}


@app.get("/api/signals")
async def get_signals(limit: int = 50):
    return {"signals": list(store.signals)[:limit]}


@app.get("/api/orders")
async def get_orders():
    return {"orders": list(store.open_orders.values())}


@app.get("/api/account")
async def get_account():
    try:
        client = get_client()
        acc = client.get_account()
        return {
            "equity":       float(acc.equity),
            "buying_power": float(acc.buying_power),
            "cash":         float(acc.cash),
            "pnl":          float(acc.equity) - float(acc.last_equity),
            "paper":        str(acc.account_number).startswith("PA"),
        }
    except Exception as e:
        return {"error": str(e)}


@app.post("/api/cancel")
async def emergency_cancel():
    cancel_all()
    return {"status": "all orders cancelled"}


# ── WebSocket live push ───────────────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        self.active.remove(ws)

    async def broadcast(self, data: str):
        for ws in list(self.active):
            try:
                await ws.send_text(data)
            except Exception:
                self.active.remove(ws)


manager = ConnectionManager()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            payload = {
                "prices":  store.latest_prices,
                "signals": list(store.signals)[:5],
                "orders":  list(store.open_orders.values()),
            }
            await manager.broadcast(json.dumps(payload))
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
