"""
Order manager — translates trade signals into Alpaca bracket orders.

A bracket order has three legs:
  1. Entry  — market order
  2. Stop-loss  — attached stop order
  3. Take-profit — attached limit order

When either exit leg fills, Alpaca automatically cancels the other.
This is the core risk management mechanism of the system.

Alpaca docs: https://docs.alpaca.markets/docs/bracket-orders
"""
from __future__ import annotations
import threading
from loguru import logger
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import (
    MarketOrderRequest,
    TakeProfitRequest,
    StopLossRequest,
)
from alpaca.trading.enums import OrderSide, TimeInForce
import config
import data.data_store as store
from execution.risk import calc_position_size

# Singleton trading client (initialised lazily)
_client: TradingClient | None = None
_lock = threading.Lock()


def get_client() -> TradingClient:
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                _client = TradingClient(
                    api_key=config.ALPACA_API_KEY,
                    secret_key=config.ALPACA_SECRET_KEY,
                    paper=config.IS_PAPER,
                )
                logger.info(f"Alpaca TradingClient connected  paper={config.IS_PAPER}")
    return _client


def place_signal(signal: dict) -> None:
    """
    Place a bracket order for the given signal.
    Called from signal_engine in the asyncio event loop thread,
    so we run the blocking Alpaca call in a background thread.
    """
    threading.Thread(target=_place_bracket, args=(signal,), daemon=True).start()


def _place_bracket(signal: dict) -> None:
    """Blocking — runs in a background thread."""
    client = get_client()
    symbol      = signal["symbol"]
    action      = signal["action"]
    entry_price = signal["price"]
    stop_loss   = signal["stop_loss"]
    take_profit = signal["take_profit"]

    qty = calc_position_size(client, entry_price, stop_loss)
    side = OrderSide.BUY if action == "buy" else OrderSide.SELL

    req = MarketOrderRequest(
        symbol=symbol,
        qty=qty,
        side=side,
        time_in_force=TimeInForce.DAY,
        order_class="bracket",
        take_profit=TakeProfitRequest(limit_price=take_profit),
        stop_loss=StopLossRequest(stop_price=stop_loss),
    )

    try:
        order = client.submit_order(req)
        store.open_orders[str(order.id)] = {
            "id":          str(order.id),
            "symbol":      symbol,
            "side":        action,
            "qty":         qty,
            "status":      str(order.status),
            "stop_loss":   stop_loss,
            "take_profit": take_profit,
        }
        logger.success(f"Order placed  {action.upper()} {qty}x {symbol}  id={order.id}")
    except Exception as e:
        logger.error(f"Order failed for {symbol}: {e}")


def cancel_all() -> None:
    """Emergency cancel all open orders."""
    client = get_client()
    client.cancel_orders()
    logger.warning("All open orders cancelled.")
