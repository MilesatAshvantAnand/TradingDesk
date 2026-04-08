"""
Simple event-driven backtester.

Usage example:
    from backtest.engine import Backtest, SentimentStrategy
    import pandas as pd

    bars_df   = pd.read_csv("data/AAPL_1min.csv", parse_dates=["timestamp"])
    news_df   = pd.read_csv("data/AAPL_news.csv", parse_dates=["timestamp"])
    bt        = Backtest(bars_df, news_df, initial_capital=100_000)
    result    = bt.run(SentimentStrategy())
    print(result)

The backtest processes bars and news in chronological order,
passing each event to the strategy which can emit Order objects.
Results include equity curve, trade log, Sharpe ratio, and max drawdown.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import pandas as pd
import numpy as np


@dataclass
class Order:
    symbol: str
    side: str           # 'buy' | 'sell'
    qty: int
    stop_loss: float
    take_profit: float


@dataclass
class Position:
    symbol: str
    side: str
    qty: int
    entry_price: float
    stop_loss: float
    take_profit: float
    entry_time: pd.Timestamp = None


class SentimentStrategy:
    """Reference strategy — override this class for custom logic."""

    BUY_THRESH  = 0.75
    SELL_THRESH = 0.75
    STOP_PCT    = 0.02
    TP_PCT      = 0.04

    def on_news(self, news_row: pd.Series, price: float) -> Optional[Order]:
        label = str(news_row.get("label", "")).lower()
        score = float(news_row.get("score", 0))
        symbol = str(news_row.get("symbol", ""))

        if label == "positive" and score >= self.BUY_THRESH:
            return Order(
                symbol=symbol, side="buy", qty=1,
                stop_loss=round(price * (1 - self.STOP_PCT), 2),
                take_profit=round(price * (1 + self.TP_PCT), 2),
            )
        elif label == "negative" and score >= self.SELL_THRESH:
            return Order(
                symbol=symbol, side="sell", qty=1,
                stop_loss=round(price * (1 + self.STOP_PCT), 2),
                take_profit=round(price * (1 - self.TP_PCT), 2),
            )
        return None


class Backtest:
    def __init__(self, bars: pd.DataFrame, news: pd.DataFrame, initial_capital: float = 100_000.0):
        self.bars    = bars.sort_values("timestamp").reset_index(drop=True)
        self.news    = news.sort_values("timestamp").reset_index(drop=True)
        self.capital = initial_capital
        self.equity  = initial_capital

    def run(self, strategy: SentimentStrategy) -> dict:
        positions: list[Position] = []
        trades: list[dict] = []
        equity_curve: list[dict] = []

        news_idx = 0
        total_news = len(self.news)

        for _, bar in self.bars.iterrows():
            bar_time = bar["timestamp"]
            close    = float(bar["close"])
            symbol   = str(bar["symbol"])

            # Process any news events up to this bar's time
            while news_idx < total_news and self.news.loc[news_idx, "timestamp"] <= bar_time:
                row   = self.news.loc[news_idx]
                order = strategy.on_news(row, close)
                if order and order.symbol == symbol:
                    positions.append(Position(
                        symbol=order.symbol, side=order.side, qty=order.qty,
                        entry_price=close,
                        stop_loss=order.stop_loss, take_profit=order.take_profit,
                        entry_time=bar_time,
                    ))
                news_idx += 1

            # Check exit conditions for open positions
            still_open = []
            for pos in positions:
                if pos.symbol != symbol:
                    still_open.append(pos)
                    continue

                exited = False
                pnl = 0.0

                if pos.side == "buy":
                    if bar["low"] <= pos.stop_loss:
                        pnl = (pos.stop_loss - pos.entry_price) * pos.qty
                        exited = True; reason = "stop_loss"
                    elif bar["high"] >= pos.take_profit:
                        pnl = (pos.take_profit - pos.entry_price) * pos.qty
                        exited = True; reason = "take_profit"
                else:  # sell
                    if bar["high"] >= pos.stop_loss:
                        pnl = (pos.entry_price - pos.stop_loss) * pos.qty
                        exited = True; reason = "stop_loss"
                    elif bar["low"] <= pos.take_profit:
                        pnl = (pos.entry_price - pos.take_profit) * pos.qty
                        exited = True; reason = "take_profit"

                if exited:
                    self.equity += pnl
                    trades.append({"symbol": pos.symbol, "side": pos.side, "entry": pos.entry_price,
                                   "exit_reason": reason, "pnl": round(pnl, 2),
                                   "entry_time": pos.entry_time, "exit_time": bar_time})
                else:
                    still_open.append(pos)

            positions = still_open
            equity_curve.append({"timestamp": bar_time, "equity": round(self.equity, 2)})

        equity_df = pd.DataFrame(equity_curve).set_index("timestamp")
        trades_df = pd.DataFrame(trades)

        # Performance metrics
        returns   = equity_df["equity"].pct_change().dropna()
        sharpe    = float((returns.mean() / returns.std()) * np.sqrt(252 * 390)) if returns.std() > 0 else 0.0
        max_dd    = float((equity_df["equity"] / equity_df["equity"].cummax() - 1).min())
        total_pnl = self.equity - 100_000.0

        return {
            "final_equity":     round(self.equity, 2),
            "total_pnl":        round(total_pnl, 2),
            "total_pnl_pct":    round(total_pnl / 100_000 * 100, 2),
            "sharpe_ratio":     round(sharpe, 3),
            "max_drawdown_pct": round(max_dd * 100, 2),
            "total_trades":     len(trades_df),
            "win_rate_pct":     round(float((trades_df["pnl"] > 0).mean() * 100), 1) if len(trades_df) > 0 else 0.0,
            "equity_curve":     equity_df,
            "trades":           trades_df,
        }
