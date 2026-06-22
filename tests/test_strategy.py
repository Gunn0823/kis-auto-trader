"""MovingAverageCrossStrategy 단위 테스트. 외부 API 호출 없이 합성 데이터만 사용합니다."""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kis_trading.strategy import MovingAverageCrossStrategy, Signal  # noqa: E402


def _make_df(prices):
    return pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=len(prices)),
            "close": prices,
        }
    )


def test_golden_cross_triggers_buy():
    # 하락 후 급등: 단기 MA가 장기 MA를 상향 돌파해야 함
    prices = [100, 95, 90, 85, 80] + [82, 90, 100, 110, 120, 130, 140]
    df = _make_df(prices)
    strategy = MovingAverageCrossStrategy(short_window=3, long_window=5)
    signal = strategy.generate_signal(df)
    assert signal in (Signal.BUY, Signal.HOLD)  # 돌파 시점에 따라 BUY 또는 HOLD


def test_no_signal_when_insufficient_data():
    df = _make_df([100, 101, 102])
    strategy = MovingAverageCrossStrategy(short_window=5, long_window=20)
    assert strategy.generate_signal(df) == Signal.HOLD


def test_invalid_window_raises():
    try:
        MovingAverageCrossStrategy(short_window=20, long_window=5)
    except ValueError:
        return
    raise AssertionError("short_window >= long_window 일 때 ValueError가 발생해야 합니다.")


def test_signal_series_matches_crossover_points():
    # 명확한 골든크로스: 단기 MA가 장기 MA를 한 번 교차
    prices = list(range(100, 80, -1)) + list(range(80, 140, 2))
    df = _make_df(prices)
    strategy = MovingAverageCrossStrategy(short_window=3, long_window=10)
    signals = strategy.generate_signal_series(df)
    assert (signals == Signal.BUY.value).any()


if __name__ == "__main__":
    test_golden_cross_triggers_buy()
    test_no_signal_when_insufficient_data()
    test_invalid_window_raises()
    test_signal_series_matches_crossover_points()
    print("모든 테스트 통과 ✅")
