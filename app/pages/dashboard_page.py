from __future__ import annotations

import customtkinter as ctk

from app.components.chart_frame import ChartFrame
from app.components.stat_card import StatCard
from app.constants import BG_BASE, FONT_SM, FONT_XS, TEXT_MUTED, ACCENT_BLUE, ACCENT_GREEN, ACCENT_PURPLE
from app.database.repository import Repository
from app.services.portfolio_service import PortfolioService, PortfolioSummary
from app.services.price_cache import PriceCache
from app.utils.formatting import format_currency, format_pct, format_pnl, time_ago
from app.workers.data_worker import WorkerResult


class DashboardPage(ctk.CTkFrame):
    """Page 2: portfolio summary cards + allocation and performance charts."""

    def __init__(
        self,
        master,
        repository: Repository,
        portfolio_service: PortfolioService,
        price_cache: PriceCache,
    ) -> None:
        super().__init__(master, corner_radius=0, fg_color=BG_BASE)
        self._repo = repository
        self._service = portfolio_service
        self._cache = price_cache
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure((0, 1, 2), weight=1)
        self.grid_rowconfigure(2, weight=1)

        # --- Page heading ---
        heading_frame = ctk.CTkFrame(self, fg_color=BG_BASE)
        heading_frame.grid(row=0, column=0, columnspan=3, padx=20, pady=(16, 8), sticky="ew")
        heading_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            heading_frame,
            text="DASHBOARD",
            font=ctk.CTkFont(size=FONT_XS),
            text_color=TEXT_MUTED,
        ).grid(row=0, column=0, sticky="w")

        self._last_updated_label = ctk.CTkLabel(
            heading_frame,
            text="",
            font=ctk.CTkFont(size=FONT_SM),
            text_color=TEXT_MUTED,
        )
        self._last_updated_label.grid(row=0, column=1, padx=16, sticky="w")

        self._refresh_btn = ctk.CTkButton(
            heading_frame,
            text="Refresh Prices",
            width=140,
            height=34,
            fg_color=ACCENT_BLUE,
            hover_color="#2563EB",
            corner_radius=8,
            command=self._on_refresh_clicked,
        )
        self._refresh_btn.grid(row=0, column=2, sticky="e")

        # --- Stat cards (row 1) ---
        self._total_card = StatCard(self, "Total Portfolio Value", accent=ACCENT_BLUE, hero=True)
        self._total_card.grid(row=1, column=0, padx=(20, 8), pady=(0, 12), sticky="ew")

        self._daily_card = StatCard(self, "Daily P&L", accent=ACCENT_GREEN)
        self._daily_card.grid(row=1, column=1, padx=8, pady=(0, 12), sticky="ew")

        self._monthly_card = StatCard(self, "Monthly P&L", accent=ACCENT_PURPLE)
        self._monthly_card.grid(row=1, column=2, padx=(8, 20), pady=(0, 12), sticky="ew")

        # --- Charts (row 2) ---
        self._allocation_chart = ChartFrame(self, title="Allocation")
        self._allocation_chart.grid(
            row=2, column=0, columnspan=1, padx=(20, 8), pady=(0, 20), sticky="nsew"
        )

        self._performance_chart = ChartFrame(self, title="Monthly Performance")
        self._performance_chart.grid(
            row=2, column=1, columnspan=2, padx=(8, 20), pady=(0, 20), sticky="nsew"
        )

    # ---- Public API --------------------------------------------------

    def refresh_dashboard(self, summary: PortfolioSummary | None = None) -> None:
        """Recompute or accept an already-computed summary and repaint."""
        if summary is None:
            holdings = self._repo.get_all_holdings()
            prices = self._cache.get_all_fresh()
            summary = self._service.compute_snapshot(holdings, prices)

        self._update_stat_cards(summary)
        self._redraw_allocation_chart(summary)
        self._redraw_performance_chart(summary)
        self._update_last_updated()

    def on_data_received(self, result: WorkerResult) -> None:
        """Called by Application when worker delivers results."""
        self._refresh_btn.configure(state="normal", text="Refresh Prices")
        self.refresh_dashboard()

    # ---- Handlers ----------------------------------------------------

    def _on_refresh_clicked(self) -> None:
        holdings = self._repo.get_all_holdings()
        if not holdings:
            return
        symbols = list({h["symbol"] for h in holdings})
        self._cache.invalidate()
        self._refresh_btn.configure(state="disabled", text="Refreshing...")
        self.winfo_toplevel().request_price_refresh(symbols)

    # ---- Private helpers ---------------------------------------------

    def _update_stat_cards(self, summary: PortfolioSummary) -> None:
        # Determine dominant currency
        currency = self._dominant_currency()

        if summary.total_value > 0 or summary.snapshots:
            self._total_card.update(
                value=format_currency(summary.total_value, currency),
            )
            daily_positive = summary.total_daily_pnl >= 0
            self._daily_card.update(
                value=format_pnl(summary.total_daily_pnl, currency),
                delta=format_pct(summary.total_daily_pct),
                delta_positive=daily_positive,
            )
            monthly_positive = summary.total_monthly_pnl >= 0
            self._monthly_card.update(
                value=format_pnl(summary.total_monthly_pnl, currency),
                delta=format_pct(summary.total_monthly_pct),
                delta_positive=monthly_positive,
            )
        else:
            for card in (self._total_card, self._daily_card, self._monthly_card):
                card.update("—")

    def _redraw_allocation_chart(self, summary: PortfolioSummary) -> None:
        labels, values = self._service.get_allocation_data(summary)
        self._allocation_chart.draw_pie(labels, values)

    def _redraw_performance_chart(self, summary: PortfolioSummary) -> None:
        labels, values = self._service.get_monthly_performance_data(summary)
        self._performance_chart.draw_bar(labels, values)

    def _update_last_updated(self) -> None:
        fresh = self._cache.get_all_fresh()
        if fresh:
            latest_entry = max(fresh.values(), key=lambda e: e.fetched_at)
            self._last_updated_label.configure(
                text=f"Updated {time_ago(latest_entry.fetched_at)}"
            )
        else:
            self._last_updated_label.configure(text="")

    def _dominant_currency(self) -> str:
        """Return the most common currency across cached holdings."""
        fresh = self._cache.get_all_fresh()
        if not fresh:
            return "USD"
        from collections import Counter
        counts = Counter(e.currency for e in fresh.values())
        return counts.most_common(1)[0][0]
