from __future__ import annotations

import uuid

import customtkinter as ctk

from app.components.dialogs import AddHoldingDialog, ConfirmDialog, EditQuantityDialog
from app.components.holdings_table import HoldingsTable
from app.constants import BG_BASE, FONT_LG, FONT_SM, TEXT_MUTED, ACCENT_BLUE, ACCENT_RED
from app.database.repository import Repository
from app.services.portfolio_service import PortfolioService
from app.services.price_cache import PriceCache
from app.workers.data_worker import WorkerResult


class PortfolioPage(ctk.CTkFrame):
    """Page 1: manage holdings (add / edit / remove) + live price table."""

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
        self._pending_validate_id: str | None = None
        self._pending_symbol: str | None = None
        self._pending_quantity: float | None = None
        self._pending_purchase_price: float | None = None
        self._pending_purchase_date: str | None = None
        self._build()

    def _build(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # --- Toolbar ---
        toolbar = ctk.CTkFrame(self, fg_color=BG_BASE)
        toolbar.grid(row=0, column=0, padx=20, pady=(16, 8), sticky="ew")
        toolbar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            toolbar,
            text="HOLDINGS",
            font=ctk.CTkFont(size=FONT_SM),
            text_color=TEXT_MUTED,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._status_label = ctk.CTkLabel(
            toolbar,
            text="",
            font=ctk.CTkFont(size=FONT_SM),
            text_color=TEXT_MUTED,
        )
        self._status_label.grid(row=0, column=1, padx=16, sticky="w")

        self._add_btn = ctk.CTkButton(
            toolbar,
            text="+ Add Holding",
            width=140,
            height=34,
            fg_color=ACCENT_BLUE,
            hover_color="#2563EB",
            corner_radius=8,
            command=self._on_add_holding,
        )
        self._add_btn.grid(row=0, column=2, sticky="e")

        # --- Holdings Table ---
        self._table = HoldingsTable(
            self,
            on_edit=self._on_edit_holding,
            on_remove=self._on_remove_holding,
        )
        self._table.grid(row=1, column=0, padx=20, pady=(0, 16), sticky="nsew")

    # ---- Public API --------------------------------------------------

    def refresh_table(self) -> None:
        """Reload holdings from DB and repaint the table."""
        holdings = self._repo.get_all_holdings()
        prices = self._cache.get_all_fresh()
        summary = self._service.compute_snapshot(holdings, prices)
        self._table.refresh(summary.snapshots)
        self._update_status(holdings)

    def on_data_received(self, result: WorkerResult) -> None:
        """Called by Application when worker delivers price data."""
        if result.task_type == "fetch_batch" and isinstance(result.data, dict):
            errors = {s: e for s, e in result.data.items() if isinstance(e, Exception)}
            if errors and len(errors) == len(result.data):
                first = next(iter(errors.values()))
                self._set_status(f"Price fetch failed: {first}", ACCENT_RED)
        self.refresh_table()

    # ---- Handlers ----------------------------------------------------

    def _on_add_holding(self) -> None:
        dialog = AddHoldingDialog(self)
        result = dialog.show()
        if result is None:
            return

        symbol, quantity, purchase_price, purchase_date = result

        # Start ticker validation in background
        self._pending_validate_id = str(uuid.uuid4())
        self._pending_symbol = symbol
        self._pending_quantity = quantity
        self._pending_purchase_price = purchase_price
        self._pending_purchase_date = purchase_date
        self._set_status(f"Validating {symbol}...", TEXT_MUTED)
        self._add_btn.configure(state="disabled")

        # Ask the application to validate the ticker
        self.winfo_toplevel().request_ticker_validation(symbol, self._pending_validate_id)

    def handle_validation_result(self, task_id: str, symbol: str, valid: bool) -> None:
        """Callback from Application after ticker validation completes."""
        if task_id != self._pending_validate_id:
            return  # stale result

        self._add_btn.configure(state="normal")
        self._pending_validate_id = None

        if not valid:
            self._set_status(f"'{symbol}' was not found on Yahoo Finance.", ACCENT_RED)
            return

        self._repo.add_holding(
            self._pending_symbol,
            self._pending_quantity,
            self._pending_purchase_price,
            self._pending_purchase_date,
        )
        self._set_status("", TEXT_MUTED)
        self.refresh_table()
        # Fetch price for the new holding
        self.winfo_toplevel().request_price_refresh([self._pending_symbol])

    def _on_edit_holding(self, holding_id: int) -> None:
        holding = self._repo.get_holding_by_id(holding_id)
        if not holding:
            return
        dialog = EditQuantityDialog(self)
        new_qty = dialog.show(holding["symbol"], holding["quantity"])
        if new_qty is None:
            return
        self._repo.update_holding_quantity_by_id(holding_id, new_qty)
        self.refresh_table()

    def _on_remove_holding(self, holding_id: int) -> None:
        holding = self._repo.get_holding_by_id(holding_id)
        if not holding:
            return
        dialog = ConfirmDialog(self)
        confirmed = dialog.show(
            "Remove Holding",
            f"Remove this {holding['symbol']} lot from your portfolio? This cannot be undone.",
        )
        if confirmed:
            self._repo.remove_holding_by_id(holding_id)
            self.refresh_table()

    # ---- Helpers -----------------------------------------------------

    def _update_status(self, holdings: list[dict]) -> None:
        if not holdings:
            self._set_status("Add your first holding to get started.", TEXT_MUTED)
        else:
            loading = [h for h in holdings if not self._cache.is_fresh(h["symbol"])]
            if loading:
                self._set_status(f"Loading prices... ({len(loading)} pending)", TEXT_MUTED)
            else:
                self._set_status(f"{len(holdings)} holding{'s' if len(holdings) != 1 else ''}", TEXT_MUTED)

    def _set_status(self, text: str, color: str) -> None:
        self._status_label.configure(text=text, text_color=color)
