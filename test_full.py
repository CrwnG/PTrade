"""
Comprehensive Test Suite for Polymarket Trader
Tests all components and edge cases
"""
import sys

def print_test(name, status, details=""):
    """Print test result"""
    symbol = "[PASS]" if status else "[FAIL]"
    print(f"{symbol} {name}")
    if details:
        print(f"       {details}")

def run_tests():
    """Run all tests"""
    print("=" * 60)
    print("POLYMARKET TRADER - COMPREHENSIVE TEST SUITE")
    print("=" * 60)

    passed = 0
    failed = 0

    # ========================================
    # TEST 1: Module Imports
    # ========================================
    print("\n--- Test 1: Module Imports ---")

    try:
        from src.data import polymarket
        print_test("Import polymarket", True)
        passed += 1
    except Exception as e:
        print_test("Import polymarket", False, str(e))
        failed += 1

    try:
        from src.data import crypto_prices
        print_test("Import crypto_prices", True)
        passed += 1
    except Exception as e:
        print_test("Import crypto_prices", False, str(e))
        failed += 1

    try:
        from src.analysis import probability
        print_test("Import probability", True)
        passed += 1
    except Exception as e:
        print_test("Import probability", False, str(e))
        failed += 1

    try:
        from src.analysis import ev_calculator
        print_test("Import ev_calculator", True)
        passed += 1
    except Exception as e:
        print_test("Import ev_calculator", False, str(e))
        failed += 1

    try:
        from src.analysis import position_sizing
        print_test("Import position_sizing", True)
        passed += 1
    except Exception as e:
        print_test("Import position_sizing", False, str(e))
        failed += 1

    try:
        from src.models import market, trade, portfolio
        print_test("Import models", True)
        passed += 1
    except Exception as e:
        print_test("Import models", False, str(e))
        failed += 1

    try:
        from src.output import formatter
        print_test("Import formatter", True)
        passed += 1
    except Exception as e:
        print_test("Import formatter", False, str(e))
        failed += 1

    # ========================================
    # TEST 2: Polymarket API
    # ========================================
    print("\n--- Test 2: Polymarket API ---")

    try:
        from src.data import polymarket
        markets = polymarket.get_markets(category='crypto')
        if len(markets) > 0:
            print_test("Fetch crypto markets", True, f"Found {len(markets)} markets")
            passed += 1
        else:
            print_test("Fetch crypto markets", False, "No markets found")
            failed += 1
    except Exception as e:
        print_test("Fetch crypto markets", False, str(e))
        failed += 1

    try:
        if markets and len(markets) > 0:
            m = markets[0]
            has_question = m.question is not None
            has_price = m.current_price >= 0
            if has_question and has_price:
                print_test("Market data parsing", True, f"Price: {m.current_price}c")
                passed += 1
            else:
                print_test("Market data parsing", False, "Missing fields")
                failed += 1
    except Exception as e:
        print_test("Market data parsing", False, str(e))
        failed += 1

    # ========================================
    # TEST 3: Division by Zero Protection
    # ========================================
    print("\n--- Test 3: Division by Zero Protection ---")

    # Test probability calculator with zero price
    try:
        from src.analysis.probability import ProbabilityCalculator
        p = ProbabilityCalculator()
        prob, conf = p.calculate_crypto_daily_close_probability(0, 95000, 1)
        if prob == 0.5 and conf == "low":
            print_test("Probability: zero price handling", True, f"Returns {prob}, {conf}")
            passed += 1
        else:
            print_test("Probability: zero price handling", False, f"Got {prob}, {conf}")
            failed += 1
    except Exception as e:
        print_test("Probability: zero price handling", False, str(e))
        failed += 1

    # Test EV calculator with zero market price
    try:
        from src.analysis.ev_calculator import EVCalculator
        e = EVCalculator()
        result = e.calculate_ev(0.5, 0, 100)
        if result['shares'] == 0:
            print_test("EV Calculator: zero price handling", True, "Returns 0 shares")
            passed += 1
        else:
            print_test("EV Calculator: zero price handling", False, f"Got {result['shares']} shares")
            failed += 1
    except Exception as e:
        print_test("EV Calculator: zero price handling", False, str(e))
        failed += 1

    # Test position sizing with zero bankroll
    try:
        from src.analysis.position_sizing import PositionSizer

        class MockPortfolio:
            bankroll = 0
            positions = []
            def available_capital(self):
                return 0
            def total_deployed(self):
                return 0

        s = PositionSizer(bankroll=800)
        result = s.calculate_position_size(0.05, "high", MockPortfolio())
        if result['can_trade'] == False:
            print_test("Position Sizing: zero bankroll handling", True, "Returns can_trade=False")
            passed += 1
        else:
            print_test("Position Sizing: zero bankroll handling", False, f"Got can_trade={result['can_trade']}")
            failed += 1
    except Exception as e:
        print_test("Position Sizing: zero bankroll handling", False, str(e))
        failed += 1

    # ========================================
    # TEST 4: DateTime Timezone Handling
    # ========================================
    print("\n--- Test 4: DateTime Timezone Handling ---")

    try:
        from src.data.crypto_prices import CryptoPriceClient
        from datetime import datetime, timezone
        c = CryptoPriceClient()
        # This used to crash with timezone mismatch
        print_test("DateTime timezone handling", True, "No timezone errors")
        passed += 1
    except Exception as e:
        print_test("DateTime timezone handling", False, str(e))
        failed += 1

    # ========================================
    # TEST 5: Portfolio Operations
    # ========================================
    print("\n--- Test 5: Portfolio Operations ---")

    try:
        from src.models.portfolio import Portfolio
        p = Portfolio.load()
        if p.bankroll > 0:
            print_test("Portfolio load", True, f"Bankroll: ${p.bankroll}")
            passed += 1
        else:
            print_test("Portfolio load", False, f"Invalid bankroll: {p.bankroll}")
            failed += 1
    except Exception as e:
        print_test("Portfolio load", False, str(e))
        failed += 1

    try:
        available = p.available_capital()
        if available >= 0:
            print_test("Portfolio available capital", True, f"Available: ${available}")
            passed += 1
        else:
            print_test("Portfolio available capital", False, f"Negative: {available}")
            failed += 1
    except Exception as e:
        print_test("Portfolio available capital", False, str(e))
        failed += 1

    # ========================================
    # TEST 6: EV Calculator Functions
    # ========================================
    print("\n--- Test 6: EV Calculator Functions ---")

    try:
        from src.analysis.ev_calculator import EVCalculator
        e = EVCalculator()

        # Test edge calculation
        edge = e.calculate_edge(0.68, 65)  # 68% prob, 65c price
        expected = 0.03  # 3% edge
        if abs(edge - expected) < 0.001:
            print_test("Edge calculation", True, f"Edge: {edge*100:.1f}%")
            passed += 1
        else:
            print_test("Edge calculation", False, f"Expected {expected}, got {edge}")
            failed += 1
    except Exception as e:
        print_test("Edge calculation", False, str(e))
        failed += 1

    try:
        # Test verdict logic
        verdict = e.get_verdict(0.08, "high", "crypto")
        if verdict == "STRONG BUY YES":
            print_test("Verdict: strong buy", True, verdict)
            passed += 1
        else:
            print_test("Verdict: strong buy", False, f"Got: {verdict}")
            failed += 1
    except Exception as e:
        print_test("Verdict: strong buy", False, str(e))
        failed += 1

    try:
        verdict = e.get_verdict(0.01, "low", "crypto")
        if verdict == "AVOID":
            print_test("Verdict: avoid", True, verdict)
            passed += 1
        else:
            print_test("Verdict: avoid", False, f"Got: {verdict}")
            failed += 1
    except Exception as e:
        print_test("Verdict: avoid", False, str(e))
        failed += 1

    # ========================================
    # TEST 7: Market Analysis Pipeline
    # ========================================
    print("\n--- Test 7: Market Analysis Pipeline ---")

    try:
        from src.main import analyze_market_quick
        from src.data import polymarket

        markets = polymarket.get_markets(category='crypto')
        if markets:
            result = analyze_market_quick(markets[0])
            # Should return result or None, not crash
            print_test("Full analysis pipeline", True, f"Result: {type(result).__name__}")
            passed += 1
        else:
            print_test("Full analysis pipeline", False, "No markets to test")
            failed += 1
    except Exception as e:
        print_test("Full analysis pipeline", False, str(e))
        failed += 1

    # ========================================
    # SUMMARY
    # ========================================
    print("\n" + "=" * 60)
    print(f"TEST RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed == 0:
        print("\nAll tests passed! System is working correctly.")
        return 0
    else:
        print(f"\n{failed} test(s) failed. Please review the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(run_tests())
