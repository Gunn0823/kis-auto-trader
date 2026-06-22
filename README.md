# KIS Auto Trader

한국투자증권(KIS, 한투) Open API를 사용한 **국내 주식 자동매매 시스템**입니다.
이동평균(MA) 교차 전략을 기본 전략으로 탑재하고 있으며, 모의투자/실전투자 환경을 모두 지원합니다.

> ⚠️ **투자 주의사항**
> 이 프로젝트는 학습·연구 목적의 예제이며 투자 자문이 아닙니다. 실전 계좌에 연결하여 사용할 경우 발생하는 모든 손익은 사용자 본인의 책임입니다. 반드시 모의투자(Virtual) 환경에서 충분히 검증한 후 실전에 적용하세요.

## 주요 기능

- **인증**: OAuth 접근토큰 발급/캐싱/자동 갱신, 주문용 hashkey 생성
- **시세 조회**: 현재가, 일/분봉 OHLCV 조회 (국내주식)
- **주문 실행**: 시장가/지정가 매수·매도, 정정·취소
- **전략**: 단기/장기 이동평균 교차(골든크로스/데드크로스) 전략
- **리스크 관리**: 손절(stop-loss)·익절(take-profit), 종목당 최대 투자 비중 제한
- **백테스트**: 과거 OHLCV 데이터로 전략 성능(수익률, MDD, 승률) 검증
- **알림**: 텔레그램으로 매매 체결/에러 알림 (선택)
- **모의/실전 전환**: `.env` 설정 한 줄로 전환

## 폴더 구조

```
kis-auto-trader/
├── kis_trading/
│   ├── config.py          # 환경설정 로드 (.env)
│   ├── auth.py            # OAuth 토큰 발급/갱신, hashkey
│   ├── api_client.py      # 시세조회/주문 REST API 래퍼
│   ├── strategy.py        # 이동평균 교차 전략
│   ├── risk_manager.py    # 손절/익절, 포지션 사이징
│   ├── backtest.py        # 백테스트 엔진
│   ├── notifier.py        # 텔레그램 알림
│   └── trader.py          # 메인 자동매매 루프
├── scripts/
│   ├── run_trader.py      # 실시간 자동매매 실행
│   └── run_backtest.py    # 백테스트 실행
├── tests/
│   └── test_strategy.py   # 전략 단위 테스트
├── .env.example
├── requirements.txt
└── README.md
```

## 설치

```bash
git clone <this-repo-url>
cd kis-auto-trader
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env         # 본인 API 키/계좌정보 입력
```

## KIS Open API 키 발급

1. [KIS Developers](https://apiportal.koreainvestment.com) 가입 후 앱 등록 → `App Key`, `App Secret` 발급
2. 모의투자를 사용하려면 한국투자증권 HTS/MTS에서 모의투자 계좌 별도 신청
3. 발급받은 정보를 `.env`에 입력

```env
KIS_APP_KEY=발급받은_app_key
KIS_APP_SECRET=발급받은_app_secret
KIS_ACCOUNT_NO=계좌번호_앞8자리
KIS_ACCOUNT_PRODUCT_CD=01
KIS_ENV=virtual        # virtual(모의투자) | real(실전투자)
TELEGRAM_BOT_TOKEN=    # 선택
TELEGRAM_CHAT_ID=      # 선택
```

## 사용법

### 1. 백테스트로 전략 먼저 검증

```bash
python scripts/run_backtest.py --code 005930 --short 5 --long 20 --start 20240101 --end 20241231
```

### 2. 모의투자로 자동매매 실행

```bash
python scripts/run_trader.py --code 005930 --short 5 --long 20 --interval 60
```

### 3. 충분히 검증 후 실전 전환

`.env`의 `KIS_ENV=real`로 변경 후 동일하게 실행합니다.

## 전략 설명: 이동평균 교차(Moving Average Crossover)

- 단기 이동평균선이 장기 이동평균선을 **상향 돌파**하면 매수 신호(골든크로스)
- 단기 이동평균선이 장기 이동평균선을 **하향 돌파**하면 매도 신호(데드크로스)
- `strategy.py`에서 기간(window)을 자유롭게 조정할 수 있으며, RSI·볼린저밴드 등 다른 지표로 쉽게 확장 가능한 구조로 설계되어 있습니다.

## 리스크 관리

- 종목당 투자 비중 상한 (`MAX_POSITION_RATIO`)
- 손절 비율 (`STOP_LOSS_PCT`) / 익절 비율 (`TAKE_PROFIT_PCT`)
- 1회 주문당 최대 수량 제한

## 면책 조항

본 코드는 KIS Open API의 공개 문서를 참고하여 작성되었습니다. API 스펙(엔드포인트, `tr_id` 등)은 한국투자증권 정책에 따라 변경될 수 있으므로, 실행 전 [KIS Developers 공식 문서](https://apiportal.koreainvestment.com)에서 최신 스펙을 반드시 확인하시기 바랍니다.

## License

MIT
