"""환경변수(.env) 로드 및 KIS API 엔드포인트/계좌 설정."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _get_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "y")


@dataclass(frozen=True)
class Settings:
    app_key: str
    app_secret: str
    account_no: str
    account_product_cd: str
    env: str  # "virtual" | "real"

    max_position_ratio: float
    stop_loss_pct: float
    take_profit_pct: float
    max_order_qty: int

    telegram_bot_token: str
    telegram_chat_id: str

    @property
    def is_virtual(self) -> bool:
        return self.env.lower() == "virtual"

    @property
    def base_url(self) -> str:
        # 모의투자/실전투자 도메인이 다릅니다.
        if self.is_virtual:
            return "https://openapivts.koreainvestment.com:29443"
        return "https://openapi.koreainvestment.com:9443"

    @property
    def account_full_no(self) -> str:
        return f"{self.account_no}-{self.account_product_cd}"


def load_settings() -> Settings:
    return Settings(
        app_key=os.getenv("KIS_APP_KEY", ""),
        app_secret=os.getenv("KIS_APP_SECRET", ""),
        account_no=os.getenv("KIS_ACCOUNT_NO", ""),
        account_product_cd=os.getenv("KIS_ACCOUNT_PRODUCT_CD", "01"),
        env=os.getenv("KIS_ENV", "virtual"),
        max_position_ratio=float(os.getenv("MAX_POSITION_RATIO", "0.2")),
        stop_loss_pct=float(os.getenv("STOP_LOSS_PCT", "-0.05")),
        take_profit_pct=float(os.getenv("TAKE_PROFIT_PCT", "0.10")),
        max_order_qty=int(os.getenv("MAX_ORDER_QTY", "100")),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
    )
