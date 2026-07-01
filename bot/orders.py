"""
Order logic layer: translates a validated, normalized order dict
(from validators.py) into the exact params Binance expects, calls
the client, and formats the response for display.

This is the layer that would grow if you added OCO/TWAP/Grid later -
client.py and cli.py wouldn't need to change.
"""

import logging

from .client import BinanceAPIError, BinanceFuturesClient

logger = logging.getLogger("trading_bot")


def build_binance_params(order: dict) -> dict:
    """Map our internal normalized order dict -> Binance API param names."""
    params = {
        "symbol": order["symbol"],
        "side": order["side"],
        "type": order["order_type"],
        "quantity": order["quantity"],
    }

    if order["order_type"] == "LIMIT":
        params["price"] = order["price"]
        # GTC = Good-Til-Canceled, the standard choice for a simple limit order
        params["timeInForce"] = "GTC"

    if order["order_type"] == "STOP_MARKET":
        params["stopPrice"] = order["stop_price"]

    return params


def place_order(client: BinanceFuturesClient, order: dict) -> dict:
    """
    order: normalized dict from validators.validate_order()
    Returns Binance's raw order response dict, or raises BinanceAPIError.
    """
    params = build_binance_params(order)
    logger.info(
        "Submitting %s %s order | symbol=%s qty=%s price=%s stopPrice=%s",
        order["side"], order["order_type"], order["symbol"],
        order["quantity"], order.get("price"), order.get("stop_price"),
    )
    try:
        response = client.new_order(**params)
    except BinanceAPIError:
        logger.exception("Order placement failed")
        raise
    return response


def format_order_summary(order: dict) -> str:
    """Human-readable 'what we're about to send' block, printed before the API call."""
    lines = [
        "Order Request Summary",
        "----------------------",
        f"Symbol      : {order['symbol']}",
        f"Side        : {order['side']}",
        f"Type        : {order['order_type']}",
        f"Quantity    : {order['quantity']}",
    ]
    if order.get("price") is not None:
        lines.append(f"Price       : {order['price']}")
    if order.get("stop_price") is not None:
        lines.append(f"Stop Price  : {order['stop_price']}")
    return "\n".join(lines)


def format_order_response(response: dict) -> str:
    """Human-readable 'what Binance actually did' block, printed after the API call."""
    lines = [
        "Order Response",
        "----------------------",
        f"Order ID     : {response.get('orderId')}",
        f"Status       : {response.get('status')}",
        f"Executed Qty : {response.get('executedQty')}",
    ]
    avg_price = response.get("avgPrice")
    if avg_price is not None:
        lines.append(f"Avg Price    : {avg_price}")
    return "\n".join(lines)
