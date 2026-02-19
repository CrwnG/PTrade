"""
Portfolio tracking and management
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Dict
from pathlib import Path
import json

@dataclass
class Position:
    """Open trading position"""
    market_id: str
    question: str
    side: str  # "YES" or "NO"
    entry_price: float
    shares: int
    cost_basis: float
    entry_date: datetime
    current_price: float = 0.0

    @property
    def current_value(self) -> float:
        """Current market value of position"""
        return self.shares * self.current_price

    @property
    def unrealized_pnl(self) -> float:
        """Unrealized profit/loss"""
        return self.current_value - self.cost_basis

    @property
    def unrealized_pnl_pct(self) -> float:
        """Unrealized P&L as percentage"""
        if self.cost_basis > 0:
            return (self.unrealized_pnl / self.cost_basis) * 100
        return 0.0

@dataclass
class ClosedTrade:
    """Completed trade"""
    market_id: str
    question: str
    side: str
    entry_price: float
    exit_price: float
    shares: int
    cost_basis: float
    profit: float
    return_pct: float
    outcome: str  # "win" or "loss"
    entry_date: datetime
    exit_date: datetime

@dataclass
class Portfolio:
    """Portfolio management"""
    bankroll: float = 800.0
    positions: List[Position] = field(default_factory=list)
    closed_trades: List[ClosedTrade] = field(default_factory=list)

    def total_deployed(self) -> float:
        """Total capital currently deployed"""
        return sum(p.cost_basis for p in self.positions)

    def available_capital(self) -> float:
        """Capital available for new trades"""
        return self.bankroll - self.total_deployed()

    def total_unrealized_pnl(self) -> float:
        """Total unrealized P&L across all positions"""
        return sum(p.unrealized_pnl for p in self.positions)

    def monthly_pnl(self, year: int, month: int) -> float:
        """Calculate P&L for specific month"""
        monthly_trades = [
            t for t in self.closed_trades
            if t.exit_date.year == year and t.exit_date.month == month
        ]
        return sum(t.profit for t in monthly_trades)

    def win_rate(self) -> float:
        """Calculate win rate from closed trades"""
        if not self.closed_trades:
            return 0.0
        wins = sum(1 for t in self.closed_trades if t.outcome == "win")
        return wins / len(self.closed_trades)

    def get_monthly_summary(self) -> Dict:
        """Get summary of current month performance"""
        now = datetime.now()
        monthly_trades = [
            t for t in self.closed_trades
            if t.exit_date.year == now.year and t.exit_date.month == now.month
        ]

        if not monthly_trades:
            return {
                'trades': 0,
                'wins': 0,
                'losses': 0,
                'win_rate': 0.0,
                'pnl': 0.0,
                'roi': 0.0,
                'progress_to_goal': 0.0
            }

        wins = sum(1 for t in monthly_trades if t.outcome == "win")
        pnl = sum(t.profit for t in monthly_trades)

        return {
            'trades': len(monthly_trades),
            'wins': wins,
            'losses': len(monthly_trades) - wins,
            'win_rate': wins / len(monthly_trades),
            'pnl': pnl,
            'roi': (pnl / self.bankroll) if self.bankroll > 0 else 0,
            'progress_to_goal': (pnl / 250) * 100  # Progress toward $200-$300 midpoint
        }

    def add_position(self, market_id: str, question: str, side: str,
                     entry_price: float, position_size: float) -> Position:
        """Open a new position"""
        shares = int(position_size / entry_price)
        cost_basis = shares * entry_price

        position = Position(
            market_id=market_id,
            question=question,
            side=side,
            entry_price=entry_price,
            shares=shares,
            cost_basis=cost_basis,
            entry_date=datetime.now(),
            current_price=entry_price
        )

        self.positions.append(position)
        return position

    def close_position(self, market_id: str, exit_price: float) -> ClosedTrade:
        """Close a position"""
        # Find and remove position
        position = next((p for p in self.positions if p.market_id == market_id), None)
        if not position:
            raise ValueError(f"Position {market_id} not found")

        self.positions.remove(position)

        # Calculate profit
        exit_value = position.shares * exit_price
        profit = exit_value - position.cost_basis
        return_pct = (profit / position.cost_basis) * 100 if position.cost_basis > 0 else 0
        outcome = "win" if profit > 0 else "loss"

        # Create closed trade record
        closed_trade = ClosedTrade(
            market_id=position.market_id,
            question=position.question,
            side=position.side,
            entry_price=position.entry_price,
            exit_price=exit_price,
            shares=position.shares,
            cost_basis=position.cost_basis,
            profit=profit,
            return_pct=return_pct,
            outcome=outcome,
            entry_date=position.entry_date,
            exit_date=datetime.now()
        )

        self.closed_trades.append(closed_trade)

        # Update bankroll
        self.bankroll += profit

        return closed_trade

    def update_position_price(self, market_id: str, current_price: float):
        """Update current price for a position"""
        position = next((p for p in self.positions if p.market_id == market_id), None)
        if position:
            position.current_price = current_price

    @staticmethod
    def load(file_path: str = None) -> 'Portfolio':
        """Load portfolio from JSON file"""
        if file_path is None:
            file_path = Path(__file__).parent.parent.parent / 'data' / 'trades.json'
        else:
            file_path = Path(file_path)

        if not file_path.exists():
            return Portfolio()

        with open(file_path, 'r') as f:
            data = json.load(f)

        portfolio = Portfolio(bankroll=data.get('bankroll', 800.0))

        # Load positions
        for pos_data in data.get('positions', []):
            pos_data['entry_date'] = datetime.fromisoformat(pos_data['entry_date'])
            portfolio.positions.append(Position(**pos_data))

        # Load closed trades
        for trade_data in data.get('closed_trades', []):
            trade_data['entry_date'] = datetime.fromisoformat(trade_data['entry_date'])
            trade_data['exit_date'] = datetime.fromisoformat(trade_data['exit_date'])
            portfolio.closed_trades.append(ClosedTrade(**trade_data))

        return portfolio

    def save(self, file_path: str = None):
        """Save portfolio to JSON file"""
        if file_path is None:
            file_path = Path(__file__).parent.parent.parent / 'data' / 'trades.json'
        else:
            file_path = Path(file_path)

        # Ensure directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert to dict
        data = {
            'bankroll': self.bankroll,
            'positions': [],
            'closed_trades': []
        }

        for pos in self.positions:
            pos_dict = asdict(pos)
            pos_dict['entry_date'] = pos.entry_date.isoformat()
            data['positions'].append(pos_dict)

        for trade in self.closed_trades:
            trade_dict = asdict(trade)
            trade_dict['entry_date'] = trade.entry_date.isoformat()
            trade_dict['exit_date'] = trade.exit_date.isoformat()
            data['closed_trades'].append(trade_dict)

        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
