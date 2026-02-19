"""
Polymarket API client
Fetches market data from Polymarket CLOB API
"""
import requests
from datetime import datetime
from typing import List, Optional
from ..models.market import Market
from ..config import MIN_MARKET_VOLUME

# Polymarket Gamma API (has current markets)
BASE_URL = "https://gamma-api.polymarket.com"

class PolymarketClient:
    """Client for interacting with Polymarket API"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Polymarket-Trader/1.0'
        })

    def get_markets(self, category: Optional[str] = None,
                    min_volume: float = MIN_MARKET_VOLUME,
                    days_ahead: int = 7) -> List[Market]:
        """
        Fetch active markets from Polymarket, sorted by soonest resolution

        Args:
            category: Filter by category (crypto, politics, sports, entertainment)
            min_volume: Minimum 24h volume threshold
            days_ahead: Only show markets resolving within this many days (default 30)

        Returns:
            List of Market objects sorted by end date (soonest first)
        """
        from datetime import timedelta

        try:
            # Fetch more markets to filter properly
            response = self.session.get(f"{BASE_URL}/markets?limit=500&active=true&closed=false")
            response.raise_for_status()
            market_list = response.json()

            if not market_list:
                print("No markets found")
                return []

            now = datetime.now()
            cutoff_date = now + timedelta(days=days_ahead)

            markets = []
            for market_data in market_list:
                try:
                    market = self._parse_market(market_data)

                    # Skip markets that have already passed their end date
                    if market.end_date < now:
                        continue

                    # Filter to markets resolving within days_ahead
                    if market.end_date > cutoff_date:
                        continue

                    # Apply category filter
                    if category and market.category.lower() != category.lower():
                        continue

                    markets.append(market)

                except Exception as e:
                    continue  # Silent skip bad markets

            # Sort by end date (soonest first)
            markets.sort(key=lambda m: m.end_date)

            print(f"Found {len(markets)} markets resolving within {days_ahead} days" + (f" in '{category}'" if category else ""))
            return markets

        except Exception as e:
            print(f"Error fetching markets: {e}")
            return []

    def get_market_by_id(self, market_id: str) -> Optional[Market]:
        """
        Fetch specific market by ID

        Args:
            market_id: Market ID or condition ID

        Returns:
            Market object or None
        """
        try:
            response = self.session.get(f"{BASE_URL}/markets/{market_id}")
            response.raise_for_status()
            data = response.json()
            return self._parse_market(data)
        except Exception as e:
            print(f"Error fetching market {market_id}: {e}")
            return None

    def get_market_from_url(self, url: str) -> Optional[Market]:
        """
        Extract market ID from Polymarket URL and fetch market data

        Args:
            url: Full Polymarket URL (e.g., https://polymarket.com/event/...)

        Returns:
            Market object or None
        """
        # Extract market ID from URL
        # Example: https://polymarket.com/event/will-bitcoin-close-above-95000
        # or https://polymarket.com/market/0x123...

        try:
            if '/event/' in url:
                # Extract slug from event URL
                slug = url.split('/event/')[-1].split('?')[0]
                # Search markets by slug/question
                markets = self.get_markets()
                for market in markets:
                    if slug.lower() in market.question.lower().replace(' ', '-'):
                        return market

            elif '/market/' in url:
                market_id = url.split('/market/')[-1].split('?')[0]
                return self.get_market_by_id(market_id)

        except Exception as e:
            print(f"Error parsing URL: {e}")

        return None

    def _parse_market(self, data: dict) -> Market:
        """
        Parse market data from API response

        Args:
            data: Raw market data from API

        Returns:
            Market object
        """
        question = data.get('question', 'Unknown')
        question_lower = question.lower()

        # Extract category from question text and tags
        tags = data.get('tags', [])
        # Ensure tags is always a list
        if isinstance(tags, str):
            tags = [tags]
        elif not isinstance(tags, list):
            tags = []
        category = 'other'

        # Check question text for keywords
        if any(word in question_lower for word in ['bitcoin', 'btc', 'ethereum', 'eth', 'crypto', 'solana', 'sol', 'close above', 'close below']):
            category = 'crypto'
        elif any(word in question_lower for word in ['election', 'president', 'senate', 'congress', 'trump', 'biden', 'politics']):
            category = 'politics'
        elif any(word in question_lower for word in ['nfl', 'nba', 'mlb', 'nhl', 'super bowl', 'playoffs', 'championship']):
            category = 'sports'
        elif any(word in question_lower for word in ['oscars', 'grammy', 'movie', 'film', 'album', 'box office']):
            category = 'entertainment'
        else:
            # Fall back to tags
            for tag in tags:
                tag_lower = str(tag).lower() if tag else ''
                if 'crypto' in tag_lower or 'bitcoin' in tag_lower:
                    category = 'crypto'
                    break
                elif 'politics' in tag_lower or 'election' in tag_lower:
                    category = 'politics'
                    break
                elif 'sports' in tag_lower or 'nfl' in tag_lower:
                    category = 'sports'
                    break
                elif 'entertainment' in tag_lower:
                    category = 'entertainment'
                    break

        # Parse end date (gamma API uses endDateIso or endDate)
        end_date_str = data.get('endDateIso', data.get('endDate', data.get('end_date_iso', '')))
        try:
            if end_date_str:
                end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
            else:
                end_date = datetime.now()
        except:
            end_date = datetime.now()

        # Extract price from gamma API format (outcomePrices as list or JSON string)
        import json
        current_price = 50.0  # Default to 50¢

        outcome_prices = data.get('outcomePrices', [])

        # Parse if it's a JSON string
        if isinstance(outcome_prices, str):
            try:
                outcome_prices = json.loads(outcome_prices)
            except:
                outcome_prices = []

        if outcome_prices and len(outcome_prices) > 0:
            try:
                # First price is usually YES outcome
                price_value = float(outcome_prices[0])
                current_price = price_value * 100  # Convert to cents (0.65 -> 65¢)
            except:
                pass

        # Also try tokens format (fallback for CLOB API)
        if current_price == 50.0:
            tokens = data.get('tokens', [])
            if isinstance(tokens, list) and tokens:
                for token in tokens:
                    if isinstance(token, dict):
                        outcome = str(token.get('outcome', '')).lower()
                        if outcome in ['yes', 'true']:
                            price_value = token.get('price', 0.5)
                            current_price = float(price_value) * 100
                            break

        # Volume and liquidity from gamma API
        volume_24h = float(data.get('volume24hr', 0) or 0)
        liquidity = float(data.get('liquidityNum', data.get('liquidity', 0)) or 0)
        bid_ask_spread = float(data.get('spread', 0) or 0)

        return Market(
            id=data.get('conditionId', data.get('condition_id', data.get('id', ''))),
            question=question,
            description=data.get('description', ''),
            category=category,
            current_price=current_price,
            volume_24h=volume_24h,
            liquidity=liquidity,
            bid_ask_spread=bid_ask_spread,
            resolution_source='Polymarket',
            end_date=end_date,
            tags=tags
        )

    def get_orderbook(self, market_id: str) -> dict:
        """
        Get order book for a specific market

        Args:
            market_id: Market ID

        Returns:
            Order book data with bids and asks
        """
        try:
            response = self.session.get(f"{BASE_URL}/orderbook/{market_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching orderbook: {e}")
            return {'bids': [], 'asks': []}

    def search_markets(self, query: str) -> List[Market]:
        """
        Search markets by question/title

        Args:
            query: Search query

        Returns:
            List of matching markets
        """
        all_markets = self.get_markets()
        query_lower = query.lower()
        return [m for m in all_markets if query_lower in m.question.lower()]


# Convenience functions
_client = None

def get_client() -> PolymarketClient:
    """Get singleton Polymarket client"""
    global _client
    if _client is None:
        _client = PolymarketClient()
    return _client

def get_markets(category: Optional[str] = None, min_volume: float = MIN_MARKET_VOLUME, days_ahead: int = 7) -> List[Market]:
    """Fetch markets resolving within days_ahead (default 7 days = this week)"""
    return get_client().get_markets(category, min_volume, days_ahead)

def get_market(market_id_or_url: str) -> Optional[Market]:
    """Fetch market by ID or URL"""
    client = get_client()
    if market_id_or_url.startswith('http'):
        return client.get_market_from_url(market_id_or_url)
    else:
        return client.get_market_by_id(market_id_or_url)

def search_markets(query: str) -> List[Market]:
    """Search markets"""
    return get_client().search_markets(query)
