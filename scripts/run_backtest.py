"""백테스트 실행 진입점.

사용 예:
    python scripts/run_backtest.py --code 005930 --short 5 --long 20 \
        --start 20240101 --end 20241231
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kis_trading.api_client import KisApiClient  # noqa: E402
from kis_trading.auth import KisAuth  # noqa: E402
from kis_trading.backtest import Backtester  # noqa: E402
from kis_trading.config import load_settings  # noqa: E402
from kis_trading.strategy import MovingAverageCrossStrategy  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="이동평균 교차 전략 백테스트")
    parser.add_argument("--code", required=True, help="종목코드 (예: 005930)")
    parser.add_argument("--short", type=int, default=5)
    parser.add_argument("--long", type=int, default=20)
    parser.add_argument("--start", required=True, help="YYYYMMDD")
    parser.add_argument("--end", required=True, help="YYYYMMDD")
    parser.add_argument("--cash", type=float, default=10_000_000)
    args = parser.parse_args()

    settings = load_settings()
    auth = KisAuth(settings)
    api = KisApiClient(settings, auth)

    print(f"{args.code} 시세 데이터 조회 중 ({args.start} ~ {args.end}) ...")
    df = api.get_daily_ohlcv(args.code, start_date=args.start, end_date=args.end)
    if df.empty:
        print("조회된 데이터가 없습니다. 종목코드/기간을 확인하세요.")
        return

    strategy = MovingAverageCrossStrategy(short_window=args.short, long_window=args.long)
    backtester = Backtester(strategy=strategy, initial_cash=args.cash)
    result = backtester.run(df)

    print("\n=== 백테스트 결과 ===")
    print(f"최종 자산      : {result.final_equity:,.0f}원")
    print(f"총 수익률      : {result.total_return_pct:.2f}%")
    print(f"최대 낙폭(MDD) : {result.max_drawdown_pct:.2f}%")
    print(f"매도 거래 횟수 : {result.num_trades}")
    print(f"승률           : {result.win_rate_pct:.2f}%")


if __name__ == "__main__":
    main()
