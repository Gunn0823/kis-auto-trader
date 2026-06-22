"""자동매매 실행 진입점.

사용 예:
    python scripts/run_trader.py --code 005930 --short 5 --long 20 --interval 60
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kis_trading.strategy import MovingAverageCrossStrategy  # noqa: E402
from kis_trading.trader import AutoTrader  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="KIS 이동평균 교차 자동매매")
    parser.add_argument("--code", required=True, help="종목코드 (예: 005930)")
    parser.add_argument("--short", type=int, default=5, help="단기 이동평균 기간")
    parser.add_argument("--long", type=int, default=20, help="장기 이동평균 기간")
    parser.add_argument("--interval", type=int, default=60, help="판단 주기(초)")
    args = parser.parse_args()

    strategy = MovingAverageCrossStrategy(short_window=args.short, long_window=args.long)
    trader = AutoTrader(stock_code=args.code, strategy=strategy)
    trader.run_forever(interval_sec=args.interval)


if __name__ == "__main__":
    main()
