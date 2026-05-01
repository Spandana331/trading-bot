# Binance Futures Testnet — Trading Bot

A clean, production-style Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Features

| Feature | Detail |
|---|---|
| Order types | MARKET, LIMIT, STOP_MARKET (bonus) |
| Sides | BUY and SELL |
| CLI | `argparse` with full validation and helpful error messages |
| Logging | Rotating file handler (`logs/trading_bot.log`) + console output |
| Error handling | API errors, network failures, and invalid input all caught cleanly |
| Structure | Separate `client`, `orders`, `validators`, and `logging_config` layers |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (signing, requests)
│   ├── orders.py          # Order placement logic + OrderResult model
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Rotating file + console logging setup
├── logs/
│   ├── market_order.log   # Sample log — MARKET order
│   ├── limit_order.log    # Sample log — LIMIT order
│   └── trading_bot.log    # Generated at runtime
├── cli.py                 # CLI entry point
├── requirements.txt
└── README.md
```

---

## Setup

### 1 — Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Click **Log In** → authenticate with your GitHub account
3. Under **API Keys**, generate a new key pair
4. Copy the **API Key** and **Secret Key**

### 2 — Clone / Download the Project

```bash
git clone https://github.com/your-username/trading_bot.git
cd trading_bot
```

### 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

> Python 3.10+ recommended. No third-party Binance SDK is used — only `requests`.

### 4 — Set Credentials

**Option A — `.env` file (recommended)**

Create `.env` in the project root:

```
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

**Option B — Environment variables**

```bash
export BINANCE_API_KEY=your_api_key_here
export BINANCE_API_SECRET=your_api_secret_here
```

**Option C — CLI flags**

Pass `--api-key` and `--api-secret` directly (see examples below).

---

## How to Run

### General syntax

```bash
python cli.py --symbol SYMBOL --side BUY|SELL --type ORDER_TYPE --quantity QTY [--price PRICE]
```

### Place a MARKET order

```bash
# BUY 0.001 BTC at market price
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.01 ETH at market price
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

Expected output:

```
============================================================
  Binance Futures Testnet  –  Trading Bot
============================================================

── Order Request ──────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
───────────────────────────────────────────────────────────

── Order Response ─────────────────────────────────────────
  Order ID       : 4751293847
  Symbol         : BTCUSDT
  Side           : BUY
  Type           : MARKET
  Status         : FILLED
  Orig Qty       : 0.001
  Executed Qty   : 0.001
  Avg Price      : 96482.50000
───────────────────────────────────────────────────────────

[SUCCESS] Order 4751293847 placed — status: FILLED
```

### Place a LIMIT order

```bash
# SELL 0.001 BTC at $100,000 (resting limit)
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

# BUY 0.001 BTC at $90,000
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 90000
```

### Place a STOP_MARKET order (bonus)

```bash
# Protective stop: SELL 0.001 BTC if price drops to $85,000
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 85000
```

### Increase log verbosity

```bash
python cli.py --log-level DEBUG --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Pass credentials inline

```bash
python cli.py \
  --api-key  YOUR_KEY \
  --api-secret YOUR_SECRET \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

---

## Logging

All activity is written to `logs/trading_bot.log` (rotates at 5 MB, keeps 3 backups).

| Log level | Where it appears |
|---|---|
| DEBUG | File only (raw API request / response bodies) |
| INFO | File + console (order lifecycle, success/failure) |
| WARNING+ | File + console |

Sample log entries from `logs/market_order.log` and `logs/limit_order.log` are included in the repository.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing credentials | Clear error printed; exits with code 1 |
| Invalid symbol / side / type | Validation error printed before any API call |
| Negative or zero quantity | Validation error |
| Missing price for LIMIT order | Validation error |
| Binance API error (e.g. -2019) | `[FAILED] API error <code>: <message>` |
| Network timeout / connection refused | `[FAILED] Network error: …` |
| Non-JSON response | Caught and reported cleanly |

---

## Assumptions

- The bot targets **USDT-M Futures Testnet** exclusively (`https://testnet.binancefuture.com`).
- Quantity precision is left to the caller. If Binance rejects a quantity for exceeding the allowed step size, the error message from the API is surfaced as-is. You can adjust the quantity accordingly.
- `timeInForce` for LIMIT orders defaults to `GTC` (Good Till Cancelled), which is the most common setting.
- Testnet balances are virtual — no real money is used or at risk.
- Credentials are intentionally **not** committed. Always use a `.env` file or environment variables.

---

## Dependencies

```
requests>=2.31.0       # HTTP client
python-dotenv>=1.0.0   # Optional .env file support
```

No Binance SDK dependency — all API communication is via direct REST calls, making the code fully transparent and easy to audit.
