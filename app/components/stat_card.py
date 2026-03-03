# app/components/stat_card.py
"""Stat card with left accent border, monospace value, and animated delta badge."""
from __future__ import annotations
from typing import Callable

import customtkinter as ctk

from app.constants import (
    BG_SURFACE, BG_BORDER, TEXT_PRIMARY, TEXT_SECONDARY,
    ACCENT_BLUE, ACCENT_GREEN, ACCENT_RED, TEXT_MUTED,
    FONT_SM, FONT_2XL, FONT_3XL, FONT_MONO,
)


class StatCard(ctk.CTkFrame):
    """
    KPI card with a 4px colored left-border accent.

    Args:
        title:   Display label (e.g. "Total Value").
        accent:  Left-border color (defaults to ACCENT_BLUE).
        hero:    If True, use FONT_3XL for value (for the portfolio total card).
    """

    def __init__(
        self,
        master,
        title: str,
        accent: str = ACCENT_BLUE,
        hero: bool = False,
        **kwargs,
    ):
        super().__init__(
            master,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BG_BORDER,
            **kwargs,
        )
        self._hero = hero
        self._accent = accent
        self._prev_value: float = 0.0
        self._build(title)

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self, title: str) -> None:
        self.grid_columnconfigure(1, weight=1)

        # Left accent bar (4px wide colored strip)
        self._bar = ctk.CTkFrame(
            self,
            width=4,
            fg_color=self._accent,
            corner_radius=0,
        )
        self._bar.grid(row=0, column=0, rowspan=3, sticky="ns", padx=(0, 0))
        self._bar.grid_propagate(False)

        # Title
        self._title = ctk.CTkLabel(
            self,
            text=title.upper(),
            font=ctk.CTkFont(size=FONT_SM),
            text_color=TEXT_SECONDARY,
            anchor="w",
        )
        self._title.grid(row=0, column=1, padx=(16, 16), pady=(16, 2), sticky="ew")

        # Value (monospace for numbers)
        value_size = FONT_3XL if self._hero else FONT_2XL
        self._value_lbl = ctk.CTkLabel(
            self,
            text="—",
            font=ctk.CTkFont(family=FONT_MONO, size=value_size, weight="bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        )
        self._value_lbl.grid(row=1, column=1, padx=(16, 16), pady=(0, 4), sticky="ew")

        # Delta label
        self._delta_frame = ctk.CTkFrame(
            self, fg_color="transparent", corner_radius=0
        )
        self._delta_frame.grid(row=2, column=1, padx=(16, 16), pady=(0, 16), sticky="w")

        self._delta_lbl = ctk.CTkLabel(
            self._delta_frame,
            text="",
            font=ctk.CTkFont(size=FONT_SM),
            text_color=TEXT_SECONDARY,
        )
        self._delta_lbl.grid(row=0, column=0, sticky="w")

    # ── Public API ────────────────────────────────────────────────────────────

    def update(
        self,
        value: str = "—",
        delta: str | None = None,
        delta_positive: bool | None = None,
        animate: bool = True,
        numeric_value: float | None = None,
        format_fn: Callable[[float], str] | None = None,
    ) -> None:
        """
        Update displayed value and delta.

        Backwards-compatible with the old (value, delta, delta_positive) signature.

        Args:
            value:           Formatted string to display (e.g. "$124,350.00").
            delta:           Delta string (e.g. "+1.01%"). None hides delta.
            delta_positive:  True=green, False=red, None=gray.
            animate:         Count-up animation (requires numeric_value + format_fn).
            numeric_value:   Raw float for count-up (optional).
            format_fn:       Format function for count-up animation frames.
        """
        if animate and numeric_value is not None and format_fn is not None:
            from app.utils.animator import Animator
            Animator().count_up(
                self._value_lbl,
                start=self._prev_value,
                end=numeric_value,
                duration_ms=400,
                format_fn=format_fn,
            )
            self._prev_value = numeric_value
        else:
            self._value_lbl.configure(text=value)
            if numeric_value is not None:
                self._prev_value = numeric_value

        # Delta badge
        if delta is not None:
            if delta_positive is True:
                color = ACCENT_GREEN
            elif delta_positive is False:
                color = ACCENT_RED
            else:
                color = TEXT_MUTED
            self._delta_lbl.configure(text=delta, text_color=color)
        else:
            self._delta_lbl.configure(text="—", text_color=TEXT_MUTED)
