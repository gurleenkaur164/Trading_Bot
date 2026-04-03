"""
Binance Futures Testnet client wrapper.
Handles authentication, request signing, and HTTP communication.
"""

import time
import hmac
import hashlib
import logging
import requests
from urllib.parse import urlencode
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")


class BinanceClient:
    """
    Lightweight Binance Futures Testnet REST client.
    Signs requests using HMAC-SHA256 and manages API key headers.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })
        logger.debug("BinanceClient initialised (base_url=%s)", self.base_url)

    

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append a HMAC-SHA256 signature to a parameter dict."""
        query = urlencode(params)
        signature = hmac.new(self.api_secret, query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = signature
        return params

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """Parse the JSON response and raise BinanceClientError on API errors."""
        logger.debug("HTTP %s %s → %d", response.request.method,
                     response.url, response.status_code)
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            raise

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            logger.error("API error: code=%s msg=%s", data.get("code"), data.get("msg"))
            raise BinanceClientError(data["code"], data.get("msg", "Unknown error"))

        return data

   

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch exchange info (useful for symbol validation)."""
        url = f"{self.base_url}/fapi/v1/exchangeInfo"
        logger.info("GET exchangeInfo")
        resp = self.session.get(url, timeout=10)
        return self._handle_response(resp)

    def get_ticker_price(self, symbol: str) -> Dict[str, Any]:
        """Get the latest price for a symbol."""
        url = f"{self.base_url}/fapi/v1/ticker/price"
        params = {"symbol": symbol.upper()}
        logger.info("GET ticker/price symbol=%s", symbol)
        resp = self.session.get(url, params=params, timeout=10)
        return self._handle_response(resp)

    

    def get_account(self) -> Dict[str, Any]:
        """Fetch account information."""
        url = f"{self.base_url}/fapi/v2/account"
        params = self._sign({"timestamp": self._timestamp()})
        logger.info("GET account")
        resp = self.session.get(url, params=params, timeout=10)
        return self._handle_response(resp)

    def place_order(self, **kwargs) -> Dict[str, Any]:
        """
        Place a futures order.

        Keyword args map directly to Binance API parameters, e.g.:
            symbol, side, type, quantity, price, timeInForce, stopPrice
        """
        url = f"{self.base_url}/fapi/v1/order"
        params = {**kwargs, "timestamp": self._timestamp()}
        params = self._sign(params)
        logger.info("POST order params=%s", {k: v for k, v in kwargs.items()
                                              if k != "signature"})
        resp = self.session.post(url, data=params, timeout=10)
        data = self._handle_response(resp)
        logger.info("Order response: orderId=%s status=%s",
                    data.get("orderId"), data.get("status"))
        return data

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order by orderId."""
        url = f"{self.base_url}/fapi/v1/order"
        params = self._sign({
            "symbol": symbol.upper(),
            "orderId": order_id,
            "timestamp": self._timestamp(),
        })
        logger.info("DELETE order orderId=%s symbol=%s", order_id, symbol)
        resp = self.session.delete(url, params=params, timeout=10)
        return self._handle_response(resp)

    def get_open_orders(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """List all open orders, optionally filtered by symbol."""
        url = f"{self.base_url}/fapi/v1/openOrders"
        params: Dict[str, Any] = {"timestamp": self._timestamp()}
        if symbol:
            params["symbol"] = symbol.upper()
        params = self._sign(params)
        logger.info("GET openOrders symbol=%s", symbol)
        resp = self.session.get(url, params=params, timeout=10)
        return self._handle_response(resp)
