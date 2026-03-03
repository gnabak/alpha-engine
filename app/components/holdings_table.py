# app/components/holdings_table.py
"""Scrollable holdings table with alternating rows, hover highlight, pill buttons."""
from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from app.constants import (
    BG_BASE, BG_SURFACE, BG_ELEVATED, BG_BORDER,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    ACCENT_BLUE, ACCENT_GREEN, ACCENT_RED,
    FONT_SM, FONT_BASE,
)
from app.services.portfolio_service import HoldingSnapshot
from app.utils.formatting import format_currency, format_pct, format_pnl, format_quantity

# Columns: (header, min-width, anchor)
_COLUMNS = [
    ("Symbol",    80,  "w"),
    ("Qty",       65,  "e"),
    ("Avg Cost",  90,  "e"),
    ("Last",      90,  "e"),
    ("Value",    110,  "e"),
    ("Day P&L",  110,  "e"),
    ("Unreal.",  110,  "e"),
    ("Mo %",      80,  "e"),
    ("",         140,  "center"),   # actions column
]


class HoldingsTable(ctk.CTkFrame):
    """Scrollable holdings table with alternating rows and pill-shaped action buttons."""

    def __init__(
        self,
        master,
        on_edit:   Callable[[int], None],
        on_remove: Callable[[int], None],
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color=BG_BASE, corner_radius=0, **kwargs)
        self._on_edit   = on_edit
        self._on_remove = on_remove
        self._data_rows: list[list] = []
        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Fixed header row
        header = ctk.CTkFrame(self, fg_color=BG_BASE, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        self._build_header(header)

        # Blue accent separator
        sep = ctk.CTkFrame(self, height=1, fg_color=ACCENT_BLUE, corner_radius=0)
        sep.grid(row=1, column=0, sticky="ew")

        # Scrollable body
        self._scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=BG_BASE,
            corner_radius=0,
            scrollbar_button_color=BG_ELEVATED,
            scrollbar_button_hover_color=ACCENT_BLUE,
            label_text="",
        )
        self._scroll.grid(row=2, column=0, sticky="nsew")
        self._scroll.grid_columnconfigure(0, weight=1)

    def _build_header(self, parent: ctk.CTkFrame) -> None:
        for col, (label, width, anchor) in enumerate(_COLUMNS):
            parent.grid_columnconfigure(col, minsize=width)
            ctk.CTkLabel(
                parent,
                text=label.upper(),
                font=ctk.CTkFont(size=FONT_SM),
                text_color=TEXT_SECONDARY,
                anchor=anchor,
                width=width,
            ).grid(row=0, column=col, padx=(6, 6), pady=(10, 10), sticky="ew")

    # ── Data ──────────────────────────────────────────────────────────────────

    def refresh(self, snapshots: list[HoldingSnapshot]) -> None:
        """Clear and repopulate the table with holding snapshots."""
        for row_widgets in self._data_rows:
            for w in row_widgets:
                w.destroy()
        self._data_rows.clear()

        if not snapshots:
            placeholder = ctk.CTkLabel(
                self._scroll,
                text="No holdings yet. Click '+ Add Holding' to get started.",
                text_color=TEXT_MUTED,
                font=ctk.CTkFont(size=FONT_BASE),
            )
            placeholder.grid(row=0, column=0, columnspan=len(_COLUMNS), pady=40)
            self._data_rows.append([placeholder])
            return

        for idx, snap in enumerate(snapshots):
            self._data_rows.append(self._render_row(idx, snap))

    def _render_row(self, idx: int, snap: HoldingSnapshot) -> list:
        bg = BG_SURFACE if idx % 2 == 0 else BG_BASE

        row = ctk.CTkFrame(self._scroll, fg_color=bg, corner_radius=0)
        row.grid(row=idx, column=0, sticky="ew")

        for col, (_, width, _anchor) in enumerate(_COLUMNS):
            row.grid_columnconfigure(col, minsize=width)

        # Hover bindings
        row.bind("<Enter>", lambda e, r=row: r.configure(fg_color=BG_ELEVATED))
        row.bind("<Leave>", lambda e, r=row, b=bg: r.configure(fg_color=b))

        def _lbl(col_idx: int, text: str, color: str = TEXT_PRIMARY, mono: bool = False) -> ctk.CTkLabel:
            anchor = _COLUMNS[col_idx][2]
            width  = _COLUMNS[col_idx][1]
            font   = ctk.CTkFont(
                family="Courier New" if mono else "default",
                size=FONT_SM,
            )
            w = ctk.CTkLabel(
                row, text=text, font=font, text_color=color,
                anchor=anchor, width=width,
            )
            w.grid(row=0, column=col_idx, padx=(6, 6), pady=(8, 8), sticky="ew")
            # Propagate hover to parent row
            w.bind("<Enter>", lambda e, r=row: r.configure(fg_color=BG_ELEVATED))
            w.bind("<Leave>", lambda e, r=row, b=bg: r.configure(fg_color=b))
            return w

        def _pl_color(val: float | None) -> str:
            if val is None or val == 0:
                return TEXT_MUTED
            return ACCENT_GREEN if val > 0 else ACCENT_RED

        # Resolve display values
        if snap.has_price:
            last_txt    = format_currency(snap.last_close, snap.currency)
            value_txt   = format_currency(snap.current_value, snap.currency)
            daily_txt   = format_pnl(snap.daily_pnl, snap.currency)
            monthly_txt = format_pct(snap.monthly_pct)
        else:
            last_txt = value_txt = daily_txt = monthly_txt = "..."

        if snap.purchase_price is not None:
            cost_txt    = format_currency(snap.purchase_price, snap.currency if snap.has_price else "USD")
            unreal_txt  = (format_pnl(snap.unrealized_pnl, snap.currency) if snap.has_price and snap.unrealized_pnl is not None else "...")
            unreal_color = _pl_color(snap.unrealized_pnl if snap.has_price else None)
        else:
            cost_txt   = "—"
            unreal_txt = "—"
            unreal_color = TEXT_MUTED

        daily_color   = _pl_color(snap.daily_pnl   if snap.has_price else None)
        monthly_color = _pl_color(snap.monthly_pct if snap.has_price else None)

        widgets: list = [
            _lbl(0, snap.symbol,                   "white"),
            _lbl(1, format_quantity(snap.quantity), TEXT_PRIMARY, mono=True),
            _lbl(2, cost_txt,                       TEXT_SECONDARY, mono=True),
            _lbl(3, last_txt,                       TEXT_SECONDARY, mono=True),
            _lbl(4, value_txt,                      TEXT_PRIMARY,   mono=True),
            _lbl(5, daily_txt,                      daily_color,    mono=True),
            _lbl(6, unreal_txt,                     unreal_color,   mono=True),
            _lbl(7, monthly_txt,                    monthly_color,  mono=True),
        ]

        # Action buttons frame (pill-shaped buttons)
        btn_frame = ctk.CTkFrame(row, fg_color="transparent", corner_radius=0)
        btn_frame.grid(row=0, column=8, padx=(6, 6), pady=(5, 5), sticky="e")
        btn_frame.bind("<Enter>", lambda e, r=row: r.configure(fg_color=BG_ELEVATED))
        btn_frame.bind("<Leave>", lambda e, r=row, b=bg: r.configure(fg_color=b))

        ctk.CTkButton(
            btn_frame, text="Edit",
            width=56, height=26, corner_radius=13,
            fg_color=ACCENT_BLUE, hover_color="#2563EB", text_color="white",
            font=ctk.CTkFont(size=FONT_SM),
            command=lambda hid=snap.holding_id: self._on_edit(hid),
        ).grid(row=0, column=0, padx=(0, 6))

        ctk.CTkButton(
            btn_frame, text="Remove",
            width=68, height=26, corner_radius=13,
            fg_color=ACCENT_RED, hover_color="#DC2626", text_color="white",
            font=ctk.CTkFont(size=FONT_SM),
            command=lambda hid=snap.holding_id: self._on_remove(hid),
        ).grid(row=0, column=1)

        widgets.append(btn_frame)
        return widgets
