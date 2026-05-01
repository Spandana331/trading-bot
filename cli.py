#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 90000

# Stop-Market SELL (bonus order type)
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 85000

# Override credentials inline (takes precedence over .env)
python cli.py --api-key KEY --api-secret SECRET --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01

# Increase console verbosity
python cli.py --log-level DEBUG --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
"""

import argparse
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Allow running the CLI from the project root without installing the package
# ---------------------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).parent))

from bot.client import BinanceFuturesClient, BinanceClientError, BinanceNetworkError
from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.validators import validate_all


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_env() -> tuple[str, str]:
    """
    Try to read API credentials from environment variables.
    Supports a simple .env file in the project root (no external library needed).
    """
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with env_path.open() as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    os.environ.setdefault(key.strip(), value.strip())

    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    return api_key, api_secret


def _print_banner() -> None:
    print()
    print("=" * 60)
    print("  Binance Futures Testnet  –  Trading Bot")
    print("=" * 60)


def _print_request_summary(symbol, side, order_type, quantity, price) -> None:
    print()
    print("── Order Request ──────────────────────────────────────────")
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price is not None:
        label = "Stop Price" if order_type == "STOP_MARKET" else "Limit Price"
        print(f"  {label:<11}: {price}")
    print("───────────────────────────────────────────────────────────")


def _print_order_result(result) -> None:
    print()
    print("── Order Response ─────────────────────────────────────────")
    for line in result.summary_lines():
        print(line)
    print("───────────────────────────────────────────────────────────")


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance USDT-M Futures Testnet.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # ── Credentials ──────────────────────────────────────────────────────
    creds = parser.add_argument_group("credentials (override .env / environment variables)")
    creds.add_argument(
        "--api-key",
        metavar="KEY",
        help="Binance Futures Testnet API key  (default: $BINANCE_API_KEY)",
    )
    creds.add_argument(
        "--api-secret",
        metavar="SECRET",
        help="Binance Futures Testnet API secret  (default: $BINANCE_API_SECRET)",
    )

    # ── Order parameters ─────────────────────────────────────────────────
    order = parser.add_argument_group("order parameters")
    order.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    order.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        metavar="SIDE",
        help="BUY or SELL",
    )
    order.add_argument(
        "--type", "-t",
        required=True,
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        metavar="TYPE",
        help="MARKET | LIMIT | STOP_MARKET",
    )
    order.add_argument(
        "--quantity", "-q",
        required=True,
        metavar="QTY",
        help="Order quantity (base asset)",
    )
    order.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT) or stop price (required for STOP_MARKET)",
    )

    # ── Misc ─────────────────────────────────────────────────────────────
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (default: INFO). File always logs DEBUG.",
    )
    parser.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        help="Override the Binance Futures base URL.",
    )

    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    """
    Entry point.  Returns an exit code (0 = success, 1 = failure).
    """
    parser = build_parser()
    args = parser.parse_args()

    # Set up logging before doing anything else
    setup_logging(args.log_level)

    import logging
    log = logging.getLogger("cli")

    _print_banner()

    # ── Resolve credentials ───────────────────────────────────────────────
    env_key, env_secret = _load_env()
    api_key    = args.api_key    or env_key
    api_secret = args.api_secret or env_secret

    if not api_key or not api_secret:
        print(
            "\n[ERROR] API credentials not found.\n"
            "  Set BINANCE_API_KEY and BINANCE_API_SECRET in your environment,\n"
            "  create a .env file in the project root, or pass --api-key / --api-secret.\n"
        )
        log.error("Missing API credentials — aborting.")
        return 1

    # ── Validate inputs ───────────────────────────────────────────────────
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValueError as exc:
        print(f"\n[ERROR] Validation failed: {exc}\n")
        log.error("Input validation failed: %s", exc)
        return 1

    symbol     = validated["symbol"]
    side       = validated["side"]
    order_type = validated["order_type"]
    quantity   = validated["quantity"]
    price      = validated["price"]

    _print_request_summary(symbol, side, order_type, quantity, price)

    # ── Place order ───────────────────────────────────────────────────────
    client  = BinanceFuturesClient(api_key, api_secret, base_url=args.base_url)
    manager = OrderManager(client)

    try:
        result = manager.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )
    except BinanceClientError as exc:
        print(f"\n[FAILED] API error {exc.code}: {exc.message}\n")
        log.error("Order placement failed — API error %s: %s", exc.code, exc.message)
        return 1
    except BinanceNetworkError as exc:
        print(f"\n[FAILED] Network error: {exc}\n")
        log.error("Order placement failed — network error: %s", exc)
        return 1
    except ValueError as exc:
        print(f"\n[FAILED] {exc}\n")
        log.error("Order placement failed — %s", exc)
        return 1

    _print_order_result(result)
    print(f"\n[SUCCESS] Order {result.order_id} placed — status: {result.status}\n")
    log.info("CLI completed successfully for order %s", result.order_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
