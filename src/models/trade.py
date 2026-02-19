"""
Trade recommendation model
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from .market import Market

@dataclass
class NewsItem:
    """News article related to a market"""
    headline: str
    source: str
    source_type: str  # "primary", "aggregator", "speculation"
    url: str
    timestamp: datetime
    relevance_score: float = 0.5

@dataclass
class WhaleSignal:
    """Whale trading activity signal"""
    whale_activity: bool
    total_volume: float
    direction: str  # "buy", "sell", "neutral"
    timing: str  # "leading", "lagging", "neutral"
    signal_strength: str  # "strong", "medium", "weak"
    transactions: List[dict] = field(default_factory=list)

@dataclass
class TradeRecommendation:
    """Complete trade recommendation with analysis"""
    market: Market
    side: str  # "YES" or "NO"
    entry_price: float
    my_probability: float
    edge: float
    confidence: str  # "high", "medium", "low"
    verdict: str  # "STRONG BUY YES", "BUY YES", "LEAN YES", "AVOID", etc.
    position_size: float  # in dollars
    expected_profit: float
    evidence: List[NewsItem]
    whale_activity: Optional[WhaleSignal]
    exit_signals: List[str]
    risks: List[str]
    timestamp: datetime

    # Crypto-specific fields
    crypto_spot_price: Optional[float] = None
    crypto_strike_price: Optional[float] = None
    crypto_distance_pct: Optional[float] = None
    crypto_time_to_close: Optional[float] = None  # hours

    @property
    def edge_percentage(self) -> float:
        """Edge as percentage"""
        return self.edge * 100

    @property
    def expected_return_pct(self) -> float:
        """Expected return as percentage of position"""
        if self.position_size > 0:
            return (self.expected_profit / self.position_size) * 100
        return 0.0
