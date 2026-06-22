"""이동평균(MA) 교차 전략.

단기 이동평균이 장기 이동평균을 상향 돌파하면 BUY(골든크로스),
하향 돌파하면 SELL(데드크로스) 신호를 생성합니다.
"""
from enum import Enum

import pandas as pd


class Signal(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class MovingAverageCrossStrategy:
    def __init__(self, short_window: int = 5, long_window: int = 20):
        if short_window >= long_window:
            raise ValueError("short_window는 long_window보다 작아야 합니다.")
        self.short_window = short_window
        self.long_window = long_window

    def compute_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """OHLCV DataFrame(close 컬럼 필요)에 이동평균 컬럼을 추가합니다."""
        out = df.copy()
        out["ma_short"] = out["close"].rolling(window=self.short_window).mean()
        out["ma_long"] = out["close"].rolling(window=self.long_window).mean()
        return out

    def generate_signal(self, df: pd.DataFrame) -> Signal:
        """가장 마지막 시점의 매매 신호를 반환합니다.

        df는 시간순으로 정렬된 OHLCV 데이터이며 최소
        (long_window + 1)개 이상의 행이 있어야 의미있는 신호가 나옵니다.
        """
        ind = self.compute_indicators(df)
        if len(ind) < self.long_window + 1 or ind["ma_long"].isna().iloc[-2:].any():
            return Signal.HOLD

        prev_short, prev_long = ind["ma_short"].iloc[-2], ind["ma_long"].iloc[-2]
        curr_short, curr_long = ind["ma_short"].iloc[-1], ind["ma_long"].iloc[-1]

        golden_cross = prev_short <= prev_long and curr_short > curr_long
        dead_cross = prev_short >= prev_long and curr_short < curr_long

        if golden_cross:
            return Signal.BUY
        if dead_cross:
            return Signal.SELL
        return Signal.HOLD

    def generate_signal_series(self, df: pd.DataFrame) -> pd.Series:
        """백테스트용: 전체 구간에 대한 신호 시리즈를 반환합니다."""
        ind = self.compute_indicators(df)
        diff = ind["ma_short"] - ind["ma_long"]
        prev_diff = diff.shift(1)

        signals = pd.Series(Signal.HOLD.value, index=df.index)
        signals[(prev_diff <= 0) & (diff > 0)] = Signal.BUY.value
        signals[(prev_diff >= 0) & (diff < 0)] = Signal.SELL.value
        return signals
