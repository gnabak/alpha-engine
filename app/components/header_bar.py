# app/components/header_bar.py
"""Top header bar: app name, market status badge, live clock."""
from __future__ import annotations

import datetime

import customtkinter as ctk

from app.constants import (
    HEADER_BG, ACCENT_BLUE, TEXT_SECONDARY,
    TEXT_MUTED, BG_BORDER, FONT_LG, FONT_SM, FONT_XS,
)


def _is_market_open() -> bool:
    """Return True if NYSE is currently open (Mon–Fri, 09:30–16:00 ET)."""
    import pytz
    et = pytz.timezone("America/New_York")
    now = datetime.datetime.now(et)
    if now.weekday() >= 5:          # Saturday=5, Sunday=6
        return False
    market_open  = now.replace(hour=9,  minute=30, second=0, microsecond=0)
    market_close = now.replace(hour=16, minute=0,  second=0, microsecond=0)
    return market_open <= now < market_close


class HeaderBar(ctk.CTkFrame):
    """52px top bar: logo | (spacer) | market status | clock."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            height=52,
            fg_color=HEADER_BG,
            corner_radius=0,
            **kwargs,
        )
        self.grid_propagate(False)
        self._build()
        self._tick()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)   # spacer column

        # Left: app name
        self._logo = ctk.CTkLabel(
            self,
            text="◆  Stock Tracker",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=ACCENT_BLUE,
        )
        self._logo.grid(row=0, column=0, padx=(20, 0), pady=0, sticky="w")

        # Right: market status badge
        self._status_frame = ctk.CTkFrame(
            self, fg_color="transparent", corner_radius=0
        )
        self._status_frame.grid(row=0, column=2, padx=(0, 16), pady=0, sticky="e")

        self._status_dot = ctk.CTkLabel(
            self._status_frame,
            text="●",
            font=ctk.CTkFont(size=FONT_XS),
            text_color=TEXT_MUTED,
        )
        self._status_dot.grid(row=0, column=0, padx=(0, 4))

        self._status_label = ctk.CTkLabel(
            self._status_frame,
            text="MARKET CLOSED",
            font=ctk.CTkFont(size=FONT_XS, weight="bold"),
            text_color=TEXT_MUTED,
        )
        self._status_label.grid(row=0, column=1, padx=(0, 16))

        # Right: clock
        self._clock = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(family="Courier New", size=FONT_SM),
            text_color=TEXT_SECONDARY,
        )
        self._clock.grid(row=0, column=3, padx=(0, 20), pady=0, sticky="e")

        # Bottom separator line (1px)
        self._sep = ctk.CTkFrame(self, height=1, fg_color=BG_BORDER, corner_radius=0)
        self._sep.grid(row=1, column=0, columnspan=4, sticky="ew")

    # ── Live updates ──────────────────────────────────────────────────────────

    def _tick(self) -> None:
        try:
            now = datetime.datetime.now()
            self._clock.configure(text=now.strftime("%H:%M:%S"))

            if _is_market_open():
                self._status_dot.configure(text_color="#00D68F")
                self._status_label.configure(text="MARKET OPEN", text_color="#00D68F")
            else:
                self._status_dot.configure(text_color=TEXT_MUTED)
                self._status_label.configure(text="MARKET CLOSED", text_color=TEXT_MUTED)

            self.after(1000, self._tick)
        except Exception:
            return  # widget destroyed, stop ticking
