"""이동평균 교차 전략 백테스트 엔진.

수수료/슬리피지를 단순화한 형태로 반영하며, 결과로 수익률·MDD·승률 등을 반환합니다.
"""
from dataclasses import dataclass, field

import pandas as pd

from .strategy import MovingAverageCrossStrategy, Signal


@dataclass
class BacktestResult:
    final_equity: float
    total_return_pct: float
    max_drawdown_pct: float
    num_trades: int
    win_rate_pct: float
    equity_curve: pd.Series = field(repr=False)
    trades: pd.DataFrame = field(repr=False)


class Backtester:
    def __init__(
        self,
        strategy: MovingAverageCrossStrategy,
        initial_cash: float = 10_000_000,
        fee_pct: float = 0.00015,
        tax_pct: float = 0.0023,
    ):
        self.strategy = strategy
        self.initial_cash = initial_cash
        self.fee_pct = fee_pct  # 매수/매도 시 수수료
        self.tax_pct = tax_pct  # 매도 시 거래세 (국내주식 매도분에만 부과)

    def run(self, df: pd.DataFrame) -> BacktestResult:
        df = df.reset_index(drop=True)
        signals = self.strategy.generate_signal_series(df)

        cash = self.initial_cash
        shares = 0
        entry_price = 0.0
        equity_curve = []
        trade_records = []

        for i, row in df.iterrows():
            price = row["close"]
            signal = signals.iloc[i]

            if signal == Signal.BUY.value and shares == 0:
                buy_amount = cash
                shares = int(buy_amount / (price * (1 + self.fee_pct)))
                if shares > 0:
                    cost = shares * price * (1 + self.fee_pct)
                    cash -= cost
                    entry_price = price
                    trade_records.append(
                        {"date": row["date"], "side": "BUY", "price": price, "qty": shares}
                    )

            elif signal == Signal.SELL.value and shares > 0:
                proceeds = shares * price * (1 - self.fee_pct - self.tax_pct)
                cash += proceeds
                trade_records.append(
                    {
                        "date": row["date"],
                        "side": "SELL",
                        "price": price,
                        "qty": shares,
                        "pnl_pct": (price - entry_price) / entry_price * 100,
                    }
                )
                shares = 0
                entry_price = 0.0

            equity_curve.append(cash + shares * price)

        equity_series = pd.Series(equity_curve, index=df["date"])

        final_equity = equity_series.iloc[-1] if len(equity_series) else self.initial_cash
        total_return_pct = (final_equity / self.initial_cash - 1) * 100

        running_max = equity_series.cummax()
        drawdown = (equity_series - running_max) / running_max
        max_drawdown_pct = drawdown.min() * 100 if len(drawdown) else 0.0

        trades_df = pd.DataFrame(trade_records)
        sell_trades = trades_df[trades_df["side"] == "SELL"] if not trades_df.empty else trades_df
        num_trades = len(sell_trades)
        win_rate_pct = (
            (sell_trades["pnl_pct"] > 0).mean() * 100 if num_trades > 0 else 0.0
        )

        return BacktestResult(
            final_equity=final_equity,
            total_return_pct=total_return_pct,
            max_drawdown_pct=max_drawdown_pct,
            num_trades=num_trades,
            win_rate_pct=win_rate_pct,
            equity_curve=equity_series,
            trades=trades_df,
        )
