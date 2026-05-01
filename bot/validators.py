"""
Input validation for order parameters.
All validation errors raise ValueError with a descriptive message.
"""

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """Normalise and validate a trading symbol like 'BTCUSDT'."""
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValueError(f"Symbol '{symbol}' contains invalid characters. Example: BTCUSDT")
    if len(symbol) < 5 or len(symbol) > 12:
        raise ValueError(f"Symbol '{symbol}' has an unusual length. Check the symbol name.")
    return symbol


def validate_side(side: str) -> str:
    """Validate order side (BUY / SELL)."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type (MARKET / LIMIT / STOP_MARKET)."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity: str) -> Decimal:
    """Validate and parse a quantity string into a Decimal."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero, got {qty}.")
    return qty


def validate_price(price: Optional[str], order_type: str) -> Optional[Decimal]:
    """
    Validate price for LIMIT orders.

    - LIMIT:        price is required and must be > 0
    - MARKET:       price must be absent (ignored)
    - STOP_MARKET:  price treated as stop_price; required and > 0
    """
    if order_type == "MARKET":
        if price is not None:
            # Silently ignore price for MARKET orders (common user mistake)
            return None
        return None

    if order_type in {"LIMIT", "STOP_MARKET"}:
        if price is None:
            raise ValueError(f"--price is required for {order_type} orders.")
        try:
            p = Decimal(str(price))
        except InvalidOperation:
            raise ValueError(f"Price '{price}' is not a valid number.")
        if p <= 0:
            raise ValueError(f"Price must be greater than zero, got {p}.")
        return p

    return None


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
) -> dict:
    """
    Run all validations and return a dict of normalised, typed values.

    Returns
    -------
    {
        "symbol":     str,
        "side":       str,
        "order_type": str,
        "quantity":   Decimal,
        "price":      Decimal | None,
    }
    """
    result = {
        "symbol":     validate_symbol(symbol),
        "side":       validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity":   validate_quantity(quantity),
        "price":      validate_price(price, order_type.strip().upper()),
    }
    return result
