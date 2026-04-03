"""
Order placement logic.
Acts as the business layer between the CLI and the Binance client.
"""

import logging
from decimal import Decimal
from typing import Optional, Dict, Any

from bot.client import BinanceClient, BinanceClientError

logger = logging.getLogger(__name__)


def _format_decimal(value: Decimal) -> str:
    """Strip trailing zeros for API submission (Binance rejects '0.010000')."""
    return format(value.normalize(), "f")


def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
) -> Dict[str, Any]:
    """
    Place a MARKET order on Binance Futures Testnet.

    Args:
        client:   Authenticated BinanceClient.
        symbol:   Trading pair, e.g. 'BTCUSDT'.
        side:     'BUY' or 'SELL'.
        quantity: Order size.

    Returns:
        Raw API response dict.
    """
    logger.info("[ORDER] MARKET %s %s qty=%s", side, symbol, quantity)
    return client.place_order(
        symbol=symbol,
        side=side,
        type="MARKET",
        quantity=_format_decimal(quantity),
    )


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """
    Place a LIMIT order on Binance Futures Testnet.

    Args:
        client:        Authenticated BinanceClient.
        symbol:        Trading pair, e.g. 'BTCUSDT'.
        side:          'BUY' or 'SELL'.
        quantity:      Order size.
        price:         Limit price.
        time_in_force: Default GTC (Good Till Cancelled).

    Returns:
        Raw API response dict.
    """
    logger.info("[ORDER] LIMIT %s %s qty=%s price=%s tif=%s",
                side, symbol, quantity, price, time_in_force)
    return client.place_order(
        symbol=symbol,
        side=side,
        type="LIMIT",
        quantity=_format_decimal(quantity),
        price=_format_decimal(price),
        timeInForce=time_in_force,
    )


def place_stop_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    stop_price: Decimal,
) -> Dict[str, Any]:
    """
    Place a STOP_MARKET order (bonus order type).

    Args:
        client:     Authenticated BinanceClient.
        symbol:     Trading pair, e.g. 'BTCUSDT'.
        side:       'BUY' or 'SELL'.
        quantity:   Order size.
        stop_price: Price that triggers the market order.

    Returns:
        Raw API response dict.
    """
    logger.info("[ORDER] STOP_MARKET %s %s qty=%s stopPrice=%s",
                side, symbol, quantity, stop_price)
    return client.place_order(
        symbol=symbol,
        side=side,
        type="STOP_MARKET",
        quantity=_format_decimal(quantity),
        stopPrice=_format_decimal(stop_price),
    )


def print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
) -> None:
    """Print a human-readable summary of the order being submitted."""
    print("\n" + "=" * 50)
    print("  ORDER REQUEST SUMMARY")
    print("=" * 50)
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price is not None:
        print(f"  Price      : {price}")
    if stop_price is not None:
        print(f"  Stop Price : {stop_price}")
    print("=" * 50 + "\n")


def print_order_response(response: Dict[str, Any]) -> None:
    """Print key fields from the Binance order response."""
    print("\n" + "=" * 50)
    print("  ORDER RESPONSE")
    print("=" * 50)
    fields = [
        ("orderId",     "Order ID"),
        ("symbol",      "Symbol"),
        ("side",        "Side"),
        ("type",        "Type"),
        ("status",      "Status"),
        ("origQty",     "Orig Qty"),
        ("executedQty", "Executed Qty"),
        ("avgPrice",    "Avg Price"),
        ("price",       "Price"),
        ("updateTime",  "Update Time"),
    ]
    for key, label in fields:
        value = response.get(key)
        if value not in (None, "", "0", "0.00000000"):
            print(f"  {label:<14}: {value}")
    print("=" * 50)

    status = response.get("status", "")
    if status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        print(f"\n   Order placed successfully! Status: {status}\n")
    else:
        print(f"\n     Unexpected status: {status}\n")
