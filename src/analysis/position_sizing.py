"""
Dynamic position sizing based on edge and confidence
"""
from typing import Optional
from ..config import POSITION_SIZING, BANKROLL
from ..models.portfolio import Portfolio

class PositionSizer:
    """Calculate position sizes based on Kelly Criterion and risk rules"""

    def __init__(self, bankroll: float = BANKROLL):
        self.bankroll = bankroll
        self.sizing_rules = POSITION_SIZING

    def calculate_position_size(
        self,
        edge: float,
        confidence: str,
        portfolio: Optional[Portfolio] = None
    ) -> dict:
        """
        Calculate position size based on edge and confidence

        Args:
            edge: Calculated edge (decimal, e.g., 0.05 for 5%)
            confidence: Confidence level (high/medium/low)
            portfolio: Optional Portfolio object to check current positions

        Returns:
            Dict with position size and reasoning
        """
        # Load portfolio if not provided
        if portfolio is None:
            portfolio = Portfolio.load()

        # Get available capital
        available = portfolio.available_capital()
        current_bankroll = portfolio.bankroll

        # Validate bankroll to prevent division by zero
        if not current_bankroll or current_bankroll <= 0:
            return {
                'position_size': 0,
                'position_pct': 0,
                'reasoning': "Invalid bankroll (must be > 0)",
                'can_trade': False
            }

        # Base position sizing on edge
        if edge >= 0.08:
            # Very strong edge: 15% max
            base_pct = min(self.sizing_rules['high_conviction'], 0.15)
        elif edge >= 0.05:
            # Strong edge: 10%
            base_pct = 0.10
        elif edge >= 0.03:
            # Good edge: 7.5%
            base_pct = 0.075
        else:
            # Minimal edge: 5%
            base_pct = self.sizing_rules['base_min']

        # Adjust for confidence
        if confidence == "low":
            base_pct *= 0.5  # Cut in half for low confidence
        elif confidence == "high":
            base_pct *= 1.0  # Full size for high confidence
        else:  # medium
            base_pct *= 0.75  # 75% for medium confidence

        # Calculate dollar amount
        position_size = current_bankroll * base_pct

        # Apply risk limits
        max_single = current_bankroll * self.sizing_rules['max_single']
        position_size = min(position_size, max_single)

        # Check concurrent position limit
        if len(portfolio.positions) >= self.sizing_rules['max_concurrent']:
            return {
                'position_size': 0,
                'position_pct': 0,
                'reasoning': f"Maximum {self.sizing_rules['max_concurrent']} concurrent positions reached",
                'can_trade': False
            }

        # Check total deployed capital
        max_deployed = current_bankroll * self.sizing_rules['max_deployed']
        currently_deployed = portfolio.total_deployed()

        if currently_deployed >= max_deployed:
            return {
                'position_size': 0,
                'position_pct': 0,
                'reasoning': f"Maximum {self.sizing_rules['max_deployed']*100:.0f}% capital deployment reached",
                'can_trade': False
            }

        # Adjust for available capital
        remaining_capacity = max_deployed - currently_deployed
        position_size = min(position_size, remaining_capacity, available)

        if position_size < 10:  # Minimum $10 position
            return {
                'position_size': 0,
                'position_pct': 0,
                'reasoning': "Insufficient available capital for meaningful position",
                'can_trade': False
            }

        position_pct = (position_size / current_bankroll) * 100

        return {
            'position_size': round(position_size, 2),
            'position_pct': round(position_pct, 2),
            'reasoning': f"{position_pct:.1f}% of bankroll based on {edge*100:+.1f}% edge with {confidence} confidence",
            'can_trade': True,
            'available_capital': round(available, 2),
            'max_position_allowed': round(max_single, 2)
        }

    def check_risk_limits(
        self,
        position_size: float,
        portfolio: Optional[Portfolio] = None
    ) -> dict:
        """
        Check if position size is within risk limits

        Args:
            position_size: Proposed position size in dollars
            portfolio: Optional Portfolio object

        Returns:
            Dict with pass/fail and details
        """
        if portfolio is None:
            portfolio = Portfolio.load()

        current_bankroll = portfolio.bankroll
        checks = {
            'all_passed': True,
            'checks': []
        }

        # Check 1: Single position limit (15% max)
        max_single = current_bankroll * self.sizing_rules['max_single']
        single_check = {
            'name': 'Single Position Limit',
            'passed': position_size <= max_single,
            'limit': max_single,
            'value': position_size
        }
        checks['checks'].append(single_check)
        if not single_check['passed']:
            checks['all_passed'] = False

        # Check 2: Concurrent positions
        concurrent_check = {
            'name': 'Concurrent Positions',
            'passed': len(portfolio.positions) < self.sizing_rules['max_concurrent'],
            'limit': self.sizing_rules['max_concurrent'],
            'value': len(portfolio.positions)
        }
        checks['checks'].append(concurrent_check)
        if not concurrent_check['passed']:
            checks['all_passed'] = False

        # Check 3: Total deployment
        max_deployed = current_bankroll * self.sizing_rules['max_deployed']
        total_after = portfolio.total_deployed() + position_size
        deployment_check = {
            'name': 'Total Capital Deployment',
            'passed': total_after <= max_deployed,
            'limit': max_deployed,
            'value': total_after
        }
        checks['checks'].append(deployment_check)
        if not deployment_check['passed']:
            checks['all_passed'] = False

        return checks

    def get_max_position_for_market(
        self,
        market_liquidity: float,
        slippage_tolerance: float = 0.01
    ) -> float:
        """
        Calculate maximum position size based on market liquidity

        Args:
            market_liquidity: Total market liquidity in dollars
            slippage_tolerance: Maximum acceptable slippage (default 1%)

        Returns:
            Maximum position size to avoid excessive slippage
        """
        # Rule of thumb: Don't exceed 10% of market liquidity for single trade
        # to keep slippage under control
        max_for_liquidity = market_liquidity * 0.10

        # Also consider slippage - for 1% max slippage, position should be
        # small relative to order book depth
        max_for_slippage = market_liquidity * slippage_tolerance * 10

        return min(max_for_liquidity, max_for_slippage)


# Convenience functions
_sizer = None

def get_sizer(bankroll: float = BANKROLL) -> PositionSizer:
    """Get singleton position sizer"""
    global _sizer
    if _sizer is None:
        _sizer = PositionSizer(bankroll)
    return _sizer

def calculate_position_size(
    edge: float,
    confidence: str,
    portfolio: Optional[Portfolio] = None
) -> dict:
    """Calculate position size"""
    return get_sizer().calculate_position_size(edge, confidence, portfolio)

def check_risk_limits(position_size: float, portfolio: Optional[Portfolio] = None) -> dict:
    """Check risk limits"""
    return get_sizer().check_risk_limits(position_size, portfolio)
