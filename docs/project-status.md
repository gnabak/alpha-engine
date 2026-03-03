# Stock Tracker — Project Status
**Last updated:** 2026-03-01

---

## What It Is

A desktop portfolio tracker built with Python (CustomTkinter, yfinance, matplotlib, SQLite). Runs on Linux/WSL2 in development. Designed to be packaged for macOS and Windows.

**Entry point:** `python main.py`
**DB path (Linux):** `~/.local/share/StockTracker/stocks.db`

---

## Current State (Completed)

### Core App
- Dark-theme desktop app with three pages: Portfolio, Dashboard, AI Predictor (placeholder)
- Background worker thread fetches live prices via yfinance (5-min cache, in-memory + SQLite)
- Fade transitions between pages, DPI-scaling via `STOCK_TRACKER_UI_SCALE` env var (default 1.5×)

### Portfolio Page
- Scrollable holdings table: Symbol, Qty, Avg Cost, Last, Value, Day P&L, Unrealized P&L, Mo %, Actions
- Add / Edit / Remove per lot (edit and remove are id-based, not symbol-based)
- Async ticker validation via background worker before inserting
- **Multiple lots per ticker supported** — same symbol can be added multiple times (schema v3)

### Dashboard Page
- Three stat cards: Total Portfolio Value (hero), Daily P&L, Monthly P&L
- Allocation pie chart (1/3 width) + Monthly Performance bar chart (2/3 width)
- Both charts aggregate by symbol (multiple lots merged)
- Bar chart overflow fixed: dynamic x-axis padding ensures value labels never clip

### Visual / UI
- Sidebar: 180px wide, compact nav items (pady=4), icons 14px, labels 11px
- Header: "◆ Stock Tracker" title at 14px bold
- Three nav items: 📊 Portfolio, 📈 Dashboard, 🤖 AI Predictor

### Database
- Schema v3: `holdings` table has no UNIQUE constraint on symbol (allows multiple lots)
- Audit log in `holdings_audit`
- Price cache with TTL and WAL mode

### Build / Distribution
- `StockTracker.spec` — PyInstaller one-file spec (bundles CustomTkinter assets, no console window)
- `.github/workflows/build.yml` — GitHub Actions matrix build (macOS + Windows) triggered on `v*` tags; produces `.app.zip` and `.exe` attached to a GitHub Release
- `requirements-build.txt` — pyinstaller + hooks-contrib

---

## File Map

```
main.py                          Entry point
app/
  application.py                 Root window, navigation, worker polling
  constants.py                   Colors, fonts, layout dimensions
  components/
    header_bar.py                Top bar (title, market status, clock)
    sidebar.py                   Left nav rail (Portfolio / Dashboard / AI Predictor)
    chart_frame.py               Matplotlib embed (pie + horizontal bar)
    stat_card.py                 KPI card with colored left border
    holdings_table.py            Scrollable table with edit/remove per lot
    dialogs.py                   Add Holding / Edit Quantity / Confirm dialogs
  pages/
    portfolio_page.py            Page 1: holdings management
    dashboard_page.py            Page 2: charts and stat cards
    predictor_page.py            Page 3: AI predictor placeholder
  services/
    market_data.py               yfinance wrapper
    portfolio_service.py         Pure calculation logic (snapshots, charts)
    price_cache.py               Two-layer cache (memory + SQLite)
  database/
    schema.py                    DDL + migrations (v1→v3)
    repository.py                SQLite CRUD (thread-safe)
  workers/
    data_worker.py               Daemon thread + task queue
  utils/
    formatting.py                Currency, %, quantity formatters
    validation.py                Input validation
    animator.py                  Fade transitions
StockTracker.spec                PyInstaller build spec
.github/workflows/build.yml      CI build for macOS + Windows
requirements.txt                 Runtime dependencies
requirements-build.txt           Build-time dependencies (PyInstaller)
```

---

## Planned / Future Work

### AI Predictor Page (placeholder exists at `app/pages/predictor_page.py`)
- LSTM neural network trained on historical OHLCV data via yfinance
- Multi-step price forecasting: 7-day, 30-day, 90-day horizons
- Confidence bands and trend direction signals (bullish / bearish / neutral)
- Per-holding predictions with one-click refresh
- Likely dependencies: `torch` or `tensorflow`, `scikit-learn`, `numpy`
- Model training could be triggered in the background worker thread

### Portfolio Page — Possible Improvements
- Group lots by symbol with collapsible rows (show total + individual lots)
- Import from CSV (brokerage export)
- Realized P&L tracking when lots are sold

### Dashboard — Possible Improvements
- Date range selector for performance chart (1W / 1M / 3M / YTD)
- Sector/industry breakdown in allocation chart
- Total return since first purchase (annualized)

### Distribution
- Code-sign macOS `.app` bundle (requires Apple Developer ID)
- Windows installer via NSIS or Inno Setup
- Auto-update mechanism

---

## How to Run

```bash
# Development
fish -c "python main.py"

# Build executable locally (requires macOS or Windows)
pip install -r requirements.txt -r requirements-build.txt
pyinstaller StockTracker.spec

# Trigger CI build (produces macOS .app + Windows .exe on GitHub)
git tag v1.0.0
git push origin v1.0.0
```
