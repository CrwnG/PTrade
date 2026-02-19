"""
Polymarket Trading Tool - Simple CLI
Commands: scan, analyze, portfolio
"""
import argparse
import re
from datetime import datetime, timezone
from typing import Optional

from .data import polymarket, crypto_prices
from .analysis import probability, ev_calculator, position_sizing
from .models.market import Market
from .models.trade import TradeRecommendation
from .models.portfolio import Portfolio
from .output import formatter


def analyze_market(market_url_or_id: str) -> Optional[TradeRecommendation]:
    """Analyze a specific market"""
    print("Fetching market...")

    market = polymarket.get_market(market_url_or_id)
    if not market:
        print(f"Could not find market: {market_url_or_id}")
        return None

    print(f"Found: {market.question[:60]}...")
    print(f"Category: {market.category} | Price: {market.current_price:.0f}c\n")

    portfolio = Portfolio.load()
    external_data = {}

    # For crypto, get prices
    if market.category == 'crypto':
        symbol, strike = extract_crypto_info(market.question)
        if symbol and strike:
            print(f"Getting {symbol} price...")
            try:
                avg_price, prices = crypto_prices.get_average_price(symbol)
                if avg_price:
                    print(f"  Spot: ${avg_price:,.0f}")
                    distance_info = crypto_prices.check_daily_close_distance(symbol, strike)
                    if distance_info:
                        external_data['crypto'] = distance_info
                        print(f"  Strike: ${strike:,.0f}")
                        print(f"  Distance: {distance_info['distance_pct']:.1f}%")
                        print(f"  Time to close: {distance_info['time_to_close_hours']:.1f}h\n")
                else:
                    print("  Could not fetch prices\n")
            except Exception as e:
                print(f"  Error: {e}\n")

    # Calculate
    print("Calculating...")
    my_prob, confidence = probability.calculate_probability(market, external_data)

    # Get edge and recommended side (edge is always positive for recommended side)
    edge, side = ev_calculator.calculate_edge_with_side(my_prob, market.current_price)
    raw_edge = ev_calculator.calculate_edge(my_prob, market.current_price)  # For verdict logic
    verdict = ev_calculator.get_verdict(raw_edge, confidence, market.category)

    print(f"  My probability: {my_prob:.0%}")
    print(f"  Edge: {edge*100:+.1f}% on {side}")
    print(f"  Verdict: {verdict}\n")

    # Position sizing (use absolute edge)
    sizing = position_sizing.calculate_position_size(edge, confidence, portfolio)

    if not sizing['can_trade']:
        print(f"Cannot trade: {sizing['reasoning']}\n")
        position_size = 0
        expected_profit = 0
    else:
        position_size = sizing['position_size']
        ev_data = ev_calculator.calculate_ev(my_prob, market.current_price, position_size, side)
        expected_profit = ev_data['total_ev_dollars']
        print(f"Position: ${position_size:.0f} ({sizing['position_pct']:.0f}% of bankroll)")
        print(f"Expected profit: ${expected_profit:+.2f}\n")

    # Exit signals and risks
    exit_signals = generate_exit_signals(market, external_data, edge)
    risks = generate_risks(market, external_data)

    # Create recommendation (edge is always positive for recommended side)
    recommendation = TradeRecommendation(
        market=market,
        side=side,
        entry_price=market.current_price if side == "YES" else (100 - market.current_price),
        my_probability=my_prob,
        edge=edge,  # Always positive for recommended side
        confidence=confidence,
        verdict=verdict,
        position_size=position_size,
        expected_profit=expected_profit,
        evidence=[],
        whale_activity=None,
        exit_signals=exit_signals,
        risks=risks,
        timestamp=datetime.now(timezone.utc),
        crypto_spot_price=external_data.get('crypto', {}).get('current_price'),
        crypto_strike_price=external_data.get('crypto', {}).get('strike_price'),
        crypto_distance_pct=external_data.get('crypto', {}).get('distance_pct'),
        crypto_time_to_close=external_data.get('crypto', {}).get('time_to_close_hours')
    )

    # Display formatted output
    output = formatter.format_recommendation(recommendation, portfolio)
    print(output)

    return recommendation


def extract_crypto_info(question: str) -> tuple[Optional[str], Optional[float]]:
    """Extract crypto symbol and strike price from question"""
    symbol = None
    strike = None

    question_lower = question.lower()
    if 'bitcoin' in question_lower or 'btc' in question_lower:
        symbol = 'BTC'
    elif 'ethereum' in question_lower or 'eth' in question_lower:
        symbol = 'ETH'
    elif 'solana' in question_lower or 'sol' in question_lower:
        symbol = 'SOL'

    price_match = re.search(r'\$?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)', question)
    if price_match:
        price_str = price_match.group(1).replace(',', '')
        try:
            strike = float(price_str)
        except:
            pass

    return symbol, strike


def generate_exit_signals(market: Market, external_data: dict, edge: float) -> list[str]:
    """Generate exit signal warnings"""
    signals = []

    if edge < 0.02:
        signals.append("If edge drops below 2%, consider exiting at 70-80% of max profit")

    signals.append("If breaking news contradicts thesis, cut position by 50%")

    if market.category == 'crypto' and external_data.get('crypto'):
        crypto = external_data['crypto']
        current = crypto['current_price']
        strike = crypto['strike_price']

        if current > strike:
            threshold_price = strike * 1.01
            signals.append(f"If price drops below ${threshold_price:,.0f}, re-evaluate immediately")
        else:
            threshold_price = strike * 0.99
            signals.append(f"If price fails to break ${threshold_price:,.0f} within 2h of close, consider exit")

    return signals


def generate_risks(market: Market, external_data: dict) -> list[str]:
    """Generate risk scenarios"""
    risks = []

    if market.category == 'crypto':
        risks.append("Flash crash or manipulation (Low)")
        risks.append("Major news causing 5%+ move (Medium)")
    elif market.category == 'politics':
        risks.append("Surprise announcement or scandal (Medium)")
    elif market.category == 'sports':
        risks.append("Key player injury or lineup change (Medium)")

    return risks


def scan_category(category: str):
    """Scan markets for opportunities"""
    print(f"Scanning {category} markets...\n")

    markets = polymarket.get_markets(category=category if category != 'all' else None)

    if not markets:
        print(f"No markets found for: {category}")
        return

    print(f"Found {len(markets)} markets\n")

    opportunities = []
    analyzed = 0
    errors = 0

    for i, market in enumerate(markets[:20], 1):
        print(f"[{i}/20] {market.question[:55]}...")

        try:
            rec = analyze_market_quick(market)
            analyzed += 1
            if rec and rec.verdict in ["STRONG BUY YES", "BUY YES", "STRONG BUY NO", "BUY NO"]:
                opportunities.append(rec)
                print(f"       [+] Edge: {rec.edge_percentage:+.1f}%")
            else:
                print(f"       [-] No opportunity")
        except Exception as e:
            errors += 1
            print(f"       [!] Error")

    # Summary
    print(f"\n{'='*60}")
    print(f"SCAN COMPLETE: {analyzed} analyzed, {errors} errors")
    print(f"{'='*60}\n")

    if opportunities:
        print(f"FOUND {len(opportunities)} OPPORTUNITIES:\n")
        opportunities.sort(key=lambda x: x.edge, reverse=True)
        for i, opp in enumerate(opportunities, 1):
            print(f"{i}. {formatter.format_summary(opp)}")
    else:
        print("No +EV opportunities found.")


def analyze_market_quick(market: Market) -> Optional[TradeRecommendation]:
    """Quick analysis without output"""
    portfolio = Portfolio.load()
    external_data = {}

    if market.category == 'crypto':
        symbol, strike = extract_crypto_info(market.question)
        if symbol and strike:
            try:
                avg_price, prices = crypto_prices.get_average_price(symbol)
                if avg_price and avg_price > 0:
                    distance_info = crypto_prices.check_daily_close_distance(symbol, strike)
                    if distance_info:
                        external_data['crypto'] = distance_info
            except:
                pass

    my_prob, confidence = probability.calculate_probability(market, external_data)

    # Get edge and side (edge is always positive for recommended side)
    edge, side = ev_calculator.calculate_edge_with_side(my_prob, market.current_price)
    raw_edge = ev_calculator.calculate_edge(my_prob, market.current_price)
    verdict = ev_calculator.get_verdict(raw_edge, confidence, market.category)

    # Use absolute edge for position sizing
    sizing = position_sizing.calculate_position_size(edge, confidence, portfolio)

    if not sizing['can_trade']:
        return None

    ev_data = ev_calculator.calculate_ev(my_prob, market.current_price, sizing['position_size'], side)

    return TradeRecommendation(
        market=market,
        side=side,
        entry_price=market.current_price if side == "YES" else (100 - market.current_price),
        my_probability=my_prob,
        edge=edge,  # Always positive for recommended side
        confidence=confidence,
        verdict=verdict,
        position_size=sizing['position_size'],
        expected_profit=ev_data['total_ev_dollars'],
        evidence=[],
        whale_activity=None,
        exit_signals=[],
        risks=[],
        timestamp=datetime.now(timezone.utc)
    )


def view_portfolio():
    """Display portfolio"""
    portfolio = Portfolio.load()

    print(f"\n{'='*60}")
    print("PORTFOLIO")
    print(f"{'='*60}\n")

    print(f"Bankroll:  ${portfolio.bankroll:.0f}")
    print(f"Deployed:  ${portfolio.total_deployed():.0f}")
    print(f"Available: ${portfolio.available_capital():.0f}")
    print(f"P&L:       ${portfolio.total_unrealized_pnl():+.0f}\n")

    if portfolio.positions:
        print("POSITIONS:")
        for i, pos in enumerate(portfolio.positions, 1):
            print(f"  {i}. {pos.question[:50]}...")
            print(f"     {pos.side} @ {pos.entry_price:.0f}c | P&L: ${pos.unrealized_pnl:+.0f}")
    else:
        print("No open positions")

    summary = portfolio.get_monthly_summary()
    print(f"\n{'='*60}")
    print("THIS MONTH")
    print(f"{'='*60}\n")

    print(f"Trades: {summary['trades']} | Win Rate: {summary['win_rate']*100:.0f}%")
    print(f"P&L: ${summary['pnl']:+.0f} ({summary['roi']*100:+.0f}% ROI)")
    print(f"Goal: {summary['progress_to_goal']:.0f}% toward $200-$300 target\n")


def show_help():
    """Show simple help"""
    print("""
POLYMARKET TRADER - COMMANDS
=============================

  scan <category>    Find +EV opportunities
                     Categories: crypto, politics, sports, entertainment, all

  analyze <url>      Analyze a specific market
                     Pass a Polymarket URL or market ID

  portfolio          View your portfolio and P&L

EXAMPLES:
  python -m src.main scan crypto
  python -m src.main scan all
  python -m src.main analyze https://polymarket.com/event/...
  python -m src.main portfolio
""")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Polymarket Trading Tool",
        add_help=False
    )

    subparsers = parser.add_subparsers(dest='command')

    # Main commands
    analyze_parser = subparsers.add_parser('analyze')
    analyze_parser.add_argument('market')

    scan_parser = subparsers.add_parser('scan')
    scan_parser.add_argument('category', choices=['crypto', 'politics', 'sports', 'entertainment', 'all'])

    subparsers.add_parser('portfolio')

    # Aliases
    check_parser = subparsers.add_parser('check')  # alias for analyze
    check_parser.add_argument('market')

    quick_parser = subparsers.add_parser('quick')  # alias for scan
    quick_parser.add_argument('category', choices=['crypto', 'politics', 'sports', 'entertainment', 'all'])

    subparsers.add_parser('help')

    args = parser.parse_args()

    if not args.command or args.command == 'help':
        show_help()
        return

    try:
        if args.command in ['analyze', 'check']:
            analyze_market(args.market)

        elif args.command in ['scan', 'quick']:
            scan_category(args.category)

        elif args.command == 'portfolio':
            view_portfolio()

    except KeyboardInterrupt:
        print("\n\nCancelled")
    except Exception as e:
        print(f"\nError: {e}")


if __name__ == '__main__':
    main()
