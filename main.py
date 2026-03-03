"""
Stock Tracker - Entry Point
Run: python main.py
"""

import os
import sys
from pathlib import Path


def get_db_path() -> str:
    """Return the platform-appropriate path for the SQLite database."""
    app_name = "StockTracker"

    if sys.platform == "win32":
        base = os.environ.get("APPDATA", Path.home())
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))

    db_dir = Path(base) / app_name
    db_dir.mkdir(parents=True, exist_ok=True)
    return str(db_dir / "stocks.db")


def main() -> None:
    db_path = get_db_path()

    # Run schema migrations before starting the UI
    from app.database.schema import run_migrations
    run_migrations(db_path)

    from app.application import Application
    app = Application(db_path)
    app.mainloop()


if __name__ == "__main__":
    main()
