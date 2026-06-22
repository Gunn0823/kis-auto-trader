"""KIS Open API REST 래퍼: 국내주식 현재가/일봉 조회, 잔고조회, 주문.

tr_id는 KIS Developers 문서 기준이며, 모의투자(V로 시작)와 실전투자(T로 시작)에서
서로 다른 값을 사용하는 경우가 있습니다. 최신 스펙은 공식 문서를 반드시 확인하세요.
https://apiportal.koreainvestment.com
"""
from typing import Literal

import pandas as pd
import requests

from .auth import KisAuth
from .config import Settings

OrderSide = Literal["buy", "sell"]


class KisApiError(Exception):
    pass


class KisApiClient:
    def __init__(self, settings: Settings, auth: KisAuth):
        self.settings = settings
        self.auth = auth

    # ------------------------------------------------------------------ #
    # 시세 조회
    # ------------------------------------------------------------------ #
    def get_current_price(self, stock_code: str) -> dict:
        """국내주식 현재가 시세 조회."""
        url = f"{self.settings.base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
        headers = self.auth.auth_headers(tr_id="FHKST01010100")
        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": stock_code,
        }
        resp = requests.get(url, headers=headers, params=params, timeout=10)
        self._raise_for_status(resp)
        return resp.json().get("output", {})

    def get_daily_ohlcv(
        self,
        stock_code: str,
        start_date: str,
        end_date: str,
        period: Literal["D", "W", "M"] = "D",
    ) -> pd.DataFrame:
        """국내주식 일/주/월봉 시세 조회. 날짜 형식: YYYYMMDD"""
        url = (
            f"{self.settings.base_url}"
            "/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"
        )
        headers = self.auth.auth_headers(tr_id="FHKST03010100")
        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": stock_code,
            "FID_INPUT_DATE_1": start_date,
            "FID_INPUT_DATE_2": end_date,
            "FID_PERIOD_DIV_CODE": period,
            "FID_ORG_ADJ_PRC": "0",
        }
        resp = requests.get(url, headers=headers, params=params, timeout=10)
        self._raise_for_status(resp)
        rows = resp.json().get("output2", [])
        if not rows:
            return pd.DataFrame(
                columns=["date", "open", "high", "low", "close", "volume"]
            )

        df = pd.DataFrame(rows)
        df = df.rename(
            columns={
                "stck_bsop_date": "date",
                "stck_oprc": "open",
                "stck_hgpr": "high",
                "stck_lwpr": "low",
                "stck_clpr": "close",
                "acml_vol": "volume",
            }
        )[["date", "open", "high", "low", "close", "volume"]]

        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
        return df.sort_values("date").reset_index(drop=True)

    # ------------------------------------------------------------------ #
    # 계좌/잔고
    # ------------------------------------------------------------------ #
    def get_balance(self) -> dict:
        """계좌 잔고 조회 (보유종목 + 예수금 요약)."""
        tr_id = "VTTC8434R" if self.settings.is_virtual else "TTTC8434R"
        url = f"{self.settings.base_url}/uapi/domestic-stock/v1/trading/inquire-balance"
        headers = self.auth.auth_headers(tr_id=tr_id)
        params = {
            "CANO": self.settings.account_no,
            "ACNT_PRDT_CD": self.settings.account_product_cd,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "01",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }
        resp = requests.get(url, headers=headers, params=params, timeout=10)
        self._raise_for_status(resp)
        body = resp.json()
        return {
            "holdings": body.get("output1", []),
            "summary": (body.get("output2") or [{}])[0],
        }

    # ------------------------------------------------------------------ #
    # 주문
    # ------------------------------------------------------------------ #
    def send_order(
        self,
        stock_code: str,
        quantity: int,
        side: OrderSide,
        price: int = 0,
        order_type: Literal["market", "limit"] = "market",
    ) -> dict:
        """국내주식 현금 매수/매도 주문.

        price=0, order_type="market" 이면 시장가 주문입니다.
        """
        if self.settings.is_virtual:
            tr_id = "VTTC0802U" if side == "buy" else "VTTC0801U"
        else:
            tr_id = "TTTC0802U" if side == "buy" else "TTTC0801U"

        ord_dvsn = "01" if order_type == "market" else "00"  # 01:시장가, 00:지정가

        body = {
            "CANO": self.settings.account_no,
            "ACNT_PRDT_CD": self.settings.account_product_cd,
            "PDNO": stock_code,
            "ORD_DVSN": ord_dvsn,
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(price) if order_type == "limit" else "0",
        }

        hashkey = self.auth.get_hashkey(body)
        headers = self.auth.auth_headers(tr_id=tr_id, extra={"hashkey": hashkey})

        url = f"{self.settings.base_url}/uapi/domestic-stock/v1/trading/order-cash"
        resp = requests.post(url, headers=headers, json=body, timeout=10)
        self._raise_for_status(resp)
        return resp.json()

    # ------------------------------------------------------------------ #
    @staticmethod
    def _raise_for_status(resp: requests.Response) -> None:
        if resp.status_code != 200:
            raise KisApiError(f"API 호출 실패 ({resp.status_code}): {resp.text}")
        body = resp.json()
        rt_cd = body.get("rt_cd")
        if rt_cd is not None and rt_cd != "0":
            raise KisApiError(f"API 오류 응답: {body.get('msg1', body)}")
