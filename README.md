# Trading Bot

Multi-market trading research bot for **crypto, forex and stocks**.

## Current stage
This first version is a read-only market scanner with technical-analysis signals and a paper-trading foundation. It does **not** place real orders or require exchange credentials.

## Markets
- Crypto: Binance public market data through CCXT (example: `BTC/USDT`)
- Forex: Yahoo Finance symbols (example: `EURUSD=X`)
- Stocks: Yahoo Finance symbols (example: `AAPL`)

## Run locally
1. Use Python 3.11 or 3.12.
2. Create a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` if you want to customize settings.
5. Start: `uvicorn app.main:app --reload`
6. Open `http://127.0.0.1:8000/docs`

## API
- `GET /health`
- `GET /markets`
- `GET /quote/{market}/{symbol}`
- `GET /signal/{market}/{symbol}`

Market values: `crypto`, `forex`, `stocks`.

## Safety
Signals are educational indicators, not guaranteed predictions or financial advice. Paper/demo mode only. Real-money execution is intentionally disabled until authentication, risk limits, testing, and explicit safeguards are implemented.
