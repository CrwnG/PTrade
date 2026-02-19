"""
Configuration module for Polymarket Trading Tool
Loads environment variables and provides constants
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# Load .env file
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Polymarket Configuration
POLYMARKET_API_KEY = os.getenv('POLYMARKET_API_KEY', '')
POLYMARKET_PRIVATE_KEY = os.getenv('POLYMARKET_PRIVATE_KEY', '')
POLYMARKET_CHAIN_ID = int(os.getenv('POLYMARKET_CHAIN_ID', '137'))

# Crypto Exchanges
BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '')
COINBASE_API_KEY = os.getenv('COINBASE_API_KEY', '')

# Whale Tracking
ARKHAM_API_KEY = os.getenv('ARKHAM_API_KEY', '')
DUNE_API_KEY = os.getenv('DUNE_API_KEY', '')

# News APIs
NEWS_API_KEY = os.getenv('NEWS_API_KEY', '')

# Trading Parameters
BANKROLL = float(os.getenv('BANKROLL', '800'))
RISK_LEVEL = os.getenv('RISK_LEVEL', 'medium')

# Position Sizing Rules
POSITION_SIZING = {
    'base_min': 0.05,        # 5% minimum
    'base_max': 0.10,        # 10% maximum for base position
    'high_conviction': 0.15,  # 15% for high conviction trades
    'max_single': 0.15,      # Never exceed 15% on single position
    'max_concurrent': 4,     # Maximum 3-4 concurrent positions
    'max_deployed': 0.50     # Maximum 50% of bankroll deployed at once
}

# EV Thresholds by Category
EV_THRESHOLDS = {
    'crypto': 0.02,          # 2-3% minimum edge (tight, technical)
    'sports': 0.03,          # 3-5% minimum edge (compare Vegas odds)
    'politics': 0.04,        # 4-6% minimum edge (higher uncertainty)
    'entertainment': 0.05    # 5%+ minimum edge (case-by-case, lower liquidity)
}

# Liquidity Filters
MIN_MARKET_VOLUME = 50000  # Minimum $50K volume to trade

# Cache TTLs (seconds)
CACHE_TTL = {
    'crypto_prices': 30,     # 30 seconds for crypto prices
    'market_prices': 60,     # 1 minute for market prices
    'news': 300,             # 5 minutes for news
    'whale_data': 600        # 10 minutes for whale data
}

# API Rate Limits (requests per minute)
RATE_LIMITS = {
    'binance': 1200,
    'coingecko': 50,
    'newsapi': 100,  # per day on free tier
}

def validate_config():
    """Validate that required configuration is present"""
    warnings = []

    if not POLYMARKET_API_KEY:
        warnings.append("POLYMARKET_API_KEY not set - some features may not work")

    if not BINANCE_API_KEY and not COINBASE_API_KEY:
        warnings.append("No crypto exchange API keys set - using public endpoints")

    if not ARKHAM_API_KEY:
        warnings.append("ARKHAM_API_KEY not set - whale tracking disabled")

    if not DUNE_API_KEY:
        warnings.append("DUNE_API_KEY not set - on-chain analytics disabled")

    return warnings

if __name__ == '__main__':
    # Test configuration
    print("Configuration loaded:")
    print(f"Bankroll: ${BANKROLL}")
    print(f"Risk Level: {RISK_LEVEL}")
    print(f"Min Market Volume: ${MIN_MARKET_VOLUME:,}")

    warnings = validate_config()
    if warnings:
        print("\nWarnings:")
        for w in warnings:
            print(f"  - {w}")
