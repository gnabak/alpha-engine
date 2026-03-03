from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from app.services.market_data import PriceEntry


@dataclass
class HoldingSnapshot:
    holding_id: int
    symbol: str
    quantity: float
    last_close: float
    prev_close: float
    month_open: float
    currency: str
    current_value: float
    daily_pnl: float
    daily_pct: float
    monthly_pct: float
    monthly_pnl: float
    allocation_pct: float = 0.0
    has_price: bool = True
    # Purchase info (optional — only present when user supplied it)
    purchase_price: Optional[float] = None
    purchase_date: Optional[str] = None
    cost_basis: Optional[float] = None       # purchase_price * quantity
    unrealized_pnl: Optional[float] = None  # (last_close - purchase_price) * qty
    unrealized_pct: Optional[float] = None  # (last_close / purchase_price - 1) * 100


@dataclass
class PortfolioSummary:
    total_value: float
    total_daily_pnl: float
    total_daily_pct: float
    total_monthly_pnl: float
    total_monthly_pct: float
    snapshots: list[HoldingSnapshot] = field(default_factory=list)


class PortfolioService:
    """Pure calculation logic — no I/O, no tkinter."""

    def compute_snapshot(
        self,
        holdings: list[dict],
        prices: dict[str, PriceEntry],
    ) -> PortfolioSummary:
        snapshots: list[HoldingSnapshot] = []

        for h in holdings:
            sym = h["symbol"].upper()
            qty = float(h["quantity"])
            holding_id = int(h["id"])
            raw_pp = h.get("purchase_price")
            purchase_price = float(raw_pp) if raw_pp is not None else None
            purchase_date = h.get("purchase_date")

            entry = prices.get(sym)

            if entry is None:
                snapshots.append(HoldingSnapshot(
                    holding_id=holding_id, symbol=sym, quantity=qty,
                    last_close=0.0, prev_close=0.0, month_open=0.0, currency="USD",
                    current_value=0.0, daily_pnl=0.0, daily_pct=0.0,
                    monthly_pct=0.0, monthly_pnl=0.0,
                    has_price=False,
                    purchase_price=purchase_price, purchase_date=purchase_date,
                ))
                continue

            current_value = entry.last_close * qty
            daily_pnl = (entry.last_close - entry.prev_close) * qty
            daily_pct = (
                (entry.last_close - entry.prev_close) / entry.prev_close * 100
                if entry.prev_close > 0 else 0.0
            )
            monthly_pnl = (entry.last_close - entry.month_open) * qty
            monthly_pct = (
                (entry.last_close - entry.month_open) / entry.month_open * 100
                if entry.month_open > 0 else 0.0
            )

            cost_basis = unrealized_pnl = unrealized_pct = None
            if purchase_price and purchase_price > 0:
                cost_basis     = purchase_price * qty
                unrealized_pnl = (entry.last_close - purchase_price) * qty
                unrealized_pct = (entry.last_close / purchase_price - 1) * 100

            snapshots.append(HoldingSnapshot(
                holding_id=holding_id, symbol=sym, quantity=qty,
                last_close=entry.last_close, prev_close=entry.prev_close,
                month_open=entry.month_open, currency=entry.currency,
                current_value=current_value,
                daily_pnl=daily_pnl, daily_pct=daily_pct,
                monthly_pct=monthly_pct, monthly_pnl=monthly_pnl,
                has_price=True,
                purchase_price=purchase_price, purchase_date=purchase_date,
                cost_basis=cost_basis,
                unrealized_pnl=unrealized_pnl, unrealized_pct=unrealized_pct,
            ))

        priced = [s for s in snapshots if s.has_price]
        total_value      = sum(s.current_value for s in priced)
        total_daily_pnl  = sum(s.daily_pnl for s in priced)
        total_monthly_pnl = sum(s.monthly_pnl for s in priced)

        prev_total = sum(s.prev_close * s.quantity for s in priced)
        total_daily_pct = (total_daily_pnl / prev_total * 100) if prev_total > 0 else 0.0

        month_prev = sum(s.month_open * s.quantity for s in priced)
        total_monthly_pct = (total_monthly_pnl / month_prev * 100) if month_prev > 0 else 0.0

        for s in snapshots:
            s.allocation_pct = (s.current_value / total_value * 100) if total_value > 0 else 0.0

        return PortfolioSummary(
            total_value=total_value,
            total_daily_pnl=total_daily_pnl,
            total_daily_pct=total_daily_pct,
            total_monthly_pnl=total_monthly_pnl,
            total_monthly_pct=total_monthly_pct,
            snapshots=snapshots,
        )

    def get_allocation_data(self, summary: PortfolioSummary) -> tuple[list[str], list[float]]:
        priced = [s for s in summary.snapshots if s.has_price and s.current_value > 0]
        # Aggregate multiple lots of the same symbol into one slice
        symbol_values: dict[str, float] = {}
        for s in priced:
            symbol_values[s.symbol] = symbol_values.get(s.symbol, 0.0) + s.current_value
        return list(symbol_values.keys()), list(symbol_values.values())

    def get_monthly_performance_data(self, summary: PortfolioSummary) -> tuple[list[str], list[float]]:
        priced = [s for s in summary.snapshots if s.has_price]
        # One bar per symbol (monthly_pct is the same across lots of the same symbol)
        seen: set[str] = set()
        symbols: list[str] = []
        values: list[float] = []
        for s in priced:
            if s.symbol not in seen:
                seen.add(s.symbol)
                symbols.append(s.symbol)
                values.append(s.monthly_pct)
        return symbols, values
