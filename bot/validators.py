"""
Input validation layer.

Keeping validation separate from the CLI and the client means:
  - cli.py stays thin (just argument parsing + calling validate_order())
  - client.py never has to worry about garbage input reaching Binance
  - validation rules are unit-testable in isolation
"""

import re

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}
# Basic sanity pattern for a USDT-M perpetual symbol, e.g. BTCUSDT, ETHUSDT
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{2,15}USDT$")


class ValidationError(Exception):
    """Raised when CLI input fails validation. Caught in cli.py for a clean error message."""


def validate_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected a USDT-M pair like 'BTCUSDT' or 'ETHUSDT'."
        )
    return symbol


def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be one of {sorted(VALID_SIDES)}.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of {sorted(VALID_ORDER_TYPES)}."
        )
    return order_type


def validate_quantity(quantity: float) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError(f"Quantity must be greater than 0, got {quantity}.")
    return quantity


def validate_price(price, order_type: str, field_name: str = "price"):
    """
    price is required for LIMIT and STOP_MARKET orders, forbidden (ignored) for MARKET.
    STOP_MARKET also requires a stop_price, validated via the same function with a
    different field_name for a clearer error message.
    """
    if order_type in ("LIMIT", "STOP_MARKET"):
        if price is None:
            raise ValidationError(f"'{field_name}' is required for {order_type} orders.")
        try:
            price = float(price)
        except (TypeError, ValueError):
            raise ValidationError(f"'{field_name}' must be a number, got '{price}'.")
        if price <= 0:
            raise ValidationError(f"'{field_name}' must be greater than 0, got {price}.")
        return price
    return None


def validate_order(symbol, side, order_type, quantity, price=None, stop_price=None):
    """
    Runs all validations together and returns a clean, normalized dict.
    This is the single entry point cli.py should call.
    """
    order_type = validate_order_type(order_type)
    clean = {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": order_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, order_type, "price") if order_type == "LIMIT" else None,
        "stop_price": None,
    }
    if order_type == "STOP_MARKET":
        clean["stop_price"] = validate_price(stop_price, order_type, "stop_price")
    return clean
