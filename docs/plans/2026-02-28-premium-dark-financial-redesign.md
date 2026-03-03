# Premium Dark Financial UI Redesign Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Rebuild the entire Stock Tracker UI from the current macOS Sonoma-inspired theme into a premium dark financial aesthetic (Bloomberg/Robinhood-inspired) while fixing the DPI scaling issue that makes everything appear tiny on WSL2.

**Architecture:** Full component rebuild — every UI file is redesigned. A new `HeaderBar` component sits at the top of the root window, a new `AnimationManager` handles page fade transitions and stat card count-up animations, and all color/typography constants are replaced with a financial-grade dark palette.

**Tech Stack:** Python 3.14, CustomTkinter (CTk), matplotlib, Tkinter (for after() scheduling)

---

## Color & Typography Reference

| Token | Hex | Usage |
|---|---|---|
| BG_BASE | #0A0A0F | Window background |
| BG_SURFACE | #12121A | Cards, panels |
| BG_ELEVATED | #1A1A26 | Hover, raised elements |
| BG_BORDER | #252535 | Borders, separators |
| TEXT_PRIMARY | #F0F0F8 | Main text, values |
| TEXT_SECONDARY | #8B8BA8 | Labels, metadata |
| TEXT_MUTED | #4A4A65 | Disabled, placeholder |
| ACCENT_BLUE | #3B82F6 | Buttons, active states |
| ACCENT_GREEN | #00D68F | Gains (neon emerald) |
| ACCENT_RED | #EF4444 | Losses |
| ACCENT_AMBER | #F59E0B | Warnings |
| ACCENT_PURPLE | #8B5CF6 | Secondary highlight |
| HEADER_BG | #0D0D15 | Header + sidebar background |
| SIDEBAR_LINE | #3B82F6 | Active nav indicator line |

---

### Task 1: New Constants File

**Files:**
- Modify: `app/constants.py`

**Step 1: Replace the entire contents of `app/constants.py`**

```python
# app/constants.py

# ── Background tiers ──────────────────────────────────────────────────────────
BG_BASE      = "#0A0A0F"   # near-black window background
BG_SURFACE   = "#12121A"   # card/panel backgrounds
BG_ELEVATED  = "#1A1A26"   # hover states, elevated elements
BG_BORDER    = "#252535"   # borders, separators

# ── Text ──────────────────────────────────────────────────────────────────────
TEXT_PRIMARY   = "#F0F0F8"  # values, titles (near-white with slight blue tint)
TEXT_SECONDARY = "#8B8BA8"  # labels, metadata
TEXT_MUTED     = "#4A4A65"  # disabled, placeholder

# ── Accents ───────────────────────────────────────────────────────────────────
ACCENT_BLUE   = "#3B82F6"   # buttons, active states, links
ACCENT_GREEN  = "#00D68F"   # gains (neon emerald, Robinhood-style)
ACCENT_RED    = "#EF4444"   # losses
ACCENT_AMBER  = "#F59E0B"   # warnings
ACCENT_PURPLE = "#8B5CF6"   # secondary highlight

# ── Header / Sidebar ──────────────────────────────────────────────────────────
HEADER_BG    = "#0D0D15"
SIDEBAR_BG   = "#0D0D15"
SIDEBAR_LINE = "#3B82F6"    # active indicator left border

# ── Typography scale (px) ────────────────────────────────────────────────────
FONT_XS   = 11   # timestamps, metadata
FONT_SM   = 13   # table body, small labels
FONT_BASE = 15   # standard body
FONT_LG   = 20   # section titles
FONT_XL   = 28   # stat card labels
FONT_2XL  = 42   # stat card values
FONT_3XL  = 56   # hero stat (total portfolio value)

FONT_MONO = "Courier New"   # monospace fallback for numbers

# ── Matplotlib chart colors ───────────────────────────────────────────────────
MPL_BG           = BG_SURFACE
MPL_SURFACE      = BG_SURFACE
MPL_FG           = TEXT_PRIMARY
MPL_GRID_COLOR   = BG_BORDER

CHART_PALETTE = [
    "#3B82F6", "#00D68F", "#EF4444", "#F59E0B", "#8B5CF6",
    "#06B6D4", "#F97316", "#84CC16", "#EC4899", "#14B8A6",
]

# ── Pie chart specific ────────────────────────────────────────────────────────
PIE_EDGE_COLOR = BG_BASE
PIE_EDGE_WIDTH = 2.0

# ── Layout dimensions ─────────────────────────────────────────────────────────
WINDOW_WIDTH  = 1400
WINDOW_HEIGHT = 820
WINDOW_MIN_W  = 1100
WINDOW_MIN_H  = 720
SIDEBAR_WIDTH = 220
HEADER_HEIGHT = 52

# ── DPI scaling ───────────────────────────────────────────────────────────────
UI_SCALE = 1.5   # compensate for WSL2/X11 DPI mismatch
```

**Step 2: Verify the file is saved correctly**

Run: `python -c "from app.constants import BG_BASE, ACCENT_GREEN; print(BG_BASE, ACCENT_GREEN)"`
Expected output: `#0A0A0F #00D68F`

---

### Task 2: Animation Manager

**Files:**
- Create: `app/utils/animator.py`

**Step 1: Create the file**

```python
# app/utils/animator.py
"""Lightweight animation utilities using Tk.after() — no threads required."""
from __future__ import annotations
from typing import Callable


class Animator:
    """Manages fade transitions and numeric count-up animations."""

    def fade_transition(
        self,
        old_widget,
        new_widget,
        duration_ms: int = 180,
    ) -> None:
        """
        Simulate a cross-fade between two CTk pages.

        CTkinter doesn't support true alpha channels, so we use a
        rapid hide-then-show that feels smooth at 60fps on most systems.
        """
        root = old_widget.winfo_toplevel()
        steps = 6
        interval = max(1, duration_ms // (steps * 2))

        def _hide_step(step: int) -> None:
            if step < steps:
                root.after(interval, lambda: _hide_step(step + 1))
            else:
                old_widget.grid_remove()
                new_widget.grid()
                _show_step(0)

        def _show_step(step: int) -> None:
            if step < steps:
                root.after(interval, lambda: _show_step(step + 1))

        _hide_step(0)

    def count_up(
        self,
        label,
        start: float,
        end: float,
        duration_ms: int = 400,
        format_fn: Callable[[float], str] | None = None,
        steps: int = 20,
    ) -> None:
        """
        Animate a CTkLabel value from `start` to `end`.

        Args:
            label: The CTkLabel to animate.
            start: Starting numeric value.
            end: Ending numeric value.
            duration_ms: Total animation duration.
            format_fn: Optional callable to format the value (e.g. currency).
            steps: Number of animation frames.
        """
        if format_fn is None:
            format_fn = str

        root = label.winfo_toplevel()
        interval = max(1, duration_ms // steps)
        delta = (end - start) / steps

        def _step(current_step: int, current_val: float) -> None:
            if current_step >= steps:
                label.configure(text=format_fn(end))
                return
            label.configure(text=format_fn(current_val))
            root.after(
                interval,
                lambda: _step(current_step + 1, current_val + delta),
            )

        _step(0, start)
```

**Step 2: Verify import works**

Run: `python -c "from app.utils.animator import Animator; print('OK')"`
Expected: `OK`

---

### Task 3: Header Bar Component

**Files:**
- Create: `app/components/header_bar.py`

**Step 1: Create the file**

```python
# app/components/header_bar.py
"""Top header bar: app name, market status, live clock."""
from __future__ import annotations

import datetime
import customtkinter as ctk

from app.constants import (
    HEADER_BG, ACCENT_BLUE, TEXT_PRIMARY, TEXT_SECONDARY,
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
            font=ctk.CTkFont(size=FONT_LG, weight="bold"),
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
        now = datetime.datetime.now()
        self._clock.configure(text=now.strftime("%H:%M:%S"))

        if _is_market_open():
            self._status_dot.configure(text_color="#00D68F")
            self._status_label.configure(text="MARKET OPEN", text_color="#00D68F")
        else:
            self._status_dot.configure(text_color=TEXT_MUTED)
            self._status_label.configure(text="MARKET CLOSED", text_color=TEXT_MUTED)

        self.after(1000, self._tick)
```

**Step 2: Verify import**

Run: `python -c "from app.components.header_bar import HeaderBar; print('OK')"`
Expected: `OK`

---

### Task 4: Sidebar Rebuild

**Files:**
- Modify: `app/components/sidebar.py`

**Step 1: Read the current file first, then replace its contents**

```python
# app/components/sidebar.py
"""Left navigation sidebar with icon+label nav items and active indicator."""
from __future__ import annotations
from typing import Callable

import customtkinter as ctk

from app.constants import (
    SIDEBAR_BG, BG_ELEVATED, SIDEBAR_LINE, ACCENT_BLUE,
    TEXT_PRIMARY, TEXT_SECONDARY, FONT_BASE, FONT_XS, SIDEBAR_WIDTH,
)


class Sidebar(ctk.CTkFrame):
    """220px left nav rail with icon + label items and blue active indicator."""

    NAV_ITEMS = [
        ("portfolio",  "📊", "Portfolio"),
        ("dashboard",  "📈", "Dashboard"),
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
        self.grid_rowconfigure(len(self.NAV_ITEMS), weight=1)  # push items to top

        for idx, (page_id, icon, label) in enumerate(self.NAV_ITEMS):
            self._make_nav_item(idx, page_id, icon, label)

    def _make_nav_item(self, row: int, page_id: str, icon: str, label: str) -> None:
        # Outer container (full width, clickable area)
        container = ctk.CTkFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
            cursor="hand2",
        )
        container.grid(row=row, column=0, sticky="ew", padx=0, pady=(4, 0))
        container.grid_columnconfigure(1, weight=1)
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
            font=ctk.CTkFont(size=18),
            text_color=TEXT_SECONDARY,
        )
        icon_lbl.grid(row=0, column=1, padx=(12, 6), pady=12, sticky="w")

        # Text label
        text_lbl = ctk.CTkLabel(
            container,
            text=label,
            font=ctk.CTkFont(size=FONT_BASE),
            text_color=TEXT_SECONDARY,
        )
        text_lbl.grid(row=0, column=2, padx=(0, 16), pady=12, sticky="w")

        # Store references for state updates
        container._indicator = indicator
        container._icon_lbl  = icon_lbl
        container._text_lbl  = text_lbl

        # Bind clicks and hover on all child widgets
        for widget in (container, indicator, icon_lbl, text_lbl):
            widget.bind("<Button-1>", lambda e, pid=page_id: self._navigate(pid))
            widget.bind("<Enter>",    lambda e, c=container, pid=page_id: self._on_hover(c, pid))
            widget.bind("<Leave>",    lambda e, c=container, pid=page_id: self._on_leave(c, pid))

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
```

**Step 2: Verify import**

Run: `python -c "from app.components.sidebar import Sidebar; print('OK')"`
Expected: `OK`

---

### Task 5: Stat Card Rebuild

**Files:**
- Modify: `app/components/stat_card.py`

**Step 1: Read the current file, then replace its contents**

```python
# app/components/stat_card.py
"""Stat card with left accent border, monospace value, and animated delta badge."""
from __future__ import annotations
from typing import Callable

import customtkinter as ctk

from app.constants import (
    BG_SURFACE, BG_BORDER, TEXT_PRIMARY, TEXT_SECONDARY,
    ACCENT_BLUE, ACCENT_GREEN, ACCENT_RED, TEXT_MUTED,
    FONT_SM, FONT_XL, FONT_2XL, FONT_3XL, FONT_MONO,
)


class StatCard(ctk.CTkFrame):
    """
    KPI card with a 4px colored left-border accent.

    Args:
        title:       Display label (e.g. "Total Value").
        accent:      Left-border color (defaults to ACCENT_BLUE).
        hero:        If True, use FONT_3XL for value (for the portfolio total card).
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

        # Delta badge frame (hidden until value set)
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
        value_text: str,
        delta_text: str = "",
        delta_positive: bool | None = None,
        animate: bool = True,
        numeric_value: float | None = None,
        format_fn: Callable[[float], str] | None = None,
    ) -> None:
        """
        Update displayed value and delta.

        Args:
            value_text:      Formatted string to display (e.g. "$124,350.00").
            delta_text:      Delta string (e.g. "+$1,240 (+1.01%)"). Empty hides badge.
            delta_positive:  True=green, False=red, None=gray.
            animate:         Count-up animation (requires numeric_value + format_fn).
            numeric_value:   Raw float for count-up (optional).
            format_fn:       Format function for count-up frames.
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
            self._value_lbl.configure(text=value_text)
            if numeric_value is not None:
                self._prev_value = numeric_value

        # Delta badge
        if delta_text:
            if delta_positive is True:
                color = ACCENT_GREEN
            elif delta_positive is False:
                color = ACCENT_RED
            else:
                color = TEXT_MUTED
            self._delta_lbl.configure(text=delta_text, text_color=color)
        else:
            self._delta_lbl.configure(text="—", text_color=TEXT_MUTED)
```

**Step 2: Verify import**

Run: `python -c "from app.components.stat_card import StatCard; print('OK')"`
Expected: `OK`

---

### Task 6: Holdings Table Rebuild

**Files:**
- Modify: `app/components/holdings_table.py`

**Step 1: Read the current file to understand the data-binding interface (what callers pass in)**

Key interface to preserve: `populate(rows)` where each row is a dict with keys:
`symbol`, `quantity`, `avg_cost`, `last_close`, `value`, `daily_pl`, `daily_pl_pct`, `unrealized_pl`, `monthly_pct`
Plus `on_edit(symbol)` and `on_remove(symbol)` callbacks passed at construction.

**Step 2: Replace file contents**

```python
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

COLUMNS = [
    ("Symbol",    80,  "w"),
    ("Qty",       65,  "e"),
    ("Avg Cost",  90,  "e"),
    ("Last",      90,  "e"),
    ("Value",    110,  "e"),
    ("Day P&L",  110,  "e"),
    ("Unreal.",  110,  "e"),
    ("Mo %",      80,  "e"),
    ("",         130,  "center"),   # actions
]


class HoldingsTable(ctk.CTkFrame):
    """Scrollable table of stock holdings."""

    def __init__(
        self,
        master,
        on_edit:   Callable[[str], None],
        on_remove: Callable[[str], None],
        **kwargs,
    ):
        super().__init__(master, fg_color=BG_BASE, corner_radius=0, **kwargs)
        self._on_edit   = on_edit
        self._on_remove = on_remove
        self._row_frames: list[ctk.CTkFrame] = []
        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header row
        header = ctk.CTkFrame(self, fg_color=BG_BASE, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        self._build_header(header)

        # Blue separator line below header
        sep = ctk.CTkFrame(self, height=1, fg_color=ACCENT_BLUE, corner_radius=0)
        sep.grid(row=1, column=0, sticky="ew")

        # Scrollable body
        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color=BG_BASE, corner_radius=0,
            scrollbar_button_color=BG_ELEVATED,
            scrollbar_button_hover_color=ACCENT_BLUE,
        )
        self._scroll.grid(row=2, column=0, sticky="nsew")
        self.grid_rowconfigure(2, weight=1)

    def _build_header(self, parent: ctk.CTkFrame) -> None:
        for col, (label, width, anchor) in enumerate(COLUMNS):
            parent.grid_columnconfigure(col, minsize=width)
            lbl = ctk.CTkLabel(
                parent,
                text=label.upper(),
                font=ctk.CTkFont(size=FONT_SM),
                text_color=TEXT_SECONDARY,
                anchor=anchor,
                width=width,
            )
            lbl.grid(row=0, column=col, padx=(6, 6), pady=(10, 10), sticky="ew")

    # ── Data ──────────────────────────────────────────────────────────────────

    def populate(self, rows: list[dict]) -> None:
        """Clear and repopulate the table with new row data."""
        # Destroy existing rows
        for frame in self._row_frames:
            frame.destroy()
        self._row_frames.clear()

        for i, row in enumerate(rows):
            self._add_row(i, row)

    def _add_row(self, idx: int, data: dict) -> None:
        bg = BG_SURFACE if idx % 2 == 0 else BG_BASE

        row_frame = ctk.CTkFrame(
            self._scroll, fg_color=bg, corner_radius=0, cursor="arrow"
        )
        row_frame.grid(row=idx, column=0, sticky="ew", padx=0, pady=0)
        row_frame.grid_columnconfigure(list(range(len(COLUMNS))), minsize=0)

        for col, (_, width, anchor) in enumerate(COLUMNS):
            row_frame.grid_columnconfigure(col, minsize=width)

        self._row_frames.append(row_frame)

        # Hover bindings
        row_frame.bind("<Enter>", lambda e, f=row_frame: f.configure(fg_color=BG_ELEVATED))
        row_frame.bind("<Leave>", lambda e, f=row_frame, b=bg: f.configure(fg_color=b))

        symbol = data.get("symbol", "")

        # ── Cells ─────────────────────────────────────────────────────────────

        def _lbl(col_idx: int, text: str, color: str = TEXT_PRIMARY, mono: bool = False) -> None:
            anchor = COLUMNS[col_idx][2]
            font = ctk.CTkFont(
                family="Courier New" if mono else "default",
                size=FONT_SM,
            )
            lbl = ctk.CTkLabel(
                row_frame,
                text=text,
                font=font,
                text_color=color,
                anchor=anchor,
                width=COLUMNS[col_idx][1],
            )
            lbl.grid(row=0, column=col_idx, padx=(6, 6), pady=(8, 8), sticky="ew")
            lbl.bind("<Enter>", lambda e, f=row_frame: f.configure(fg_color=BG_ELEVATED))
            lbl.bind("<Leave>", lambda e, f=row_frame, b=bg: f.configure(fg_color=b))

        def _pl_color(val: float) -> str:
            if val > 0:
                return ACCENT_GREEN
            if val < 0:
                return ACCENT_RED
            return TEXT_MUTED

        qty       = data.get("quantity", 0)
        avg_cost  = data.get("avg_cost", 0.0)
        last      = data.get("last_close", 0.0)
        value     = data.get("value", 0.0)
        daily_pl  = data.get("daily_pl", 0.0)
        unreal    = data.get("unrealized_pl", 0.0)
        monthly   = data.get("monthly_pct", 0.0)

        _lbl(0, symbol, TEXT_PRIMARY)
        _lbl(1, str(qty), TEXT_PRIMARY, mono=True)
        _lbl(2, f"${avg_cost:,.2f}" if avg_cost else "—", TEXT_SECONDARY, mono=True)
        _lbl(3, f"${last:,.2f}"     if last     else "—", TEXT_SECONDARY, mono=True)
        _lbl(4, f"${value:,.2f}"    if value    else "—", TEXT_PRIMARY,   mono=True)
        _lbl(5, f"${daily_pl:+,.2f}" if daily_pl != 0 else "—", _pl_color(daily_pl), mono=True)
        _lbl(6, f"${unreal:+,.2f}"   if unreal  != 0 else "—", _pl_color(unreal),   mono=True)
        _lbl(7, f"{monthly:+.2f}%"   if monthly != 0 else "—", _pl_color(monthly),  mono=True)

        # Action buttons (pill-shaped)
        btn_frame = ctk.CTkFrame(row_frame, fg_color="transparent", corner_radius=0)
        btn_frame.grid(row=0, column=8, padx=(6, 6), pady=(6, 6), sticky="e")

        edit_btn = ctk.CTkButton(
            btn_frame,
            text="Edit",
            width=56,
            height=26,
            corner_radius=13,
            fg_color=ACCENT_BLUE,
            hover_color="#2563EB",
            text_color="white",
            font=ctk.CTkFont(size=FONT_SM),
            command=lambda s=symbol: self._on_edit(s),
        )
        edit_btn.grid(row=0, column=0, padx=(0, 6))

        del_btn = ctk.CTkButton(
            btn_frame,
            text="Remove",
            width=68,
            height=26,
            corner_radius=13,
            fg_color=ACCENT_RED,
            hover_color="#DC2626",
            text_color="white",
            font=ctk.CTkFont(size=FONT_SM),
            command=lambda s=symbol: self._on_remove(s),
        )
        del_btn.grid(row=0, column=1)
```

**Step 2: Verify import**

Run: `python -c "from app.components.holdings_table import HoldingsTable; print('OK')"`
Expected: `OK`

---

### Task 7: Chart Frame Rebuild

**Files:**
- Modify: `app/components/chart_frame.py`

**Step 1: Read the current file to understand the interface (what methods dashboard_page.py calls)**

Typical interface: `update_pie(labels, values)` and `update_bar(labels, values)` or similar.

**Step 2: Replace with financial dark theme**

Apply these matplotlib settings at the top of chart rendering methods:

```python
import matplotlib
matplotlib.rcParams.update({
    "figure.facecolor":  "#12121A",
    "axes.facecolor":    "#12121A",
    "axes.edgecolor":    "#252535",
    "axes.labelcolor":   "#F0F0F8",
    "text.color":        "#F0F0F8",
    "xtick.color":       "#8B8BA8",
    "ytick.color":       "#8B8BA8",
    "grid.color":        "#252535",
    "grid.alpha":        0.5,
    "figure.autolayout": True,
})
```

For the pie chart:
- `wedgeprops={"edgecolor": "#0A0A0F", "linewidth": 2.0}`
- Use `CHART_PALETTE` from constants

For the bar chart (horizontal):
- Bar color: `ACCENT_GREEN` for positive, `ACCENT_RED` for negative
- Add value labels on bars
- Remove spines except bottom

Full file content — read the existing file first, then update all matplotlib calls to use the new color tokens from `app.constants`.

**Step 3: Verify import**

Run: `python -c "from app.components.chart_frame import ChartFrame; print('OK')"`
Expected: `OK`

---

### Task 8: Dialog Rebuild

**Files:**
- Modify: `app/components/dialogs.py`

**Step 1: Read the existing file to understand all three dialog classes and their call signatures**

Preserve all existing call signatures — only update visual styling.

**Step 2: Update visual constants in all three dialogs**

Changes to make throughout:
- Window `fg_color` → `BG_SURFACE`
- Inner frame `fg_color` → `BG_SURFACE`, `corner_radius` → 16
- Title labels → `FONT_LG`, `TEXT_PRIMARY`, `weight="bold"`
- Entry widgets → `fg_color=BG_BASE`, `border_color=ACCENT_BLUE`, `text_color=TEXT_PRIMARY`, `placeholder_text_color=TEXT_MUTED`
- Cancel button → `fg_color=BG_ELEVATED`, `text_color=TEXT_SECONDARY`
- Primary button → `fg_color=ACCENT_BLUE`, `hover_color="#2563EB"`, `text_color="white"`
- Destructive button → `fg_color=ACCENT_RED`, `hover_color="#DC2626"`, `text_color="white"`
- Dialog sizes: AddHoldingDialog `400x460`, EditQuantityDialog `380x250`, ConfirmDialog `380x210`

**Step 3: Verify import**

Run: `python -c "from app.components.dialogs import AddHoldingDialog; print('OK')"`
Expected: `OK`

---

### Task 9: Portfolio Page Layout Update

**Files:**
- Modify: `app/pages/portfolio_page.py`

**Step 1: Read the current file**

**Step 2: Update colors and layout**

Changes:
- Toolbar frame `fg_color` → `BG_BASE`
- Page title label → replace with section header `"HOLDINGS"` in `TEXT_MUTED`, `FONT_SM`, uppercase
- Status label → `TEXT_MUTED`, `FONT_XS`
- "+ Add Holding" button → `fg_color=ACCENT_BLUE`, `hover_color="#2563EB"`, `height=34`, `corner_radius=8`
- Overall `fg_color` → `BG_BASE`
- Padding: `padx=20`, consistent `pady=(0, 16)`

**Step 3: Verify import**

Run: `python -c "from app.pages.portfolio_page import PortfolioPage; print('OK')"`
Expected: `OK`

---

### Task 10: Dashboard Page Layout Update

**Files:**
- Modify: `app/pages/dashboard_page.py`

**Step 1: Read the current file**

**Step 2: Update layout and stat card calls**

Changes:
- Page `fg_color` → `BG_BASE`
- Remove embedded "Dashboard" title (header bar handles branding)
- Add `"DASHBOARD"` section label in `TEXT_MUTED`, `FONT_XS`
- "Refresh Prices" button → `ACCENT_BLUE`, `corner_radius=8`
- Stat card construction: pass `accent` color per card type:
  - Total Value → `accent=ACCENT_BLUE`, `hero=True`
  - Daily P&L → `accent=ACCENT_GREEN` (or ACCENT_RED based on value)
  - Monthly P&L → `accent=ACCENT_PURPLE`
- When calling `stat_card.update()`, pass `numeric_value` and `format_fn` for animation
- Grid proportions: `padx=(20, 8)`, `(8, 8)`, `(8, 20)` for 3 cards; charts fill remaining space

**Step 3: Verify import**

Run: `python -c "from app.pages.dashboard_page import DashboardPage; print('OK')"`
Expected: `OK`

---

### Task 11: Application Integration (DPI + HeaderBar + Animator)

**Files:**
- Modify: `app/application.py`

**Step 1: Read the current file**

**Step 2: Apply DPI scaling at the top of `__init__` (before any widgets are created)**

```python
import customtkinter as ctk
from app.constants import UI_SCALE, WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_MIN_W, WINDOW_MIN_H

ctk.set_widget_scaling(UI_SCALE)   # fix WSL2 DPI mismatch
ctk.set_window_scaling(UI_SCALE)
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")
```

**Step 3: Update root window geometry**

```python
self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
self.minsize(WINDOW_MIN_W, WINDOW_MIN_H)
self.configure(fg_color=BG_BASE)
```

**Step 4: Add HeaderBar to root grid layout**

```python
from app.components.header_bar import HeaderBar
from app.utils.animator import Animator

self._header = HeaderBar(self)
self._header.grid(row=0, column=0, columnspan=2, sticky="ew")

# Sidebar moves to row=1
self._sidebar.grid(row=1, column=0, sticky="nsw")

# Content frame moves to row=1
self._content.grid(row=1, column=1, sticky="nsew")

# Update grid row weights
self.grid_rowconfigure(0, weight=0)   # header (fixed height)
self.grid_rowconfigure(1, weight=1)   # content (expands)
```

**Step 5: Update page switching to use fade transition**

```python
self._animator = Animator()

def _navigate(self, page_id: str) -> None:
    old_page = self._current_page
    new_page = self._pages[page_id]
    self._sidebar.set_active(page_id)
    self._animator.fade_transition(old_page, new_page)
    self._current_page = new_page
```

**Step 6: Verify the app launches**

Run: `fish -c "python main.py"`
Expected: App opens at a proper readable size with the header bar visible.

---

### Task 12: End-to-End Verification

Run through this checklist manually:

1. `fish -c "python main.py"` — app opens large (not tiny), header bar visible with clock ticking
2. Sidebar: active page shows blue left-border indicator; hover on inactive items shows highlight
3. Portfolio page: table renders, Edit/Remove pill buttons visible
4. Click "+ Add Holding" — dialog opens with new styling (dark bg, blue-bordered inputs)
5. Switch Portfolio → Dashboard — fade transition visible
6. Dashboard: 3 stat cards visible with colored left borders
7. Click "Refresh Prices" — stat card values animate (count-up) after data loads
8. Gains show `#00D68F` green, losses show `#EF4444` red in both table and stat cards
9. Resize window to ~1100px wide — layout scales gracefully

---

## Files Modified Summary

| File | Action |
|---|---|
| `app/constants.py` | Full replace |
| `app/utils/animator.py` | **Create new** |
| `app/components/header_bar.py` | **Create new** |
| `app/components/sidebar.py` | Full replace |
| `app/components/stat_card.py` | Full replace |
| `app/components/holdings_table.py` | Full replace |
| `app/components/chart_frame.py` | Visual updates |
| `app/components/dialogs.py` | Visual updates |
| `app/pages/portfolio_page.py` | Layout + color updates |
| `app/pages/dashboard_page.py` | Layout + color updates |
| `app/application.py` | DPI fix + HeaderBar + Animator integration |
