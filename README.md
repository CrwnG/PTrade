# Polymarket Trader

Find profitable betting opportunities on Polymarket prediction markets.

## Quick Start (Windows)

1. **Install Python** from https://python.org (if you don't have it)
2. **Download** this folder to your computer
3. **Open a terminal** in this folder and run:
   ```
   pip install -r requirements.txt
   ```
4. **Double-click `run.bat`** to start!

## How to Use

```
==================================================
        POLYMARKET TRADER
    Find Profitable Betting Opportunities
==================================================

  What would you like to do?

  1. Find good bets (scans all markets)
  2. View my money
  3. Exit

  Type 1, 2, or 3 and press Enter:
```

### Option 1: Find Good Bets
Scans Polymarket for opportunities where you have a mathematical advantage.

Example output:
```
  FOUND 2 GOOD BETS!

  1. Will Bitcoin close above $100,000?
     Bet YES | Advantage: 12% | Expected profit: $8.50

  2. Will the Bills win the AFC Championship?
     Bet NO | Advantage: 8% | Expected profit: $5.20
```

### Option 2: View My Money
Shows your bankroll and any current bets.

```
  YOUR MONEY
  ----------

  Total money: $800
  Money in bets: $0
  Available to bet: $800

  You have no current bets.
```

## What This Tool Does

- Fetches live market data from Polymarket
- Calculates real probabilities using math and market data
- Finds bets where market price ≠ true probability
- Tells you which side to bet (YES or NO)
- Calculates how much to bet and expected profit

## Settings

Default settings in `src/config.py`:
- Starting bankroll: $800
- Monthly profit goal: $200-$300
- Maximum single bet: 15% of bankroll

## Requirements

- Python 3.8+
- Internet connection
- Windows (or use `python run.py` on Mac/Linux)

## Disclaimer

This is for educational purposes. Betting involves risk. Never bet more than you can afford to lose.
