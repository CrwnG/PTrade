"""
Expected Value (EV) calculations
"""
from ..config import EV_THRESHOLDS
from ..models.market import Market

class EVCalculator:
    """Calculate expected value and edge for trades"""

    def calculate_edge(self, my_probability: float, market_price: float) -> float:
        """
        Calculate edge (difference between real prob and market price)
        Note: This returns raw edge for YES side. Use calculate_edge_with_side() for display.

        Args:
            my_probability: My calculated probability (0-1)
            market_price: Market price in cents (0-100)

        Returns:
            Edge as decimal (e.g., 0.03 for 3% edge)
        """
        market_prob = market_price / 100.0
        edge = my_probability - market_prob
        return edge

    def calculate_edge_with_side(self, my_probability: float, market_price: float) -> tuple:
        """
        Calculate edge and determine which side to bet on.
        Edge is always returned as POSITIVE for the recommended side.

        Args:
            my_probability: My calculated probability of YES (0-1)
            market_price: Market price for YES in cents (0-100)

        Returns:
            Tuple of (edge, side) where edge is always positive for recommended side
        """
        market_prob = market_price / 100.0

        if my_probability >= market_prob:
            # YES is underpriced - recommend YES
            edge = my_probability - market_prob
            side = "YES"
        else:
            # YES is overpriced - recommend NO
            # Edge for NO side is how much YES is overpriced
            edge = market_prob - my_probability
            side = "NO"

        return edge, side

    def calculate_ev(
        self,
        my_probability: float,
        market_price: float,
        position_size: float = 100,
        side: str = "YES"
    ) -> dict:
        """
        Calculate expected value for a trade

        Args:
            my_probability: My calculated probability of YES outcome (0-1)
            market_price: Entry price for YES in cents (0-100)
            position_size: Position size in dollars
            side: Which side to bet on ("YES" or "NO")

        Returns:
            Dict with EV calculation breakdown
        """
        # Validate market price to prevent division by zero
        if not market_price or market_price <= 0 or market_price >= 100:
            return {
                'ev_per_share_cents': 0,
                'total_ev_dollars': 0,
                'ev_percentage': 0,
                'profit_if_win': 0,
                'loss_if_lose': 0,
                'shares': 0
            }

        if side == "YES":
            # For YES bet at market_price cents:
            # If event happens: Profit = (100 - market_price) cents per share
            # If event doesn't happen: Loss = -market_price cents per share
            entry_price = market_price
            profit_if_win = 100 - market_price
            loss_if_lose = -market_price
            win_prob = my_probability
        else:
            # For NO bet: NO price = 100 - YES price
            # If event doesn't happen (NO wins): Profit = YES price cents per share
            # If event happens (NO loses): Loss = -(100 - YES price) cents per share
            entry_price = 100 - market_price  # NO price
            profit_if_win = market_price  # NO wins, we get 100c, paid (100-market_price)
            loss_if_lose = -(100 - market_price)  # NO loses, we lose our stake
            win_prob = 1 - my_probability  # Probability NO wins

        # Expected value per share in cents
        ev_per_share = (win_prob * profit_if_win) + ((1 - win_prob) * loss_if_lose)

        # Number of shares for position size
        shares = position_size / (entry_price / 100) if entry_price > 0 else 0

        # Total EV for position
        total_ev = ev_per_share * shares / 100 if shares > 0 else 0  # Convert cents to dollars

        # Expected return as percentage
        ev_pct = (ev_per_share / entry_price) * 100 if entry_price > 0 else 0

        return {
            'ev_per_share_cents': ev_per_share,
            'total_ev_dollars': total_ev,
            'ev_percentage': ev_pct,
            'profit_if_win': profit_if_win,
            'loss_if_lose': loss_if_lose,
            'shares': shares
        }

    def meets_threshold(self, edge: float, category: str) -> bool:
        """
        Check if edge meets category-specific threshold

        Args:
            edge: Calculated edge (decimal)
            category: Market category

        Returns:
            True if edge meets threshold
        """
        threshold = EV_THRESHOLDS.get(category.lower(), 0.04)
        return edge >= threshold

    def get_verdict(
        self,
        edge: float,
        confidence: str,
        category: str
    ) -> str:
        """
        Get trading verdict based on edge and confidence

        Args:
            edge: Calculated edge (decimal)
            confidence: Confidence level (high/medium/low)
            category: Market category

        Returns:
            Verdict string
        """
        threshold = EV_THRESHOLDS.get(category.lower(), 0.04)

        # STRONG BUY: >= 8% edge + high confidence
        if edge >= 0.08 and confidence == "high":
            return "STRONG BUY YES"

        # BUY: >= 5% edge + high/medium confidence
        if edge >= 0.05 and confidence in ["high", "medium"]:
            return "BUY YES"

        # LEAN: Meets threshold + medium confidence
        if edge >= threshold and confidence == "medium":
            return "LEAN YES"

        # LEAN: Just above threshold + high confidence
        if edge >= threshold and confidence == "high":
            return "BUY YES"

        # Check for negative edge (SHORT opportunity)
        if edge <= -0.08 and confidence == "high":
            return "STRONG BUY NO"

        if edge <= -0.05 and confidence in ["high", "medium"]:
            return "BUY NO"

        if edge <= -threshold and confidence == "medium":
            return "LEAN NO"

        # Default: AVOID
        return "AVOID"

    def get_recommendation_explanation(
        self,
        edge: float,
        confidence: str,
        category: str,
        verdict: str
    ) -> str:
        """
        Get one-sentence explanation for recommendation

        Args:
            edge: Calculated edge
            confidence: Confidence level
            category: Market category
            verdict: Verdict string

        Returns:
            One-sentence explanation
        """
        edge_pct = edge * 100

        if "STRONG BUY YES" in verdict:
            return f"Strong {edge_pct:+.1f}% edge with high confidence data presents exceptional value."

        if "BUY YES" in verdict:
            return f"Solid {edge_pct:+.1f}% edge with {confidence} confidence meets our threshold for entry."

        if "LEAN YES" in verdict:
            return f"Moderate {edge_pct:+.1f}% edge suggests potential value but requires close monitoring."

        if "STRONG BUY NO" in verdict:
            return f"Market significantly overpriced ({edge_pct:.1f}% edge on NO side) with high confidence."

        if "BUY NO" in verdict:
            return f"NO side offers {abs(edge_pct):.1f}% edge with {confidence} confidence."

        if "LEAN NO" in verdict:
            return f"Slight overpricing ({edge_pct:.1f}%) suggests NO side value."

        # AVOID
        threshold = EV_THRESHOLDS.get(category.lower(), 0.04) * 100
        if abs(edge_pct) < threshold:
            return f"Edge of {edge_pct:+.1f}% below {threshold:.0f}% threshold for {category} markets."
        if confidence == "low":
            return f"Despite {edge_pct:+.1f}% edge, low confidence in data quality warrants caution."

        return "Insufficient edge or confidence to justify position."


# Convenience functions
_calculator = None

def get_calculator() -> EVCalculator:
    """Get singleton EV calculator"""
    global _calculator
    if _calculator is None:
        _calculator = EVCalculator()
    return _calculator

def calculate_edge(my_probability: float, market_price: float) -> float:
    """Calculate edge (raw, for YES side)"""
    return get_calculator().calculate_edge(my_probability, market_price)

def calculate_edge_with_side(my_probability: float, market_price: float) -> tuple:
    """Calculate edge and side - edge is always positive for recommended side"""
    return get_calculator().calculate_edge_with_side(my_probability, market_price)

def calculate_ev(my_probability: float, market_price: float, position_size: float = 100, side: str = "YES") -> dict:
    """Calculate EV for YES or NO side"""
    return get_calculator().calculate_ev(my_probability, market_price, position_size, side)

def get_verdict(edge: float, confidence: str, category: str) -> str:
    """Get trading verdict"""
    return get_calculator().get_verdict(edge, confidence, category)

def meets_threshold(edge: float, category: str) -> bool:
    """Check if edge meets threshold"""
    return get_calculator().meets_threshold(edge, category)
