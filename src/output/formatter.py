"""
Response formatter - outputs analysis in plain English
"""
from ..models.trade import TradeRecommendation
from ..models.portfolio import Portfolio

class ResponseFormatter:
    """Format trade recommendations in plain English"""

    def format_recommendation(self, rec: TradeRecommendation, portfolio: Portfolio = None) -> str:
        """Format complete trade recommendation in plain English"""
        if portfolio is None:
            portfolio = Portfolio.load()

        lines = []

        # Header
        lines.append(f"\n{'='*60}")
        lines.append(f"  {rec.market.question}")
        lines.append(f"{'='*60}\n")

        # Simple verdict
        if "BUY" in rec.verdict:
            if rec.side == "YES":
                lines.append("  RECOMMENDATION: Bet YES (you think it WILL happen)")
            else:
                lines.append("  RECOMMENDATION: Bet NO (you think it WON'T happen)")
        else:
            lines.append("  RECOMMENDATION: Skip this one")

        lines.append("")

        # Plain English explanation
        market_thinks = rec.market.current_price
        we_think = rec.my_probability * 100

        lines.append("  WHY:")
        if rec.side == "YES":
            lines.append(f"    Market says: {market_thinks:.0f}% chance")
            lines.append(f"    We calculate: {we_think:.0f}% chance")
            lines.append(f"    Your advantage: {rec.edge_percentage:.1f}%")
        else:
            lines.append(f"    Market says: {market_thinks:.0f}% chance of YES")
            lines.append(f"    We calculate: {we_think:.0f}% chance of YES")
            lines.append(f"    So bet NO - your advantage: {rec.edge_percentage:.1f}%")

        lines.append("")

        # Money
        lines.append("  MONEY:")
        lines.append(f"    Suggested bet: ${rec.position_size:.0f}")
        lines.append(f"    Expected profit: ${rec.expected_profit:.2f}")

        # Win/Loss calculation - FIX: use correct probability for side
        if rec.side == "YES":
            win_prob = rec.my_probability
            profit_if_win = 100 - rec.entry_price
            loss_if_lose = rec.entry_price
        else:
            win_prob = 1 - rec.my_probability  # NO wins when YES doesn't happen
            profit_if_win = rec.entry_price  # NO profit = YES price
            loss_if_lose = 100 - rec.entry_price  # NO cost

        lines.append(f"    If you win ({win_prob:.0%}): +{profit_if_win:.0f} cents per share")
        lines.append(f"    If you lose ({1-win_prob:.0%}): -{loss_if_lose:.0f} cents per share")

        lines.append("")
        lines.append(f"{'='*60}\n")

        return "\n".join(lines)

    def format_summary(self, rec: TradeRecommendation) -> str:
        """Format brief summary in plain English"""
        q = rec.market.question[:45] + "..." if len(rec.market.question) > 45 else rec.market.question

        if rec.side == "YES":
            action = "Bet YES"
        else:
            action = "Bet NO"

        return (
            f"  {action}: {q}\n"
            f"    Advantage: {rec.edge_percentage:.1f}% | "
            f"Bet: ${rec.position_size:.0f} | "
            f"Expected profit: ${rec.expected_profit:.2f}\n"
        )

    def format_simple(self, rec: TradeRecommendation) -> str:
        """Ultra-simple one-liner for scanning"""
        if rec.side == "YES":
            action = "YES"
        else:
            action = "NO"

        return f"Bet {action} | +{rec.edge_percentage:.0f}% advantage | Profit: ${rec.expected_profit:.2f}"


# Convenience functions
_formatter = None

def get_formatter() -> ResponseFormatter:
    """Get singleton formatter"""
    global _formatter
    if _formatter is None:
        _formatter = ResponseFormatter()
    return _formatter

def format_recommendation(rec: TradeRecommendation, portfolio: Portfolio = None) -> str:
    """Format full recommendation"""
    return get_formatter().format_recommendation(rec, portfolio)

def format_summary(rec: TradeRecommendation) -> str:
    """Format brief summary"""
    return get_formatter().format_summary(rec)

def format_simple(rec: TradeRecommendation) -> str:
    """Format ultra-simple"""
    return get_formatter().format_simple(rec)
