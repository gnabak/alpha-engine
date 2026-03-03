# app/pages/predictor_page.py
"""Placeholder page for the AI Performance Predictor feature."""
from __future__ import annotations

import customtkinter as ctk

from app.constants import (
    BG_BASE, BG_SURFACE, BG_BORDER,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    ACCENT_BLUE, ACCENT_PURPLE,
    FONT_XS, FONT_SM, FONT_BASE, FONT_LG,
)


class PredictorPage(ctk.CTkFrame):
    """Placeholder for LSTM-based stock trend forecasting (coming soon)."""

    def __init__(self, master, **kwargs) -> None:
        super().__init__(master, corner_radius=0, fg_color=BG_BASE, **kwargs)
        self._build()

    def _build(self) -> None:
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Centre card
        card = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            corner_radius=16,
            border_width=1,
            border_color=BG_BORDER,
        )
        card.grid(row=0, column=0, padx=80, pady=60, sticky="nsew")
        card.grid_rowconfigure(0, weight=1)
        card.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.grid(row=0, column=0, padx=48, pady=48)

        # Icon
        ctk.CTkLabel(
            inner,
            text="🤖",
            font=ctk.CTkFont(size=52),
        ).grid(row=0, column=0, pady=(0, 16))

        # Title
        ctk.CTkLabel(
            inner,
            text="AI Performance Predictor",
            font=ctk.CTkFont(size=FONT_LG, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).grid(row=1, column=0, pady=(0, 8))

        # Subtitle badge
        badge = ctk.CTkFrame(inner, fg_color=ACCENT_PURPLE, corner_radius=6)
        badge.grid(row=2, column=0, pady=(0, 24))
        ctk.CTkLabel(
            badge,
            text="  COMING SOON  ",
            font=ctk.CTkFont(size=FONT_XS, weight="bold"),
            text_color="white",
        ).grid(padx=4, pady=3)

        # Description
        ctk.CTkLabel(
            inner,
            text=(
                "This page will use LSTM neural networks to forecast\n"
                "future stock price trends based on historical market data."
            ),
            font=ctk.CTkFont(size=FONT_BASE),
            text_color=TEXT_SECONDARY,
            justify="center",
        ).grid(row=3, column=0, pady=(0, 32))

        # Planned features list
        features_frame = ctk.CTkFrame(inner, fg_color="transparent")
        features_frame.grid(row=4, column=0)

        planned = [
            ("📈", "Multi-step price forecasting (7 / 30 / 90 day)"),
            ("🧠", "LSTM model trained on historical OHLCV data"),
            ("📊", "Confidence bands and trend direction signals"),
            ("⚡", "Per-holding predictions with one-click refresh"),
        ]

        for row_idx, (icon, text) in enumerate(planned):
            row_frame = ctk.CTkFrame(features_frame, fg_color="transparent")
            row_frame.grid(row=row_idx, column=0, sticky="w", pady=4)
            ctk.CTkLabel(
                row_frame,
                text=icon,
                font=ctk.CTkFont(size=FONT_SM),
                width=24,
            ).grid(row=0, column=0, padx=(0, 8))
            ctk.CTkLabel(
                row_frame,
                text=text,
                font=ctk.CTkFont(size=FONT_SM),
                text_color=TEXT_SECONDARY,
                anchor="w",
            ).grid(row=0, column=1, sticky="w")
