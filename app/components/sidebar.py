# app/components/sidebar.py
"""Left navigation sidebar with icon+label nav items and active indicator."""
from __future__ import annotations
from typing import Callable

import customtkinter as ctk

from app.constants import (
    SIDEBAR_BG, BG_ELEVATED, SIDEBAR_LINE,
    TEXT_PRIMARY, TEXT_SECONDARY, FONT_BASE, SIDEBAR_WIDTH,
)


class Sidebar(ctk.CTkFrame):
    """Left nav rail with icon + label items and blue active indicator."""

    NAV_ITEMS = [
        ("portfolio",  "📊", "Portfolio"),
        ("dashboard",  "📈", "Dashboard"),
        ("predictor",  "🤖", "AI Predictor"),
    ]

    def __init__(self, master, on_navigate: Callable[[str], None], **kwargs):
        super().__init__(
            master,
            width=SIDEBAR_WIDTH,
            fg_color=SIDEBAR_BG,
            corner_radius=0,
            **kwargs,
        )
        self.grid_propagate(False)
        self._on_navigate = on_navigate
        self._active_page: str = "portfolio"
        self._item_frames: dict[str, ctk.CTkFrame] = {}
        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(len(self.NAV_ITEMS), weight=1)  # push items to top

        for idx, (page_id, icon, label) in enumerate(self.NAV_ITEMS):
            self._make_nav_item(idx, page_id, icon, label)

    def _make_nav_item(self, row: int, page_id: str, icon: str, label: str) -> None:
        # Outer container (full width, clickable area)
        container = ctk.CTkFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
        )
        container.grid(row=row, column=0, sticky="ew", padx=0, pady=(4, 0))
        container.grid_columnconfigure(2, weight=1)
        self._item_frames[page_id] = container

        # Left 3px indicator bar
        indicator = ctk.CTkFrame(
            container,
            width=3,
            fg_color="transparent",
            corner_radius=0,
        )
        indicator.grid(row=0, column=0, sticky="ns")
        indicator.grid_propagate(False)

        # Icon label
        icon_lbl = ctk.CTkLabel(
            container,
            text=icon,
            font=ctk.CTkFont(size=14),
            text_color=TEXT_SECONDARY,
        )
        icon_lbl.grid(row=0, column=1, padx=(10, 5), pady=(4, 4), sticky="w")

        # Text label
        text_lbl = ctk.CTkLabel(
            container,
            text=label,
            font=ctk.CTkFont(size=11),
            text_color=TEXT_SECONDARY,
        )
        text_lbl.grid(row=0, column=2, padx=(0, 12), pady=(4, 4), sticky="w")

        # Store references for state updates
        container._indicator = indicator
        container._icon_lbl  = icon_lbl
        container._text_lbl  = text_lbl

        # Bind clicks and hover on all child widgets
        for widget in (container, indicator, icon_lbl, text_lbl):
            widget.bind("<Button-1>", lambda _, pid=page_id: self._navigate(pid))
            widget.bind("<Enter>",    lambda _, c=container, pid=page_id: self._on_hover(c, pid))
            widget.bind("<Leave>",    lambda _, c=container, pid=page_id: self._on_leave(c, pid))

    # ── State ─────────────────────────────────────────────────────────────────

    def set_active(self, page_id: str) -> None:
        self._active_page = page_id
        for pid, container in self._item_frames.items():
            if pid == page_id:
                container.configure(fg_color=BG_ELEVATED)
                container._indicator.configure(fg_color=SIDEBAR_LINE)
                container._icon_lbl.configure(text_color=TEXT_PRIMARY)
                container._text_lbl.configure(text_color=TEXT_PRIMARY)
            else:
                container.configure(fg_color="transparent")
                container._indicator.configure(fg_color="transparent")
                container._icon_lbl.configure(text_color=TEXT_SECONDARY)
                container._text_lbl.configure(text_color=TEXT_SECONDARY)

    def _navigate(self, page_id: str) -> None:
        self.set_active(page_id)
        self._on_navigate(page_id)

    def _on_hover(self, container, page_id: str) -> None:
        if page_id != self._active_page:
            container.configure(fg_color=BG_ELEVATED)

    def _on_leave(self, container, page_id: str) -> None:
        if page_id != self._active_page:
            container.configure(fg_color="transparent")
