# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, well-structured Python CLI application that places MARKET, LIMIT,
and STOP_MARKET orders on Binance Futures Testnet, with input validation,
structured logging, and clean error handling.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # signed REST client (HMAC-SHA256), talks to Binance
    orders.py          # builds Binance params, formats output
    validators.py      # CLI input validation
    logging_config.py  # shared logging setup (file + console)
  cli.py                # CLI entry point (argparse)
  logs/
    trading_bot.log     # created automatically on first run
  requirements.txt
  README.md
```

**Why this split?** `client.py` only knows how to talk to Binance (auth,
requests, error translation). `orders.py` only knows trading-bot business
rules (what params a LIMIT vs MARKET order needs). `validators.py` only
knows what "good input" looks like. `cli.py` just wires these together.
This means, for example, you could swap the CLI for a web API later
without touching `client.py` at all.

## 1. Setup Steps

### 1.1 Create a Binance Futures Testnet account
1. Go to **https://testnet.binancefuture.com**
2. Log in with a GitHub account (the testnet uses GitHub OAuth, not a
   regular Binance account).
3. Once logged in, you'll see a testnet USDT-M futures wallet pre-funded
   with test funds.

### 1.2 Generate API credentials
1. On the testnet site, find **API Key** (usually under the account/settings
   area of the testnet dashboard).
2. Generate a new API Key + Secret.
3. Copy both immediately — the secret is only shown once.

### 1.3 Install the project
```bash
cd trading_bot
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 1.4 Set your credentials as environment variables
Never hardcode API keys in source code. Export them in your shell:

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

(On Windows PowerShell: `$env:BINANCE_API_KEY="..."`)

## 2. How to Run

### Market order (BUY)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order (SELL)
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

### Bonus: Stop-Market order (third order type)
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000
```

Add `-y` / `--yes` to any command to skip the confirmation prompt (useful
for scripting/automation):
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 -y
```

### Sample output
```
Order Request Summary
----------------------
Symbol      : BTCUSDT
Side        : BUY
Type        : MARKET
Quantity    : 0.01

Order Response
----------------------
Order ID     : 123456789
Status       : FILLED
Executed Qty : 0.01
Avg Price    : 60123.40

SUCCESS: order submitted to Binance Futures Testnet.
```

## 3. Logging

Every request and response (and every error) is logged to
`logs/trading_bot.log`, including timestamps, in addition to a clean
summary printed to the console. The log file rotates automatically after
2MB (keeps the last 3 files) so it won't grow unbounded.

## 4. Error Handling Covered

- **Invalid CLI input** — bad symbol format, invalid side/type, non-numeric
  or non-positive quantity/price, missing price on a LIMIT order, missing
  stop-price on a STOP_MARKET order → caught in `validators.py`, clear
  message, exits before any network call is made.
- **Missing/invalid API credentials** — caught in `client.py`, clear
  message pointing back to the env var setup above.
- **Network failures** (timeout, DNS/connection errors) — caught and
  wrapped as `BinanceAPIError` with a readable message.
- **API-level errors** (bad symbol, insufficient testnet balance, bad
  signature, etc.) — Binance's `code`/`msg` are parsed out of the JSON
  error response and surfaced directly, plus logged with full detail.

## 5. Assumptions

- Only USDT-M perpetual futures pairs are supported (symbols ending in
  `USDT`), matching the assignment scope.
- LIMIT orders use `timeInForce=GTC` (Good-Til-Canceled) since the
  assignment didn't specify a time-in-force policy.
- STOP_MARKET was chosen as the bonus third order type since it's the
  most directly useful extension of the required MARKET/LIMIT flow (a
  stop-loss / breakout trigger), and reuses the same validation and
  client code paths.
- Credentials are read from environment variables rather than a config
  file or CLI flags, to avoid ever accidentally committing a secret.
- This is a testnet-only tool — `client.py` hardcodes the testnet base
  URL (`https://testnet.binancefuture.com`) rather than exposing a
  mainnet switch, to make it safe by default for an assignment context.

## 6. Notes on Design Choices

- Built with plain `requests` + manual HMAC-SHA256 signing instead of
  `python-binance`, so the full authentication flow is visible and
  auditable in `client.py` rather than hidden inside a third-party
  library.
- All order placement funnels through `orders.place_order()`, so adding
  another order type (OCO, TWAP, Grid) later only means adding a branch
  in `validators.py` and `orders.build_binance_params()` — `client.py`
  and `cli.py` don't need to change.
