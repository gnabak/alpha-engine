# app/constants.py

APP_NAME    = "Stock Tracker"
APP_VERSION = "1.0.0"

# These legacy keys are still used by application.py — keep them
CACHE_TTL_SECS       = 300
REFRESH_DEBOUNCE_MS  = 500
POLL_INTERVAL_MS     = 200
CTK_THEME            = "dark"
CTK_COLOR_THEME      = "blue"

# ── Background tiers ──────────────────────────────────────────────────────────
BG_BASE      = "#0A0A0F"   # near-black window background
BG_SURFACE   = "#12121A"   # card/panel backgrounds
BG_ELEVATED  = "#1A1A26"   # hover states, elevated elements
BG_BORDER    = "#252535"   # borders, separators

# Legacy aliases (still imported by some files)
BG_PRIMARY   = BG_BASE
BG_SECONDARY = BG_SURFACE
BG_TERTIARY  = BG_ELEVATED
SEPARATOR    = BG_BORDER
CARD_BG      = BG_SURFACE
CARD_BORDER  = BG_BORDER
TABLE_HEADER_BG = BG_BASE
TABLE_ROW_BG    = BG_SURFACE
SIDEBAR_ACTIVE_BG = BG_ELEVATED

# ── Text ──────────────────────────────────────────────────────────────────────
TEXT_PRIMARY   = "#F0F0F8"  # values, titles
TEXT_SECONDARY = "#8B8BA8"  # labels, metadata
TEXT_MUTED     = "#4A4A65"  # disabled, placeholder

# Legacy text aliases
LABEL_PRIMARY   = TEXT_PRIMARY
LABEL_SECONDARY = TEXT_SECONDARY
LABEL_TERTIARY  = TEXT_MUTED
LABEL_DISABLED  = TEXT_MUTED

# ── Accents ───────────────────────────────────────────────────────────────────
ACCENT_BLUE   = "#3B82F6"   # buttons, active states, links
ACCENT_GREEN  = "#00D68F"   # gains (neon emerald)
ACCENT_RED    = "#EF4444"   # losses
ACCENT_AMBER  = "#F59E0B"   # warnings
ACCENT_ORANGE = "#F59E0B"   # DEPRECATED: same value as ACCENT_AMBER — use ACCENT_AMBER instead
ACCENT_PURPLE = "#8B5CF6"   # secondary highlight

# Legacy button colors (kept so components can still import them without errors
# — will be visually overridden to pill-style buttons in the new components)
BTN_EDIT_BG    = ACCENT_BLUE
BTN_EDIT_HOVER = "#2563EB"
BTN_DEL_BG     = ACCENT_RED
BTN_DEL_HOVER  = "#DC2626"

# ── Header / Sidebar ──────────────────────────────────────────────────────────
HEADER_BG    = "#0D0D15"
SIDEBAR_BG   = "#0D0D15"
SIDEBAR_LINE = "#3B82F6"    # active indicator left border
SIDEBAR_WIDTH = 180

# ── Typography scale (px) ────────────────────────────────────────────────────
FONT_XS   = 11   # timestamps, metadata
FONT_SM   = 13   # table body, small labels
FONT_BASE = 15   # standard body
FONT_LG   = 20   # section titles
FONT_XL   = 28   # stat card labels
FONT_2XL  = 42   # stat card values
FONT_3XL  = 56   # hero stat (total portfolio value)

FONT_MONO = "Courier New"   # monospace fallback for numbers

# Legacy font size aliases (still imported by not-yet-rebuilt components)
FONT_SMALL  = FONT_SM
FONT_NORMAL = FONT_BASE
FONT_LARGE  = FONT_LG
FONT_XLARGE = FONT_2XL

# ── Matplotlib chart colors ───────────────────────────────────────────────────
MPL_DPI        = 100
MPL_BG         = BG_SURFACE   # legacy alias — prefer MPL_SURFACE
MPL_SURFACE    = BG_SURFACE   # figure/axes background
MPL_FG         = TEXT_PRIMARY
MPL_GRID_COLOR = BG_BORDER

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
HEADER_HEIGHT = 52

# Legacy window size tuple (used in application.py)
WINDOW_SIZE = (WINDOW_WIDTH, WINDOW_HEIGHT)

# ── DPI scaling ───────────────────────────────────────────────────────────────
import os as _os
UI_SCALE = float(_os.environ.get("STOCK_TRACKER_UI_SCALE", "1.5"))  # compensate for WSL2/X11 DPI mismatch
