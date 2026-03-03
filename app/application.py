from __future__ import annotations

import uuid
from typing import Literal

import customtkinter as ctk

from app.components.header_bar import HeaderBar
from app.components.sidebar import Sidebar
from app.constants import (
    APP_NAME, BG_BASE, CTK_COLOR_THEME, CTK_THEME, POLL_INTERVAL_MS,
    WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_MIN_W, WINDOW_MIN_H,
)
from app.database.repository import Repository
from app.pages.dashboard_page import DashboardPage
from app.pages.portfolio_page import PortfolioPage
from app.pages.predictor_page import PredictorPage
from app.services.market_data import MarketDataService
from app.services.portfolio_service import PortfolioService
from app.services.price_cache import PriceCache
from app.utils.animator import Animator
from app.workers.data_worker import DataWorker, WorkerTask


class Application(ctk.CTk):
    """Root window. Owns all services and orchestrates page navigation."""

    def __init__(self, db_path: str) -> None:
        # DPI scaling must be set before the window is created
        import os as _os
        UI_SCALE = float(_os.environ.get("STOCK_TRACKER_UI_SCALE", "1.5"))
        ctk.set_widget_scaling(UI_SCALE)
        ctk.set_window_scaling(UI_SCALE)
        ctk.set_appearance_mode(CTK_THEME)
        ctk.set_default_color_theme(CTK_COLOR_THEME)
        super().__init__()

        self.title(APP_NAME)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(WINDOW_MIN_W, WINDOW_MIN_H)
        self.configure(fg_color=BG_BASE)

        # --- Services ---
        self._repository = Repository(db_path)
        self._price_cache = PriceCache(self._repository)
        self._market_data = MarketDataService()
        self._portfolio_service = PortfolioService()
        self._worker = DataWorker(self._market_data, self._price_cache)

        # --- Layout ---
        self.grid_rowconfigure(0, weight=0)   # header row (fixed)
        self.grid_rowconfigure(1, weight=1)   # content row (expands)
        self.grid_columnconfigure(1, weight=1)

        # Header bar spans both columns
        self._header = HeaderBar(self)
        self._header.grid(row=0, column=0, columnspan=2, sticky="ew")

        # Sidebar in row 1
        self._sidebar = Sidebar(self, on_navigate=self.show_page)
        self._sidebar.grid(row=1, column=0, sticky="nsw")

        # Content frame in row 1
        self._content = ctk.CTkFrame(self, corner_radius=0, fg_color=BG_BASE)
        self._content.grid(row=1, column=1, sticky="nsew")
        self._content.grid_rowconfigure(0, weight=1)
        self._content.grid_columnconfigure(0, weight=1)

        # --- Pages ---
        self._portfolio_page = PortfolioPage(
            self._content,
            repository=self._repository,
            portfolio_service=self._portfolio_service,
            price_cache=self._price_cache,
        )
        self._portfolio_page.grid(row=0, column=0, sticky="nsew")

        self._dashboard_page = DashboardPage(
            self._content,
            repository=self._repository,
            portfolio_service=self._portfolio_service,
            price_cache=self._price_cache,
        )
        self._dashboard_page.grid(row=0, column=0, sticky="nsew")

        self._predictor_page = PredictorPage(self._content)
        self._predictor_page.grid(row=0, column=0, sticky="nsew")

        # --- Initial state ---
        self._animator = Animator()
        self._current_page: str = ""
        self.show_page("portfolio")
        self._auto_fetch_on_startup()

        # --- Start polling loop ---
        self.after(POLL_INTERVAL_MS, self._poll_worker_results)

        # Shutdown cleanly
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---- Navigation --------------------------------------------------

    def show_page(self, page_name: Literal["portfolio", "dashboard", "predictor"]) -> None:
        pages = {
            "portfolio": self._portfolio_page,
            "dashboard": self._dashboard_page,
            "predictor": self._predictor_page,
        }

        # Sidebar always updates immediately
        self._sidebar.set_active(page_name)

        # If same page, just refresh
        if page_name == self._current_page:
            if page_name == "portfolio":
                self._portfolio_page.refresh_table()
            elif page_name == "dashboard":
                self._dashboard_page.refresh_dashboard()
            return

        old_page = pages.get(self._current_page)
        new_page = pages[page_name]
        self._current_page = page_name

        if old_page is not None:
            self._animator.fade_transition(old_page, new_page)
        else:
            # First load — no old page
            for name, page in pages.items():
                if name == page_name:
                    page.grid()
                    page.lift()
                else:
                    page.grid_remove()

        # Refresh the page when switching to it
        if page_name == "portfolio":
            self._portfolio_page.refresh_table()
        elif page_name == "dashboard":
            self._dashboard_page.refresh_dashboard()

    # ---- Worker interaction ------------------------------------------

    def request_price_refresh(self, symbols: list[str] | None = None) -> None:
        """Request a batch price fetch. If symbols is None, fetch all holdings."""
        if symbols is None:
            holdings = self._repository.get_all_holdings()
            symbols = [h["symbol"] for h in holdings]
        if not symbols:
            return
        task = WorkerTask(
            task_id=str(uuid.uuid4()),
            task_type="fetch_batch",
            args={"symbols": symbols},
        )
        self._worker.submit(task)

    def request_ticker_validation(self, symbol: str, task_id: str) -> None:
        task = WorkerTask(
            task_id=task_id,
            task_type="validate_ticker",
            args={"symbol": symbol},
        )
        self._worker.submit(task)

    def _poll_worker_results(self) -> None:
        results = self._worker.poll_results()
        for result in results:
            if result.task_type == "validate_ticker":
                # Route to portfolio page
                if result.success and isinstance(result.data, dict):
                    self._portfolio_page.handle_validation_result(
                        result.task_id,
                        result.data["symbol"],
                        result.data["valid"],
                    )
                else:
                    # validation itself threw an error — treat as invalid
                    sym = result.data.get("symbol", "") if isinstance(result.data, dict) else ""
                    self._portfolio_page.handle_validation_result(
                        result.task_id,
                        sym,
                        False,
                    )
            else:
                # Price data — notify both pages
                self._portfolio_page.on_data_received(result)
                self._dashboard_page.on_data_received(result)

        self.after(POLL_INTERVAL_MS, self._poll_worker_results)

    def _auto_fetch_on_startup(self) -> None:
        """Trigger a background price fetch for all holdings on startup."""
        holdings = self._repository.get_all_holdings()
        stale = [
            h["symbol"]
            for h in holdings
            if not self._price_cache.is_fresh(h["symbol"])
        ]
        if stale:
            self.request_price_refresh(stale)

    # ---- Lifecycle ---------------------------------------------------

    def _on_close(self) -> None:
        self._worker.shutdown()
        self.destroy()
