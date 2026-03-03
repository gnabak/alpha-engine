from __future__ import annotations

from datetime import datetime, timezone

from app.constants import CACHE_TTL_SECS
from app.database.repository import Repository
from app.services.market_data import PriceEntry


class PriceCache:
    """
    Two-layer cache: in-memory dict (fast) + SQLite (survives restart).
    An entry is fresh if its fetched_at is within CACHE_TTL_SECS of now.
    """

    def __init__(self, repository: Repository, ttl_secs: int = CACHE_TTL_SECS) -> None:
        self._repo = repository
        self._ttl = ttl_secs
        self._memory: dict[str, PriceEntry] = {}
        self._load_from_db()

    def _load_from_db(self) -> None:
        """Populate in-memory cache from DB on startup."""
        rows = self._repo.get_all_price_cache()
        for symbol, row in rows.items():
            entry = self._row_to_entry(row)
            if entry and self._is_entry_fresh(entry):
                self._memory[symbol.upper()] = entry

    def get(self, symbol: str) -> PriceEntry | None:
        sym = symbol.upper()
        entry = self._memory.get(sym)
        if entry and self._is_entry_fresh(entry):
            return entry
        # Try DB fallback (may have been written by a previous session)
        row = self._repo.get_price_cache(sym)
        if row:
            entry = self._row_to_entry(row)
            if entry and self._is_entry_fresh(entry):
                self._memory[sym] = entry
                return entry
        return None

    def get_all_fresh(self) -> dict[str, PriceEntry]:
        """Return all currently fresh in-memory entries."""
        return {sym: e for sym, e in self._memory.items() if self._is_entry_fresh(e)}

    def put(self, entry: PriceEntry) -> None:
        sym = entry.symbol.upper()
        self._memory[sym] = entry
        self._repo.upsert_price_cache(sym, {
            "last_close": entry.last_close,
            "prev_close": entry.prev_close,
            "month_open": entry.month_open,
            "currency": entry.currency,
            "market_tz": entry.market_tz,
            "fetched_at": entry.fetched_at.isoformat(),
        })

    def invalidate(self, symbol: str | None = None) -> None:
        """Invalidate one symbol or all (pass None)."""
        if symbol is None:
            self._memory.clear()
        else:
            self._memory.pop(symbol.upper(), None)

    def is_fresh(self, symbol: str) -> bool:
        return self.get(symbol) is not None

    def _is_entry_fresh(self, entry: PriceEntry) -> bool:
        fetched = entry.fetched_at
        if fetched.tzinfo is None:
            fetched = fetched.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - fetched).total_seconds()
        return age < self._ttl

    @staticmethod
    def _row_to_entry(row: dict) -> PriceEntry | None:
        try:
            fetched_str = row.get("fetched_at", "")
            # Parse ISO-8601 string; handle both 'Z' and '+00:00' suffixes
            fetched_str = fetched_str.replace("Z", "+00:00")
            fetched_at = datetime.fromisoformat(fetched_str)
            if fetched_at.tzinfo is None:
                fetched_at = fetched_at.replace(tzinfo=timezone.utc)
            return PriceEntry(
                symbol=row["symbol"],
                last_close=float(row["last_close"]) if row["last_close"] is not None else 0.0,
                prev_close=float(row["prev_close"]) if row["prev_close"] is not None else 0.0,
                month_open=float(row["month_open"]) if row["month_open"] is not None else 0.0,
                currency=row.get("currency") or "USD",
                market_tz=row.get("market_tz") or "America/New_York",
                fetched_at=fetched_at,
            )
        except Exception:
            return None
