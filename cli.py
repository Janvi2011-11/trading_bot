#!/usr/bin/env python3
"""
Simplified Trading Bot - CLI entry point.

Examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000

Credentials are read from environment variables (never hardcoded):
    BINANCE_API_KEY
    BINANCE_API_SECRET
"""

import argparse
import os
import sys

from bot.client import BinanceAPIError, BinanceFuturesClient
from bot.logging_config import setup_logging
from bot.orders import format_order_response, format_order_summary, place_order
from bot.validators import ValidationError, validate_order

# --- tiny ANSI helpers for a nicer CLI without adding a dependency ---
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"


def ok(msg: str) -> str:
    return f"{GREEN}{msg}{RESET}"


def err(msg: str) -> str:
    return f"{RED}{msg}{RESET}"


def warn(msg: str) -> str:
    return f"{YELLOW}{msg}{RESET}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET / LIMIT / STOP_MARKET orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"],
                         help="Order side")
    parser.add_argument("--type", required=True, dest="order_type",
                         choices=["MARKET", "LIMIT", "STOP_MARKET",
                                  "market", "limit", "stop_market"],
                         help="Order type")
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument("--price", type=float, default=None,
                         help="Required for LIMIT orders")
    parser.add_argument("--stop-price", type=float, default=None,
                         help="Required for STOP_MARKET orders (bonus order type)")
    parser.add_argument("--yes", "-y", action="store_true",
                         help="Skip the confirmation prompt before sending the order")
    return parser


def confirm(order: dict) -> bool:
    print(warn("\nYou are about to place a REAL order on Binance Futures TESTNET."))
    answer = input("Proceed? [y/N]: ").strip().lower()
    return answer in ("y", "yes")


def main():
    logger = setup_logging()
    parser = build_parser()
    args = parser.parse_args()

    try:
        order = validate_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as e:
        print(err(f"Input validation failed: {e}"))
        logger.warning("Validation failed: %s", e)
        sys.exit(1)

    print(f"\n{BOLD}{format_order_summary(order)}{RESET}")

    if not args.yes and not confirm(order):
        print(warn("Order cancelled by user."))
        sys.exit(0)

    api_key = os.environ.get("BINANCE_API_KEY")
    api_secret = os.environ.get("BINANCE_API_SECRET")

    try:
        client = BinanceFuturesClient(api_key, api_secret)
        response = place_order(client, order)
    except ValueError as e:
        # missing/invalid credentials
        print(err(f"Configuration error: {e}"))
        sys.exit(1)
    except BinanceAPIError as e:
        print(err(f"\nOrder FAILED: {e}"))
        logger.error("Order failed: %s", e)
        sys.exit(1)
    except Exception as e:  # last-resort safety net, always logged with traceback
        logger.exception("Unexpected error while placing order")
        print(err(f"\nUnexpected error: {e}"))
        sys.exit(1)

    print(f"\n{format_order_response(response)}")
    print(ok("\nSUCCESS: order submitted to Binance Futures Testnet.\n"))


if __name__ == "__main__":
    main()
