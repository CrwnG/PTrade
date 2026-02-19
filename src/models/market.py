"""
Market data model
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Market:
    """Represents a Polymarket prediction market"""
    id: str
    question: str
    description: str
    category: str  # crypto, politics, sports, entertainment
    current_price: float  # in cents (0-100)
    volume_24h: float
    liquidity: float
    bid_ask_spread: float
    resolution_source: str
    end_date: datetime
    tags: Optional[list] = None

    @property
    def implied_probability(self) -> float:
        """Convert price to implied probability"""
        return self.current_price / 100.0

    def __str__(self):
        return f"{self.question} ({self.current_price}¢ = {self.implied_probability:.1%})"
