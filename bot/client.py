"""
Low-level Binance Futures (USDT-M) Testnet REST client.

This module knows nothing about CLI arguments or business rules -
its only job is: take a dict of params, sign it correctly, send it,
log the request/response, and turn HTTP/network failures into a
single clear exception type (BinanceAPIError) that the rest of the
app can catch.

Implemented with plain `requests` + HMAC-SHA256 signing (rather than
python-binance) so every step of the auth flow is visible and
auditable - useful both for learning and for the interviewer to review.
"""

import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot")


class BinanceAPIError(Exception):
    """Raised for any failure talking to Binance: network issues, timeouts,
    or an error response from the API itself (bad symbol, insufficient
    balance, bad signature, etc.)."""


class BinanceFuturesClient:
    """
    Minimal signed REST client for Binance Futures Testnet (USDT-M).

    Usage:
        client = BinanceFuturesClient(api_key, api_secret)
        response = client.new_order(symbol="BTCUSDT", side="BUY",
                                     type="MARKET", quantity=0.01)
    """

    BASE_URL = "https://testnet.binancefuture.com"
    RECV_WINDOW = 5000
    TIMEOUT_SECONDS = 10

    def __init__(self, api_key: str, api_secret: str, base_url: str = None):
        if not api_key or not api_secret:
            raise ValueError(
                "API key/secret missing. Set BINANCE_API_KEY and BINANCE_API_SECRET "
                "environment variables (see README.md)."
            )
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url or self.BASE_URL
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ---------- internal helpers ----------

    def _sign(self, params: dict) -> str:
        query_string = urlencode(params)
        return hmac.new(
            self.api_secret.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256
        ).hexdigest()

    def _signed_request(self, method: str, path: str, params: dict = None) -> dict:
        params = dict(params or {})
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = self.RECV_WINDOW
        params["signature"] = self._sign(params)

        url = f"{self.base_url}{path}"
        logger.debug("REQUEST %s %s | params=%s", method, url, {**params, "signature": "***"})

        try:
            response = self.session.request(
                method, url, params=params, timeout=self.TIMEOUT_SECONDS
            )
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s %s", method, url)
            raise BinanceAPIError(f"Request to Binance timed out: {exc}") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network/connection error: %s", exc)
            raise BinanceAPIError(
                f"Could not reach Binance Testnet (network error): {exc}"
            ) from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected request failure: %s", exc)
            raise BinanceAPIError(f"Request to Binance failed: {exc}") from exc

        logger.debug("RESPONSE status=%s body=%s", response.status_code, response.text)

        try:
            data = response.json()
        except ValueError as exc:
            logger.error("Non-JSON response from Binance: %s", response.text)
            raise BinanceAPIError("Binance returned an unreadable (non-JSON) response.") from exc

        if response.status_code != 200:
            code = data.get("code")
            msg = data.get("msg", "Unknown error")
            logger.error("Binance API error %s (HTTP %s): %s", code, response.status_code, msg)
            raise BinanceAPIError(f"Binance API error {code}: {msg}")

        return data

    # ---------- public endpoints used by this bot ----------

    def new_order(self, **params) -> dict:
        """
        POST /fapi/v1/order
        params typically: symbol, side, type, quantity, price (LIMIT),
        timeInForce (LIMIT), stopPrice (STOP_MARKET), etc.
        """
        logger.info("Placing order: %s", params)
        result = self._signed_request("POST", "/fapi/v1/order", params)
        logger.info("Order placed successfully: orderId=%s status=%s",
                     result.get("orderId"), result.get("status"))
        return result

    def get_order(self, symbol: str, order_id: int) -> dict:
        """GET /fapi/v1/order - useful for checking fill status after placing an order."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._signed_request("GET", "/fapi/v1/order", params)

    def account_balance(self) -> dict:
        """GET /fapi/v2/balance - handy sanity check that keys/permissions work."""
        return self._signed_request("GET", "/fapi/v2/balance", {})
