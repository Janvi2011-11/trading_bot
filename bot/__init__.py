"""
Simplified Trading Bot for Binance Futures Testnet.

Package layout:
    client.py         -> low-level signed REST client (talks to Binance)
    orders.py          -> order-building / business logic layer
    validators.py       -> CLI input validation
    logging_config.py   -> centralized logging setup
"""

__version__ = "1.0.0"
