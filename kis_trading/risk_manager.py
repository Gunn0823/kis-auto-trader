"""손절/익절 판단 및 주문 수량(포지션 사이징) 계산."""
from dataclasses import dataclass

from .config import Settings


@dataclass
class Position:
    stock_code: str
    quantity: int
    avg_price: float


class RiskManager:
    def __init__(self, settings: Settings):
        self.settings = settings

    def should_stop_loss(self, position: Position, current_price: float) -> bool:
        if position.quantity <= 0 or position.avg_price <= 0:
            return False
        change_pct = (current_price - position.avg_price) / position.avg_price
        return change_pct <= self.settings.stop_loss_pct

    def should_take_profit(self, position: Position, current_price: float) -> bool:
        if position.quantity <= 0 or position.avg_price <= 0:
            return False
        change_pct = (current_price - position.avg_price) / position.avg_price
        return change_pct >= self.settings.take_profit_pct

    def calc_buy_quantity(
        self, available_cash: float, current_price: float
    ) -> int:
        """가용 예수금과 종목당 최대 투자 비중을 고려해 매수 수량을 계산합니다."""
        if current_price <= 0:
            return 0
        budget = available_cash * self.settings.max_position_ratio
        qty = int(budget // current_price)
        return max(0, min(qty, self.settings.max_order_qty))
