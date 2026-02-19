"""
Crypto price feeds from multiple sources
Fetches prices from Binance, Coinbase, and CoinGecko
"""
import ccxt
from pycoingecko import CoinGeckoAPI
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Tuple
from ..config import BINANCE_API_KEY, CACHE_TTL

# Price cache to avoid rate limits
_price_cache = {}
_cache_timestamps = {}

class CryptoPriceClient:
    """Client for fetching crypto prices from Coinbase and CoinGecko"""

    def __init__(self):
        # Binance disabled - often geo-blocked
        self.binance = None

        try:
            self.coinbase = ccxt.coinbase({
                'enableRateLimit': True
            })
        except:
            self.coinbase = None

        try:
            self.coingecko = CoinGeckoAPI()
        except:
            self.coingecko = None

    def get_btc_price(self) -> Optional[float]:
        """Get current BTC/USD price"""
        return self.get_price('BTC')

    def get_eth_price(self) -> Optional[float]:
        """Get current ETH/USD price"""
        return self.get_price('ETH')

    def get_price(self, symbol: str) -> Optional[float]:
        """
        Get current price for a cryptocurrency

        Args:
            symbol: Cryptocurrency symbol (BTC, ETH, etc.)

        Returns:
            Price in USD or None
        """
        # Check cache first
        if symbol in _price_cache:
            cache_time = _cache_timestamps.get(symbol)
            if cache_time and datetime.now(timezone.utc) - cache_time < timedelta(seconds=CACHE_TTL['crypto_prices']):
                return _price_cache[symbol]

        # Fetch from multiple sources
        prices = []

        # Coinbase
        if self.coinbase:
            try:
                ticker = self.coinbase.fetch_ticker(f'{symbol}/USD')
                if ticker and 'last' in ticker:
                    prices.append(ticker['last'])
            except:
                pass  # Silent fail

        # CoinGecko
        if self.coingecko:
            try:
                coin_id = self._get_coingecko_id(symbol)
                data = self.coingecko.get_price(ids=coin_id, vs_currencies='usd')
                if data and coin_id in data and 'usd' in data[coin_id]:
                    prices.append(data[coin_id]['usd'])
            except:
                pass  # Silent fail

        # Calculate average
        if prices:
            avg_price = sum(prices) / len(prices)
            # Update cache
            _price_cache[symbol] = avg_price
            _cache_timestamps[symbol] = datetime.now(timezone.utc)
            return avg_price

        return None

    def get_average_price(self, symbol: str) -> Tuple[Optional[float], Dict[str, float]]:
        """
        Get average price across sources with breakdown

        Args:
            symbol: Cryptocurrency symbol

        Returns:
            Tuple of (average_price, prices_by_source)
        """
        prices_by_source = {}

        # Coinbase
        if self.coinbase:
            try:
                ticker = self.coinbase.fetch_ticker(f'{symbol}/USD')
                if ticker and 'last' in ticker:
                    prices_by_source['coinbase'] = ticker['last']
            except:
                pass

        # CoinGecko
        if self.coingecko:
            try:
                coin_id = self._get_coingecko_id(symbol)
                data = self.coingecko.get_price(ids=coin_id, vs_currencies='usd')
                if data and coin_id in data:
                    prices_by_source['coingecko'] = data[coin_id]['usd']
            except:
                pass

        if prices_by_source:
            avg_price = sum(prices_by_source.values()) / len(prices_by_source)
            return avg_price, prices_by_source

        return None, {}

    def check_daily_close_distance(self, symbol: str, strike_price: float) -> Optional[Dict]:
        """
        Calculate distance to strike price for daily close markets

        Args:
            symbol: Cryptocurrency symbol
            strike_price: Strike price from market

        Returns:
            Dict with current price, strike, distance %, time to close
        """
        current_price = self.get_price(symbol)

        # Validation (silent fail)
        if not current_price or current_price <= 0:
            return None

        if not strike_price or strike_price <= 0:
            return None

        # Calculate distance (now safe)
        distance = abs(current_price - strike_price)
        distance_pct = (distance / current_price) * 100

        # Determine direction
        direction = "above" if current_price > strike_price else "below"

        # Time to close (Binance/Coinbase close at UTC 00:00)
        now = datetime.now(timezone.utc)
        next_close = datetime(now.year, now.month, now.day, 0, 0, 0, tzinfo=timezone.utc)
        if now.hour > 0 or now.minute > 0:
            next_close += timedelta(days=1)
        time_to_close_hours = (next_close - now).total_seconds() / 3600

        return {
            'current_price': current_price,
            'strike_price': strike_price,
            'distance': distance,
            'distance_pct': distance_pct,
            'direction': direction,
            'time_to_close_hours': time_to_close_hours,
            'close_time_utc': next_close.isoformat()
        }

    def is_within_entry_window(self) -> bool:
        """
        Check if we're within the optimal entry window (60-30 minutes before close)

        Returns:
            True if within entry window
        """
        now = datetime.now(timezone.utc)
        minutes_until_close = (60 - now.hour) * 60 + (60 - now.minute)

        # Entry window: 60-30 minutes before UTC 00:00
        return 30 <= minutes_until_close <= 90

    @staticmethod
    def _get_coingecko_id(symbol: str) -> str:
        """Map symbol to CoinGecko ID"""
        mapping = {
            'BTC': 'bitcoin',
            'ETH': 'ethereum',
            'SOL': 'solana',
            'MATIC': 'matic-network',
            'BNB': 'binancecoin',
            'ADA': 'cardano',
            'DOT': 'polkadot',
            'AVAX': 'avalanche-2'
        }
        return mapping.get(symbol.upper(), symbol.lower())


# Convenience functions
_client = None

def get_client() -> CryptoPriceClient:
    """Get singleton crypto price client"""
    global _client
    if _client is None:
        _client = CryptoPriceClient()
    return _client

def get_btc_price() -> Optional[float]:
    """Get current BTC price"""
    return get_client().get_btc_price()

def get_eth_price() -> Optional[float]:
    """Get current ETH price"""
    return get_client().get_eth_price()

def get_price(symbol: str) -> Optional[float]:
    """Get price for any crypto"""
    return get_client().get_price(symbol)

def get_average_price(symbol: str) -> Tuple[Optional[float], Dict[str, float]]:
    """Get average price with breakdown"""
    return get_client().get_average_price(symbol)

def check_daily_close_distance(symbol: str, strike_price: float) -> Optional[Dict]:
    """Check distance to strike for daily close"""
    return get_client().check_daily_close_distance(symbol, strike_price)

def is_within_entry_window() -> bool:
    """Check if within optimal entry window"""
    return get_client().is_within_entry_window()
