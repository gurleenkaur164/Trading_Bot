This is a simple Python-based CLI trading bot that interacts with the Binance Futures Testnet (USDT-M).
The goal of this project is to keep things clean, modular, and easy to extend while covering the core requirements like order placement, validation, and logging.

Setup
  1. Get Testnet API Credentials
     Go to https://testnet.binancefuture.com
     Log in or create an account
     Open the API Key section
     Generate a new key pair
     Copy your API Key and Secret Key

   2. Clone / Download the Project
      git clone https://github.com/YOUR_USERNAME/trading_bot.git
      cd trading_bot
   3. Install dependencies
      pip install -r requirements.txt
   4. Set environment variables

How to Run
   Run all commands from the root trading_bot/ directory.

Place a market order:
# BUY 0.001 BTC at market price
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.002 ETH at market price
python -m bot.cli --symbol ETHUSDT --side SELL --type MARKET --quantity 0.002



Place a LIMIT order:
# BUY 0.001 BTC with a limit price of $65,000
python -m bot.cli --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 65000

# SELL 0.001 BTC at $70,000
python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000 --tif GTC


Place a STOP_MARKET order (bonus)
# BUY 0.001 BTC when price hits $68,000
python -m bot.cli --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 68000



View account balances
python -m bot.cli --account


List open orders
# All open orders
python -m bot.cli --list-orders

# Open orders for BTCUSDT
python -m bot.cli --list-orders --symbol BTCUSDT


Cancel an order
python -m bot.cli --cancel 3276849388 --symbol BTCUSDT

Enable debug logging
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --debug

Logging
Logs are automatically written to logs/trading_bot.log
Log rotation is enabled (5 MB per file, last 3 files retained)
Console shows only important logs (INFO level and above)
File logs include detailed DEBUG-level information (API requests/responses).

Assumptions
This bot is designed specifically for the Binance USDT-M Futures Testnet (https://testnet.binancefuture.com)
API keys are passed via environment variables
Binance enforces precision rules (LOT_SIZE, PRICE_FILTER), so invalid values will result in API errors
A third order type (STOP_MARKET) is included as a bonus
Python 3.10+ is recommended

Dependencies
requests is used for making API calls

No external Binance SDK is used — all requests are handled directly using REST APIs with HMAC-SHA256 signing


Small Note:
This project focuses more on clean structure and reliability rather than adding too many features.
It’s designed so new functionality (like more order types or strategies) can be added easily later.



