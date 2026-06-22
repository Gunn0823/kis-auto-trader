"""KIS Open API OAuth 접근토큰 발급/캐싱/갱신, 주문용 hashkey 생성.

토큰은 발급 후 약 24시간 동안 유효합니다. 매 요청마다 새로 발급받으면
1일 발급 횟수 제한에 걸릴 수 있으므로 파일에 캐싱하여 재사용합니다.
"""
import json
import os
import time
from datetime import datetime, timedelta
from typing import Optional

import requests

from .config import Settings

_TOKEN_CACHE_PATH = os.path.join(os.path.dirname(__file__), "..", ".kis_token_cache.json")


class KisAuthError(Exception):
    """토큰 발급/갱신 실패 시 발생."""


class KisAuth:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._access_token: Optional[str] = None
        self._expires_at: Optional[datetime] = None
        self._load_cache()

    # ------------------------------------------------------------------ #
    # 캐시
    # ------------------------------------------------------------------ #
    def _load_cache(self) -> None:
        if not os.path.exists(_TOKEN_CACHE_PATH):
            return
        try:
            with open(_TOKEN_CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("env") != self.settings.env:
                return  # 모의/실전 전환 시 캐시 무효화
            expires_at = datetime.fromisoformat(data["expires_at"])
            if expires_at > datetime.now() + timedelta(minutes=5):
                self._access_token = data["access_token"]
                self._expires_at = expires_at
        except (json.JSONDecodeError, KeyError, ValueError):
            pass

    def _save_cache(self) -> None:
        data = {
            "env": self.settings.env,
            "access_token": self._access_token,
            "expires_at": self._expires_at.isoformat(),
        }
        with open(_TOKEN_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f)

    # ------------------------------------------------------------------ #
    # 토큰 발급
    # ------------------------------------------------------------------ #
    def get_access_token(self, force_refresh: bool = False) -> str:
        if (
            not force_refresh
            and self._access_token
            and self._expires_at
            and self._expires_at > datetime.now() + timedelta(minutes=5)
        ):
            return self._access_token

        url = f"{self.settings.base_url}/oauth2/tokenP"
        payload = {
            "grant_type": "client_credentials",
            "appkey": self.settings.app_key,
            "appsecret": self.settings.app_secret,
        }
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code != 200:
            raise KisAuthError(f"토큰 발급 실패 ({resp.status_code}): {resp.text}")

        body = resp.json()
        access_token = body.get("access_token")
        expires_in = int(body.get("expires_in", 86400))
        if not access_token:
            raise KisAuthError(f"토큰 응답에 access_token이 없습니다: {body}")

        self._access_token = access_token
        self._expires_at = datetime.now() + timedelta(seconds=expires_in)
        self._save_cache()
        return self._access_token

    # ------------------------------------------------------------------ #
    # 주문용 hashkey
    # ------------------------------------------------------------------ #
    def get_hashkey(self, body: dict) -> str:
        """주문 등 일부 API는 요청 바디에 대한 hashkey를 헤더에 포함해야 합니다."""
        url = f"{self.settings.base_url}/uapi/hashkey"
        headers = {
            "content-type": "application/json",
            "appkey": self.settings.app_key,
            "appsecret": self.settings.app_secret,
        }
        resp = requests.post(url, headers=headers, json=body, timeout=10)
        if resp.status_code != 200:
            raise KisAuthError(f"hashkey 발급 실패 ({resp.status_code}): {resp.text}")
        return resp.json()["HASH"]

    def auth_headers(self, tr_id: str, extra: Optional[dict] = None) -> dict:
        headers = {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.get_access_token()}",
            "appkey": self.settings.app_key,
            "appsecret": self.settings.app_secret,
            "tr_id": tr_id,
            "custtype": "P",
        }
        if extra:
            headers.update(extra)
        return headers
