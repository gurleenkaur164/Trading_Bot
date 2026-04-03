"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage examples:
    # Market BUY
    python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit SELL
    python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

    # Stop-Market BUY (bonus order type)
    python -m bot.cli --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 60000

    # Show open orders
    python -m bot.cli --list-orders --symbol BTCUSDT

    # Show account balances
    python -m bot.cli --account
"""

import argparse
import logging
import os
import sys

from bot.logging_config import setup_logging
from bot.client import BinanceClient, BinanceClientError
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)
from bot.orders import (
    place_market_order,
    place_limit_order,
    place_stop_market_order,
    print_order_summary,
    print_order_response,
)

logger = logging.getLogger(__name__)




def _get_credentials() -> tuple[str, str]:
    """
    Load API key/secret from environment variables.
    Exits with an error message if they are not set.
    """
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not api_key or not api_secret:
        print(
            "\n Missing credentials.\n"
            "    Set environment variables before running:\n\n"
            "      export BINANCE_API_KEY='your_testnet_key'\n"
            "      export BINANCE_API_SECRET='your_testnet_secret'\n"
        )
        sys.exit(1)
    return api_key, api_secret


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Binance Futures Testnet CLI Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    
    order_group = parser.add_argument_group("Order options")
    order_group.add_argument(
        "--symbol", "-s",
        help="Trading pair symbol (e.g. BTCUSDT)",
    )
    order_group.add_argument(
        "--side",
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    order_group.add_argument(
        "--type", "-t",
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper,
        help="Order type",
    )
    order_group.add_argument(
        "--quantity", "-q",
        help="Order quantity (e.g. 0.001)",
    )
    order_group.add_argument(
        "--price", "-p",
        default=None,
        help="Limit price (required for LIMIT orders)",
    )
    order_group.add_argument(
        "--stop-price",
        dest="stop_price",
        default=None,
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    order_group.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)",
    )

    
    util_group = parser.add_argument_group("Utility commands")
    util_group.add_argument(
        "--account",
        action="store_true",
        help="Display account balance information and exit",
    )
    util_group.add_argument(
        "--list-orders",
        action="store_true",
        help="List open orders (optionally filter by --symbol)",
    )
    util_group.add_argument(
        "--cancel",
        metavar="ORDER_ID",
        type=int,
        help="Cancel an open order by its orderId (requires --symbol)",
    )

    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable verbose DEBUG logging to the console",
    )

    return parser




def cmd_account(client: BinanceClient) -> None:
    print("\n  Fetching account information…\n")
    data = client.get_account()
    assets = [a for a in data.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    if not assets:
        print("  No assets with a non-zero balance found.")
    else:
        print(f"  {'Asset':<10} {'Wallet Balance':<20} {'Unrealised PnL'}")
        print("  " + "-" * 50)
        for a in assets:
            print(f"  {a['asset']:<10} {a['walletBalance']:<20} {a.get('unrealizedProfit', '0')}")
    print()


def cmd_list_orders(client: BinanceClient, symbol: str | None) -> None:
    label = f"for {symbol}" if symbol else "(all symbols)"
    print(f"\n  Open orders {label}…\n")
    orders = client.get_open_orders(symbol=symbol)
    if not orders:
        print("  No open orders.\n")
        return
    for o in orders:
        print(f"  [{o['orderId']}] {o['symbol']}  {o['side']}  {o['type']}  "
              f"qty={o['origQty']}  price={o['price']}  status={o['status']}")
    print()


def cmd_cancel_order(client: BinanceClient, symbol: str, order_id: int) -> None:
    print(f"\n  Cancelling order {order_id} on {symbol}…\n")
    result = client.cancel_order(symbol=symbol, order_id=order_id)
    print(f"  Status: {result.get('status')}")
    print(f"  Message: Order {order_id} cancelled successfully.\n")




def main() -> None:
    setup_logging()

    parser = _build_parser()
    args = parser.parse_args()

    if args.debug:
        logging.getLogger().handlers[1].setLevel(logging.DEBUG)  

    api_key, api_secret = _get_credentials()
    client = BinanceClient(api_key=api_key, api_secret=api_secret)

    
    try:
        if args.account:
            cmd_account(client)
            sys.exit(0)

        if args.list_orders:
            cmd_list_orders(client, symbol=args.symbol)
            sys.exit(0)

        if args.cancel:
            if not args.symbol:
                parser.error("--cancel requires --symbol")
            try:
                sym = validate_symbol(args.symbol)
            except ValueError as exc:
                parser.error(str(exc))
            cmd_cancel_order(client, symbol=sym, order_id=args.cancel)
            sys.exit(0)

        
        required = ["symbol", "side", "order_type", "quantity"]
        missing = [f"--{f.replace('_', '-')}" for f in required if not getattr(args, f)]
        if missing:
            parser.error(f"The following arguments are required: {', '.join(missing)}")

        try:
            symbol     = validate_symbol(args.symbol)
            side       = validate_side(args.side)
            order_type = validate_order_type(args.order_type)
            quantity   = validate_quantity(args.quantity)
            price      = validate_price(args.price, order_type)
            stop_price = validate_stop_price(args.stop_price, order_type)
        except ValueError as exc:
            print(f"\n  Validation error: {exc}\n")
            logger.error("Validation error: %s", exc)
            sys.exit(1)

        
        print_order_summary(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )

        
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            response = place_limit_order(client, symbol, side, quantity, price, args.tif)
        elif order_type == "STOP_MARKET":
            response = place_stop_market_order(client, symbol, side, quantity, stop_price)
        else:
            print(f"  Unsupported order type: {order_type}")
            sys.exit(1)

        print_order_response(response)

    except BinanceClientError as exc:
        print(f"\n  Binance API error [{exc.code}]: {exc.message}\n")
        logger.error("BinanceClientError code=%s msg=%s", exc.code, exc.message)
        sys.exit(1)

    except requests.exceptions.ConnectionError:
        print("\n  Network error: could not connect to Binance Testnet.\n"
              "    Check your internet connection and try again.\n")
        logger.exception("Network connection error")
        sys.exit(1)

    except requests.exceptions.Timeout:
        print("\n  Request timed out. Binance Testnet may be slow — try again.\n")
        logger.exception("Request timeout")
        sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n   Interrupted by user.\n")
        sys.exit(0)

    except Exception as exc:  
        print(f"\n  Unexpected error: {exc}\n")
        logger.exception("Unexpected error")
        sys.exit(1)



try:
    import requests  
except ImportError:
    print(" 'requests' is not installed. Run:  pip install requests")
    sys.exit(1)

if __name__ == "__main__":
    main()
