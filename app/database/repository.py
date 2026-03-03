import sqlite3
import threading
from typing import Optional


def _row_to_dict(cursor: sqlite3.Cursor, row: tuple) -> dict:
    return {col[0]: row[i] for i, col in enumerate(cursor.description)}


class Repository:
    """
    SQLite persistence layer. Thread-safe writes via a lock.
    All public methods open and close their own cursor.
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        # Enable WAL mode for better concurrent access
        conn = self._connect()
        conn.execute("PRAGMA journal_mode=WAL")
        conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ---- Holdings --------------------------------------------------------

    def get_all_holdings(self) -> list[dict]:
        conn = self._connect()
        try:
            cur = conn.execute(
                "SELECT id, symbol, quantity, purchase_price, purchase_date, added_at, updated_at "
                "FROM holdings ORDER BY symbol"
            )
            return [dict(row) for row in cur.fetchall()]
        finally:
            conn.close()

    def get_holding_by_id(self, holding_id: int) -> Optional[dict]:
        conn = self._connect()
        try:
            cur = conn.execute(
                "SELECT id, symbol, quantity, purchase_price, purchase_date, added_at, updated_at "
                "FROM holdings WHERE id = ?",
                (holding_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_holding_by_symbol(self, symbol: str) -> Optional[dict]:
        conn = self._connect()
        try:
            cur = conn.execute(
                "SELECT id, symbol, quantity, purchase_price, purchase_date, added_at, updated_at "
                "FROM holdings WHERE symbol = ?",
                (symbol.upper(),),
            )
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def add_holding(
        self,
        symbol: str,
        quantity: float,
        purchase_price: float | None = None,
        purchase_date: str | None = None,
    ) -> int:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    "INSERT INTO holdings (symbol, quantity, purchase_price, purchase_date) "
                    "VALUES (?, ?, ?, ?)",
                    (symbol.upper(), quantity, purchase_price, purchase_date),
                )
                conn.execute(
                    "INSERT INTO holdings_audit (symbol, action, new_qty) VALUES (?, 'ADD', ?)",
                    (symbol.upper(), quantity),
                )
                conn.commit()
                return cur.lastrowid
            finally:
                conn.close()

    def update_holding_quantity(self, symbol: str, quantity: float) -> None:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    "SELECT quantity FROM holdings WHERE symbol = ?", (symbol.upper(),)
                )
                row = cur.fetchone()
                old_qty = row["quantity"] if row else None
                conn.execute(
                    "UPDATE holdings SET quantity = ?, updated_at = datetime('now') WHERE symbol = ?",
                    (quantity, symbol.upper()),
                )
                conn.execute(
                    "INSERT INTO holdings_audit (symbol, action, old_qty, new_qty) VALUES (?, 'EDIT', ?, ?)",
                    (symbol.upper(), old_qty, quantity),
                )
                conn.commit()
            finally:
                conn.close()

    def update_holding_quantity_by_id(self, holding_id: int, quantity: float) -> None:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    "SELECT symbol, quantity FROM holdings WHERE id = ?", (holding_id,)
                )
                row = cur.fetchone()
                if not row:
                    return
                old_qty = row["quantity"]
                symbol = row["symbol"]
                conn.execute(
                    "UPDATE holdings SET quantity = ?, updated_at = datetime('now') WHERE id = ?",
                    (quantity, holding_id),
                )
                conn.execute(
                    "INSERT INTO holdings_audit (symbol, action, old_qty, new_qty) VALUES (?, 'EDIT', ?, ?)",
                    (symbol, old_qty, quantity),
                )
                conn.commit()
            finally:
                conn.close()

    def remove_holding(self, symbol: str) -> None:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    "SELECT quantity FROM holdings WHERE symbol = ?", (symbol.upper(),)
                )
                row = cur.fetchone()
                old_qty = row["quantity"] if row else None
                conn.execute("DELETE FROM holdings WHERE symbol = ?", (symbol.upper(),))
                conn.execute(
                    "INSERT INTO holdings_audit (symbol, action, old_qty) VALUES (?, 'REMOVE', ?)",
                    (symbol.upper(), old_qty),
                )
                conn.commit()
            finally:
                conn.close()

    def remove_holding_by_id(self, holding_id: int) -> None:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    "SELECT symbol, quantity FROM holdings WHERE id = ?", (holding_id,)
                )
                row = cur.fetchone()
                if not row:
                    return
                symbol = row["symbol"]
                old_qty = row["quantity"]
                conn.execute("DELETE FROM holdings WHERE id = ?", (holding_id,))
                conn.execute(
                    "INSERT INTO holdings_audit (symbol, action, old_qty) VALUES (?, 'REMOVE', ?)",
                    (symbol, old_qty),
                )
                conn.commit()
            finally:
                conn.close()

    # ---- Price Cache -----------------------------------------------------

    def upsert_price_cache(self, symbol: str, data: dict) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO price_cache
                        (symbol, last_close, prev_close, month_open, currency, market_tz, fetched_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        symbol.upper(),
                        data.get("last_close"),
                        data.get("prev_close"),
                        data.get("month_open"),
                        data.get("currency", "USD"),
                        data.get("market_tz"),
                        data.get("fetched_at"),
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def get_price_cache(self, symbol: str) -> Optional[dict]:
        conn = self._connect()
        try:
            cur = conn.execute(
                "SELECT * FROM price_cache WHERE symbol = ?", (symbol.upper(),)
            )
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_all_price_cache(self) -> dict[str, dict]:
        conn = self._connect()
        try:
            cur = conn.execute("SELECT * FROM price_cache")
            return {row["symbol"]: dict(row) for row in cur.fetchall()}
        finally:
            conn.close()

    def delete_price_cache(self, symbol: str) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("DELETE FROM price_cache WHERE symbol = ?", (symbol.upper(),))
                conn.commit()
            finally:
                conn.close()
