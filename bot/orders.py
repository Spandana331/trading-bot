"""
Order placement logic.
Translates validated parameters into Binance API calls and formats results.
"""

import logging
from decimal import Decimal
from typing import Optional

from bot.client import BinanceFuturesClient, BinanceClientError, BinanceNetworkError

logger = logging.getLogger(__name__)


class OrderResult:
    """Structured representation of a placed order response."""

    def __init__(self, raw: dict):
        self.raw = raw
        self.order_id: int = raw.get("orderId", 0)
        self.symbol: str = raw.get("symbol", "")
        self.side: str = raw.get("side", "")
        self.order_type: str = raw.get("type", "")
        self.status: str = raw.get("status", "")
        self.orig_qty: str = raw.get("origQty", "0")
        self.executed_qty: str = raw.get("executedQty", "0")
        self.avg_price: str = raw.get("avgPrice", "0")
        self.price: str = raw.get("price", "0")
        self.stop_price: str = raw.get("stopPrice", "0")
        self.time_in_force: str = raw.get("timeInForce", "")
        self.client_order_id: str = raw.get("clientOrderId", "")

    def summary_lines(self) -> list[str]:
        """Return human-readable summary lines for CLI output."""
        lines = [
            f"  Order ID       : {self.order_id}",
            f"  Symbol         : {self.symbol}",
            f"  Side           : {self.side}",
            f"  Type           : {self.order_type}",
            f"  Status         : {self.status}",
            f"  Orig Qty       : {self.orig_qty}",
            f"  Executed Qty   : {self.executed_qty}",
            f"  Avg Price      : {self.avg_price}",
        ]
        if self.order_type == "LIMIT":
            lines.append(f"  Limit Price    : {self.price}")
            lines.append(f"  Time In Force  : {self.time_in_force}")
        if self.order_type == "STOP_MARKET":
            lines.append(f"  Stop Price     : {self.stop_price}")
        return lines


class OrderManager:
    """High-level order placement API built on top of BinanceFuturesClient."""

    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _place(self, params: dict) -> OrderResult:
        """Call the client and wrap the result in an OrderResult."""
        logger.info("Placing order with params: %s", params)
        try:
            raw = self.client.place_order(**params)
        except BinanceClientError as exc:
            logger.error("API rejected order: %s", exc)
            raise
        except BinanceNetworkError as exc:
            logger.error("Network error during order placement: %s", exc)
            raise
        result = OrderResult(raw)
        logger.info(
            "Order placed successfully — orderId=%s  status=%s  executedQty=%s  avgPrice=%s",
            result.order_id,
            result.status,
            result.executed_qty,
            result.avg_price,
        )
        return result

    # ------------------------------------------------------------------
    # Public order methods
    # ------------------------------------------------------------------

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
    ) -> OrderResult:
        """Place a MARKET order."""
        params = {
            "symbol":   symbol,
            "side":     side,
            "type":     "MARKET",
            "quantity": str(quantity),
        }
        return self._place(params)

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
        time_in_force: str = "GTC",
    ) -> OrderResult:
        """Place a LIMIT order with GTC (Good Till Cancelled) by default."""
        params = {
            "symbol":      symbol,
            "side":        side,
            "type":        "LIMIT",
            "quantity":    str(quantity),
            "price":       str(price),
            "timeInForce": time_in_force,
        }
        return self._place(params)

    def place_stop_market_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        stop_price: Decimal,
    ) -> OrderResult:
        """
        Bonus: Place a STOP_MARKET order.

        The order becomes a MARKET order when the mark price crosses stop_price.
        """
        params = {
            "symbol":    symbol,
            "side":      side,
            "type":      "STOP_MARKET",
            "quantity":  str(quantity),
            "stopPrice": str(stop_price),
        }
        return self._place(params)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
    ) -> OrderResult:
        """
        Unified entry point — dispatches to the correct order method
        based on *order_type*.
        """
        if order_type == "MARKET":
            return self.place_market_order(symbol, side, quantity)
        elif order_type == "LIMIT":
            if price is None:
                raise ValueError("Price is required for LIMIT orders.")
            return self.place_limit_order(symbol, side, quantity, price)
        elif order_type == "STOP_MARKET":
            if price is None:
                raise ValueError("Stop price (--price) is required for STOP_MARKET orders.")
            return self.place_stop_market_order(symbol, side, quantity, price)
        else:
            raise ValueError(f"Unsupported order type: {order_type}")
