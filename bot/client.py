"""
Binance Futures Testnet API client wrapper.
Handles authentication, request signing, and HTTP communication.
"""

import hashlib
import hmac
import time
import logging
from urllib.parse import urlencode
from typing import Any, Optional

import requests

logger = logging.getLogger(__name__)

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")


class BinanceNetworkError(Exception):
    """Raised when a network/connection issue occurs."""
    pass


class BinanceFuturesClient:
    """
    Lightweight wrapper around the Binance USDT-M Futures Testnet REST API.

    All requests that require authentication are automatically signed with
    HMAC-SHA256 using the provided secret key.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceFuturesClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """Add a timestamp and HMAC-SHA256 signature to *params* (in-place copy)."""
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request and return the parsed JSON response.

        Parameters
        ----------
        method:   HTTP verb ('GET', 'POST', 'DELETE')
        endpoint: API path, e.g. '/fapi/v1/order'
        params:   Query / body parameters
        signed:   Whether to add timestamp + signature
        """
        params = params or {}
        if signed:
            params = self._sign(params)

        url = self.base_url + endpoint
        logger.info("→ %s %s  params=%s", method, url, {k: v for k, v in params.items() if k != "signature"})

        try:
            if method == "GET":
                response = self.session.get(url, params=params, timeout=10)
            elif method == "POST":
                response = self.session.post(url, data=params, timeout=10)
            elif method == "DELETE":
                response = self.session.delete(url, params=params, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise BinanceNetworkError(f"Connection failed: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise BinanceNetworkError("Request timed out after 10 seconds.") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected request error: %s", exc)
            raise BinanceNetworkError(f"Request error: {exc}") from exc

        logger.info("← HTTP %s  body=%s", response.status_code, response.text[:500])

        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response: %s", response.text[:200])
            raise BinanceNetworkError(f"Server returned non-JSON response (HTTP {response.status_code})")

        # Binance error responses always contain a 'code' key with a negative value
        if isinstance(data, dict) and data.get("code", 0) < 0:
            raise BinanceClientError(data["code"], data.get("msg", "Unknown error"))

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_exchange_info(self, symbol: Optional[str] = None) -> dict:
        """Fetch exchange metadata (trading rules, step sizes, etc.)."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    def get_symbol_price(self, symbol: str) -> dict:
        """Get the latest mark price for a symbol."""
        return self._request("GET", "/fapi/v1/ticker/price", params={"symbol": symbol})

    def get_account_info(self) -> dict:
        """Fetch current account balances and positions."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **kwargs) -> dict:
        """
        POST /fapi/v1/order  –  place a new order.

        The caller is responsible for passing all required fields
        (symbol, side, type, quantity, …).  Extra keyword arguments
        are forwarded verbatim so that the orders layer can add
        type-specific parameters (price, stopPrice, timeInForce, …).
        """
        return self._request("POST", "/fapi/v1/order", params=kwargs, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query a single order by ID."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )
