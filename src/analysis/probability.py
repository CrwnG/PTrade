"""
Probability calculations and Bayesian inference
"""
from typing import Optional, Dict
from ..models.market import Market

class ProbabilityCalculator:
    """Calculate real estimated probabilities using Bayesian inference"""

    def market_price_to_probability(self, price: float) -> float:
        """
        Convert market price to implied probability

        Args:
            price: Market price in cents (0-100)

        Returns:
            Probability (0-1)
        """
        return price / 100.0

    def calculate_crypto_daily_close_probability(
        self,
        current_price: float,
        strike_price: float,
        time_to_close_hours: float,
        volatility_factor: float = 0.02
    ) -> tuple[float, str]:
        """
        Calculate probability for crypto daily close markets

        Args:
            current_price: Current spot price
            strike_price: Strike price from market
            time_to_close_hours: Hours until close
            volatility_factor: Expected volatility (default 2% per day)

        Returns:
            Tuple of (probability, confidence_level)
        """
        # Validate inputs to prevent division by zero
        if not current_price or current_price <= 0:
            return 0.50, "low"  # Return neutral probability with low confidence

        if not strike_price or strike_price <= 0:
            return 0.50, "low"

        # Calculate distance as percentage
        if current_price > strike_price:
            # Currently above strike - calculate prob of closing above
            distance_pct = (current_price - strike_price) / current_price
        else:
            # Currently below strike - calculate prob of closing above
            distance_pct = (strike_price - current_price) / current_price

        # Adjust for time remaining (more time = more uncertainty)
        time_factor = time_to_close_hours / 24.0  # Normalize to days
        uncertainty = volatility_factor * time_factor

        # Calculate base probability
        if current_price > strike_price:
            # Above strike: High base probability of staying above
            base_prob = 0.95 - (distance_pct * 2)
            # Adjust for volatility/time
            prob = base_prob - uncertainty
        else:
            # Below strike: Low base probability of going above
            base_prob = 0.05 + (distance_pct * 2)
            # Adjust for volatility/time
            prob = base_prob + uncertainty

        # Clamp between 0.05 and 0.95
        prob = max(0.05, min(0.95, prob))

        # Determine confidence
        if abs(distance_pct) > 0.05:  # More than 5% away
            confidence = "high"
        elif abs(distance_pct) > 0.02:  # 2-5% away
            confidence = "medium"
        else:
            confidence = "low"  # Very close to strike

        return prob, confidence

    def calculate_real_probability(
        self,
        market: Market,
        external_data: Optional[Dict] = None
    ) -> tuple[float, str]:
        """
        Calculate real estimated probability using multiple sources

        Args:
            market: Market object
            external_data: Optional dict with external data (crypto prices, news, etc.)

        Returns:
            Tuple of (probability, confidence_level)
        """
        # Start with market implied probability
        implied_prob = self.market_price_to_probability(market.current_price)

        # For crypto daily close markets
        if market.category == 'crypto' and external_data:
            crypto_data = external_data.get('crypto', {})
            if crypto_data:
                return self.calculate_crypto_daily_close_probability(
                    current_price=crypto_data.get('current_price', 0),
                    strike_price=crypto_data.get('strike_price', 0),
                    time_to_close_hours=crypto_data.get('time_to_close_hours', 24)
                )

        # For other markets, use a weighted combination
        # This is a simplified version - in reality would incorporate:
        # - Raw verifiable data
        # - Historical Polymarket accuracy
        # - Bayesian assessment

        # Default: Use implied probability with slight adjustment
        # Assume market is generally efficient but with some inefficiencies
        confidence = "medium"

        # Check if market has good liquidity
        if market.liquidity < 10000:
            confidence = "low"
        elif market.liquidity > 100000:
            confidence = "high"

        return implied_prob, confidence

    def bayesian_update(
        self,
        prior: float,
        likelihood: float,
        evidence_strength: float = 0.5
    ) -> float:
        """
        Update probability using Bayesian inference

        Args:
            prior: Prior probability (0-1)
            likelihood: Likelihood of evidence given hypothesis (0-1)
            evidence_strength: Strength of evidence (0-1)

        Returns:
            Updated probability
        """
        # Simplified Bayesian update
        # posterior ∝ likelihood × prior

        # Weight the update by evidence strength
        posterior = prior + (likelihood - prior) * evidence_strength

        # Clamp between 0 and 1
        return max(0.0, min(1.0, posterior))

    def get_confidence_level(
        self,
        probability: float,
        market: Market,
        data_quality: str = "medium"
    ) -> str:
        """
        Determine confidence level in probability estimate

        Args:
            probability: Calculated probability
            market: Market object
            data_quality: Quality of underlying data (high/medium/low)

        Returns:
            Confidence level (high/medium/low)
        """
        factors = []

        # Factor 1: Market liquidity
        if market.liquidity > 100000:
            factors.append("high")
        elif market.liquidity > 50000:
            factors.append("medium")
        else:
            factors.append("low")

        # Factor 2: Bid-ask spread
        if market.bid_ask_spread < 2.0:
            factors.append("high")
        elif market.bid_ask_spread < 5.0:
            factors.append("medium")
        else:
            factors.append("low")

        # Factor 3: Data quality
        factors.append(data_quality)

        # Factor 4: Extreme probabilities are usually more confident
        if probability < 0.2 or probability > 0.8:
            factors.append("high")
        else:
            factors.append("medium")

        # Count confidence levels
        high_count = factors.count("high")
        low_count = factors.count("low")

        if high_count >= 3:
            return "high"
        elif low_count >= 3:
            return "low"
        else:
            return "medium"


# Convenience functions
_calculator = None

def get_calculator() -> ProbabilityCalculator:
    """Get singleton calculator"""
    global _calculator
    if _calculator is None:
        _calculator = ProbabilityCalculator()
    return _calculator

def calculate_probability(market: Market, external_data: Optional[Dict] = None) -> tuple[float, str]:
    """Calculate probability for a market"""
    return get_calculator().calculate_real_probability(market, external_data)

def market_price_to_probability(price: float) -> float:
    """Convert price to probability"""
    return get_calculator().market_price_to_probability(price)
