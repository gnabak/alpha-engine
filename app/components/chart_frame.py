# app/components/chart_frame.py
"""Matplotlib chart embedded in a CTkFrame with financial dark theme."""
from __future__ import annotations

import customtkinter as ctk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.constants import (
    ACCENT_GREEN, ACCENT_RED, BG_BORDER, BG_SURFACE,
    CHART_PALETTE, MPL_BG, MPL_FG, MPL_GRID_COLOR, MPL_DPI,
    TEXT_MUTED, TEXT_SECONDARY,
)

# Apply financial dark theme globally to matplotlib
matplotlib.rcParams.update({
    "figure.facecolor":  MPL_BG,
    "axes.facecolor":    MPL_BG,
    "axes.edgecolor":    BG_BORDER,
    "axes.labelcolor":   MPL_FG,
    "text.color":        MPL_FG,
    "xtick.color":       TEXT_SECONDARY,
    "ytick.color":       TEXT_SECONDARY,
    "grid.color":        MPL_GRID_COLOR,
    "grid.alpha":        0.5,
    "figure.autolayout": True,
})


class ChartFrame(ctk.CTkFrame):
    """
    Embeds a single matplotlib Figure inside a CTkFrame.
    Use get_axes() to clear and obtain a fresh axes before drawing.
    """

    def __init__(self, master, title: str = "") -> None:
        super().__init__(
            master,
            corner_radius=12,
            fg_color=BG_SURFACE,
            border_width=1,
            border_color=BG_BORDER,
        )
        self._title = title
        self.fig = Figure(dpi=MPL_DPI)
        self.fig.patch.set_facecolor(MPL_BG)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)

    def get_axes(self):
        """Clear the figure and return a fresh Axes."""
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        ax.set_facecolor(MPL_BG)
        for spine in ax.spines.values():
            spine.set_edgecolor(BG_BORDER)
        ax.tick_params(colors=MPL_FG, labelsize=9)
        ax.title.set_color(MPL_FG)
        if self._title:
            ax.set_title(self._title, color=MPL_FG, fontsize=11, pad=8)
        return ax

    def draw(self) -> None:
        self.canvas.draw_idle()

    def draw_pie(self, labels: list[str], values: list[float]) -> None:
        if not labels or not values or sum(values) == 0:
            self._draw_empty("No data")
            return
        ax = self.get_axes()
        colors = _get_palette(len(labels))
        wedges, texts, autotexts = ax.pie(
            values,
            labels=labels,
            autopct="%1.1f%%",
            colors=colors,
            startangle=90,
            pctdistance=0.82,
            wedgeprops={"linewidth": 2.0, "edgecolor": MPL_BG},
        )
        for text in texts:
            text.set_color(MPL_FG)
            text.set_fontsize(9)
        for autotext in autotexts:
            autotext.set_color("white")
            autotext.set_fontsize(8)
        self.fig.tight_layout(pad=1.0)
        self.draw()

    def draw_bar(self, labels: list[str], values: list[float]) -> None:
        if not labels or not values:
            self._draw_empty("No data")
            return
        ax = self.get_axes()
        colors = [ACCENT_GREEN if v >= 0 else ACCENT_RED for v in values]
        y_pos = range(len(labels))
        bars = ax.barh(list(y_pos), values, color=colors, height=0.55)
        ax.set_yticks(list(y_pos))
        ax.set_yticklabels(labels, color=MPL_FG, fontsize=9)
        ax.axvline(0, color=BG_BORDER, linewidth=0.8)
        ax.xaxis.set_tick_params(colors=MPL_FG)
        ax.set_xlabel("Monthly %", color=MPL_FG, fontsize=9)
        ax.grid(axis="x", color=MPL_GRID_COLOR, linewidth=0.5, alpha=0.5)

        # Remove top and right spines for cleaner look
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        # Widen x-axis so value labels don't overflow the chart edges
        max_abs = max(abs(v) for v in values) if values else 1.0
        ax.set_xlim(-(max_abs * 1.45), max_abs * 1.45)
        label_offset = max_abs * 0.04

        # Value labels on bars
        for bar, val in zip(bars, values):
            offset = label_offset if val >= 0 else -label_offset
            ha = "left" if val >= 0 else "right"
            ax.text(
                bar.get_width() + offset,
                bar.get_y() + bar.get_height() / 2,
                f"{val:+.2f}%",
                va="center",
                ha=ha,
                color=MPL_FG,
                fontsize=8,
                clip_on=True,
            )

        self.fig.tight_layout(pad=1.5)
        self.draw()

    def _draw_empty(self, message: str) -> None:
        ax = self.get_axes()
        ax.text(
            0.5, 0.5, message,
            transform=ax.transAxes,
            ha="center", va="center",
            color=TEXT_MUTED,
            fontsize=12,
        )
        ax.axis("off")
        self.draw()


def _get_palette(n: int) -> list[str]:
    """Return n colors from the financial chart palette."""
    if n <= len(CHART_PALETTE):
        return CHART_PALETTE[:n]
    # Extend by cycling with matplotlib tab20
    cmap = matplotlib.colormaps["tab20"]
    return [
        f"#{int(r * 255):02X}{int(g * 255):02X}{int(b * 255):02X}"
        for r, g, b, _ in [cmap(i / n) for i in range(n)]
    ]
