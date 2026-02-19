"""
Polymarket Trader - Simple Version
Double-click run.bat to start!
"""
import os
import sys

# Make sure we're in the right directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def clear_screen():
    """Clear the terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')

def show_header():
    """Show the app header"""
    print()
    print("=" * 50)
    print("        POLYMARKET TRADER")
    print("    Find Profitable Betting Opportunities")
    print("=" * 50)

def show_menu():
    """Show the simple main menu"""
    print()
    print("  What would you like to do?")
    print()
    print("  1. Find good bets (scans all markets)")
    print("  2. View my money")
    print("  3. Exit")
    print()

def get_choice():
    """Get user's menu choice"""
    while True:
        try:
            choice = input("  Type 1, 2, or 3 and press Enter: ").strip()
            if choice == '':
                continue
            num = int(choice)
            if 1 <= num <= 3:
                return num
            print("  Please type 1, 2, or 3")
        except ValueError:
            print("  Please type a number (1, 2, or 3)")
        except (KeyboardInterrupt, EOFError):
            return 3  # Exit on Ctrl+C or EOF

def scan_for_opportunities():
    """Scan all markets for good bets"""
    clear_screen()
    show_header()
    print()
    print("  Searching for good bets...")
    print("  This takes about 30 seconds...")
    print()

    try:
        from src.data import polymarket
        from src.main import analyze_market_quick
        from src.output import formatter

        # Get markets for this week
        markets = polymarket.get_markets(days_ahead=7)

        if not markets:
            print("  No markets found right now.")
            print("  Try again later - markets update throughout the day.")
        else:
            print(f"  Checking {min(len(markets), 20)} markets...\n")

            opportunities = []
            for i, market in enumerate(markets[:20], 1):
                short_q = market.question[:40] + "..." if len(market.question) > 40 else market.question
                print(f"  [{i}/{min(len(markets), 20)}] {short_q}")

                try:
                    rec = analyze_market_quick(market)
                    if rec and "BUY" in rec.verdict:
                        opportunities.append(rec)
                        print(f"        -> Found opportunity!")
                    else:
                        print(f"        -> No edge")
                except:
                    print(f"        -> Skipped")

            # Show results
            print()
            print("=" * 50)

            if opportunities:
                print(f"\n  FOUND {len(opportunities)} GOOD BETS!\n")
                opportunities.sort(key=lambda x: x.edge, reverse=True)

                for i, opp in enumerate(opportunities, 1):
                    q = opp.market.question[:40] + "..." if len(opp.market.question) > 40 else opp.market.question
                    side = "YES" if opp.side == "YES" else "NO"

                    print(f"  {i}. {q}")
                    print(f"     Bet {side} | Advantage: {opp.edge*100:.0f}% | Expected profit: ${opp.expected_profit:.2f}")
                    print()
            else:
                print("\n  No good bets found right now.")
                print("  Check back later - new opportunities appear daily!")

            print("=" * 50)

    except Exception as e:
        print("\n  Something went wrong.")
        print("  Please try again. If it keeps failing, restart the program.")

    print()
    input("  Press Enter to go back...")

def view_money():
    """Show portfolio in plain English"""
    clear_screen()
    show_header()
    print()

    try:
        from src.models.portfolio import Portfolio
        portfolio = Portfolio.load()

        print("  YOUR MONEY")
        print("  ----------")
        print()
        print(f"  Total money: ${portfolio.bankroll:.0f}")
        print(f"  Money in bets: ${portfolio.total_deployed():.0f}")
        print(f"  Available to bet: ${portfolio.available_capital():.0f}")
        print()

        # Show profit/loss
        pnl = portfolio.total_unrealized_pnl()
        if pnl >= 0:
            print(f"  Current profit: ${pnl:.0f}")
        else:
            print(f"  Current loss: ${abs(pnl):.0f}")

        print()

        # Show positions
        if portfolio.positions:
            print("  YOUR BETS:")
            for i, pos in enumerate(portfolio.positions, 1):
                q = pos.question[:35] + "..." if len(pos.question) > 35 else pos.question
                print(f"    {i}. {q}")
                print(f"       {pos.side} at {pos.entry_price:.0f} cents")
                if pos.unrealized_pnl >= 0:
                    print(f"       Profit so far: ${pos.unrealized_pnl:.0f}")
                else:
                    print(f"       Loss so far: ${abs(pos.unrealized_pnl):.0f}")
        else:
            print("  You have no current bets.")

        print()

        # Monthly summary
        summary = portfolio.get_monthly_summary()
        print("  THIS MONTH:")
        print(f"    Bets made: {summary['trades']}")
        if summary['trades'] > 0:
            print(f"    Win rate: {summary['win_rate']*100:.0f}%")
        print(f"    Profit: ${summary['pnl']:.0f}")
        print(f"    Goal: ${summary['pnl']:.0f} of $200-$300 target")

    except Exception as e:
        print("  Could not load your money info.")
        print("  The data file may be missing or corrupted.")

    print()
    input("  Press Enter to go back...")

def main():
    """Main program"""
    print()
    print("  Starting Polymarket Trader...")
    print("  Loading...")

    # Check modules load
    try:
        from src.data import polymarket
        from src.models.portfolio import Portfolio
        print("  Ready!")
    except Exception as e:
        print()
        print("  Error: Could not start the program.")
        print("  Make sure you have installed the requirements:")
        print("    pip install -r requirements.txt")
        print()
        input("  Press Enter to exit...")
        return

    # Main loop
    while True:
        clear_screen()
        show_header()
        show_menu()

        choice = get_choice()

        if choice == 1:
            scan_for_opportunities()
        elif choice == 2:
            view_money()
        elif choice == 3:
            clear_screen()
            show_header()
            print()
            print("  Goodbye! Good luck with your bets!")
            print()
            break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Goodbye!")
    except Exception as e:
        print("\n  Something went wrong.")
        print("  Please restart the program.")
        input("\n  Press Enter to exit...")
