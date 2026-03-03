import sqlite3

SCHEMA_VERSION = 3

_DDL_V1 = """
CREATE TABLE IF NOT EXISTS schema_version (
    version    INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS holdings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol     TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    quantity   REAL    NOT NULL CHECK (quantity > 0),
    added_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS price_cache (
    symbol      TEXT    PRIMARY KEY COLLATE NOCASE,
    last_close  REAL,
    prev_close  REAL,
    month_open  REAL,
    currency    TEXT    DEFAULT 'USD',
    market_tz   TEXT,
    fetched_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS holdings_audit (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol     TEXT    NOT NULL,
    action     TEXT    NOT NULL,
    old_qty    REAL,
    new_qty    REAL,
    changed_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""


def run_migrations(db_path: str) -> None:
    """Create tables and apply any pending version migrations."""
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(_DDL_V1)

        cur = conn.execute("SELECT MAX(version) FROM schema_version")
        row = cur.fetchone()
        current_version = row[0] if row and row[0] is not None else 0

        if current_version < 1:
            conn.execute("INSERT OR IGNORE INTO schema_version (version) VALUES (1)")
            conn.commit()
            current_version = 1

        if current_version < 2:
            _migrate_v2(conn)

        if current_version < 3:
            _migrate_v3(conn)

    finally:
        conn.close()


def _migrate_v2(conn: sqlite3.Connection) -> None:
    """Add purchase_price and purchase_date columns to holdings."""
    for col, typedef in [
        ("purchase_price", "REAL"),
        ("purchase_date",  "TEXT"),
    ]:
        try:
            conn.execute(f"ALTER TABLE holdings ADD COLUMN {col} {typedef}")
        except sqlite3.OperationalError:
            pass  # column already exists
    conn.execute("INSERT OR IGNORE INTO schema_version (version) VALUES (2)")
    conn.commit()


def _migrate_v3(conn: sqlite3.Connection) -> None:
    """Remove UNIQUE constraint on symbol to allow multiple lots per ticker.

    SQLite doesn't support DROP CONSTRAINT, so we recreate the table.
    """
    conn.executescript("""
        ALTER TABLE holdings RENAME TO holdings_old;

        CREATE TABLE holdings (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol         TEXT    NOT NULL COLLATE NOCASE,
            quantity       REAL    NOT NULL CHECK (quantity > 0),
            purchase_price REAL,
            purchase_date  TEXT,
            added_at       TEXT    NOT NULL DEFAULT (datetime('now')),
            updated_at     TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        INSERT INTO holdings (id, symbol, quantity, purchase_price, purchase_date, added_at, updated_at)
            SELECT id, symbol, quantity, purchase_price, purchase_date, added_at, updated_at
            FROM holdings_old;

        DROP TABLE holdings_old;
    """)
    conn.execute("INSERT OR IGNORE INTO schema_version (version) VALUES (3)")
    conn.commit()
