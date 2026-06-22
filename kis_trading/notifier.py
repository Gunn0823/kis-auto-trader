"""텔레그램 봇으로 매매 체결/에러 알림을 전송합니다.

TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID가 설정되지 않으면 알림은 콘솔 출력으로 대체됩니다.
"""
import requests

from .config import Settings


class Notifier:
    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def enabled(self) -> bool:
        return bool(self.settings.telegram_bot_token and self.settings.telegram_chat_id)

    def send(self, message: str) -> None:
        if not self.enabled:
            print(f"[notify] {message}")
            return
        url = f"https://api.telegram.org/bot{self.settings.telegram_bot_token}/sendMessage"
        try:
            requests.post(
                url,
                json={"chat_id": self.settings.telegram_chat_id, "text": message},
                timeout=5,
            )
        except requests.RequestException as exc:
            print(f"[notify] 텔레그램 전송 실패: {exc} | 원본 메시지: {message}")
