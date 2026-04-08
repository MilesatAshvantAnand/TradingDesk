"""
Position sizing and risk calculations.

Strategy: Fixed fractional risk
  - Risk RISK_PER_TRADE_PCT of account equity per trade
  - Position size = (equity * risk_pct) / dollar_risk_per_share
  - dollar_risk_per_share = entry_price - stop_loss  (for longs)

Reference: Van Tharp, "Trade Your Way to Financial Freedom"
"""
from loguru import logger
from alpaca.trading.client import TradingClient
import config


def get_buying_power(client: TradingClient) -> float:
    account = client.get_account()
    return float(account.buying_power)


def get_equity(client: TradingClient) -> float:
    account = client.get_account()
    return float(account.equity)


def calc_position_size(
    client: TradingClient,
    entry_price: float,
    stop_loss: float,
) -> int:
    """
    Returns integer share quantity to trade.
    Minimum 1 share.
    """
    equity = get_equity(client)
    risk_dollars = equity * config.RISK_PER_TRADE_PCT
    dollar_risk_per_share = abs(entry_price - stop_loss)

    if dollar_risk_per_share == 0:
        return 1

    qty = int(risk_dollars / dollar_risk_per_share)
    qty = max(1, qty)
    logger.debug(f"Position size: equity={equity:.0f}  risk={risk_dollars:.2f}  qty={qty}")
    return qty
