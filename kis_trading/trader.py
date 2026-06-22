"""실시간(폴링 방식) 자동매매 메인 루프.

매 interval초마다 최근 OHLCV를 조회하여 이동평균 교차 신호를 확인하고,
신호와 리스크 관리 규칙에 따라 매수/매도 주문을 실행합니다.

실시간 체결가는 KIS WebSocket(H0STCNT0)으로도 받을 수 있지만, 이 예제는
구현을 단순화하기 위해 REST 폴링 방식을 사용합니다. 운영 환경에서는
거래소 운영시간(평일 09:00~15:30, KST) 내에서만 실행하세요.
"""
import time
from datetime import datetime, timedelta
from typing import Optional

from .api_client import KisApiClient, KisApiError
from .auth import KisAuth
from .config import Settings, load_settings
from .notifier import Notifier
from .risk_manager import Position, RiskManager
from .strategy import MovingAverageCrossStrategy, Signal


class AutoTrader:
    def __init__(
        self,
        stock_code: str,
        strategy: MovingAverageCrossStrategy,
        settings: Optional[Settings] = None,
    ):
        self.stock_code = stock_code
        self.strategy = strategy
        self.settings = settings or load_settings()

        self.auth = KisAuth(self.settings)
        self.api = KisApiClient(self.settings, self.auth)
        self.risk = RiskManager(self.settings)
        self.notifier = Notifier(self.settings)

    def _lookback_window_days(self) -> int:
        # 주말/공휴일을 감안해 장기 이동평균 계산에 필요한 캘린더일 수를 넉넉히 확보합니다.
        return self.strategy.long_window * 3 + 10

    def fetch_recent_ohlcv(self):
        end = datetime.now()
        start = end - timedelta(days=self._lookback_window_days())
        return self.api.get_daily_ohlcv(
            self.stock_code,
            start_date=start.strftime("%Y%m%d"),
            end_date=end.strftime("%Y%m%d"),
        )

    def get_current_position(self) -> Position:
        balance = self.api.get_balance()
        for h in balance["holdings"]:
            if h.get("pdno") == self.stock_code:
                return Position(
                    stock_code=self.stock_code,
                    quantity=int(h.get("hldg_qty", 0)),
                    avg_price=float(h.get("pchs_avg_pric", 0)),
                )
        return Position(stock_code=self.stock_code, quantity=0, avg_price=0.0)

    def step(self) -> None:
        """한 번의 판단/주문 사이클을 실행합니다."""
        df = self.fetch_recent_ohlcv()
        if df.empty:
            self.notifier.send(f"[{self.stock_code}] 시세 데이터를 가져오지 못했습니다.")
            return

        current_price = float(df["close"].iloc[-1])
        position = self.get_current_position()

        # 1) 리스크 관리: 보유 중이면 손절/익절 먼저 확인
        if position.quantity > 0:
            if self.risk.should_stop_loss(position, current_price):
                self._sell_all(position, reason="손절")
                return
            if self.risk.should_take_profit(position, current_price):
                self._sell_all(position, reason="익절")
                return

        # 2) 전략 신호 확인
        signal = self.strategy.generate_signal(df)

        if signal == Signal.BUY and position.quantity == 0:
            self._buy(current_price)
        elif signal == Signal.SELL and position.quantity > 0:
            self._sell_all(position, reason="전략 매도신호")
        else:
            print(f"[{self.stock_code}] signal={signal.value}, price={current_price}, "
                  f"position_qty={position.quantity} -> HOLD")

    def _buy(self, current_price: float) -> None:
        balance = self.api.get_balance()
        available_cash = float(balance["summary"].get("dnca_tot_amt", 0))
        qty = self.risk.calc_buy_quantity(available_cash, current_price)
        if qty <= 0:
            self.notifier.send(f"[{self.stock_code}] 매수 신호이지만 가용 예수금 부족으로 주문하지 않았습니다.")
            return
        try:
            result = self.api.send_order(self.stock_code, qty, side="buy")
            self.notifier.send(
                f"✅ [{self.stock_code}] 매수 주문 완료: {qty}주 @~{current_price:.0f}원\n{result.get('msg1', '')}"
            )
        except KisApiError as exc:
            self.notifier.send(f"❌ [{self.stock_code}] 매수 주문 실패: {exc}")

    def _sell_all(self, position: Position, reason: str) -> None:
        try:
            result = self.api.send_order(self.stock_code, position.quantity, side="sell")
            self.notifier.send(
                f"✅ [{self.stock_code}] 매도({reason}) 주문 완료: {position.quantity}주\n{result.get('msg1', '')}"
            )
        except KisApiError as exc:
            self.notifier.send(f"❌ [{self.stock_code}] 매도 주문 실패: {exc}")

    def run_forever(self, interval_sec: int = 60) -> None:
        self.notifier.send(f"🚀 자동매매 시작: {self.stock_code} (env={self.settings.env})")
        while True:
            try:
                self.step()
            except Exception as exc:  # noqa: BLE001 - 운영 중 예외로 루프가 죽지 않도록 함
                self.notifier.send(f"⚠️ 예기치 않은 오류: {exc}")
            time.sleep(interval_sec)
