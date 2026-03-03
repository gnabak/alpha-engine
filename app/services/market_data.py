from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone


class TickerNotFoundError(Exception):
    pass


class NetworkError(Exception):
    pass


class MarketDataError(Exception):
    pass


@dataclass
class PriceEntry:
    symbol: str
    last_close: float
    prev_close: float
    month_open: float
    currency: str
    market_tz: str
    fetched_at: datetime  # UTC-aware


class MarketDataService:
    """
    yfinance wrapper. Stateless. Designed to be called from a background thread.
    All methods lazy-import yfinance to avoid startup cost.
    Uses ticker.history() exclusively — avoids yf.download() whose API changed
    significantly in yfinance 1.x (MultiIndex columns, etc.).
    """

    def fetch_price_data(self, symbol: str) -> PriceEntry:
        """Fetch last_close, prev_close, month_open for a single symbol."""
        import yfinance as yf

        ticker = yf.Ticker(symbol)
        try:
            df = ticker.history(period="10d")
        except Exception as exc:
            raise NetworkError(f"Network error fetching {symbol}: {exc}") from exc

        if df is None or df.empty:
            raise TickerNotFoundError(f"No data found for symbol '{symbol}'")

        # Normalise column names (yfinance may return mixed case)
        df.columns = [str(c).strip() for c in df.columns]
        close_col = next((c for c in df.columns if c.lower() == "close"), None)
        if close_col is None:
            raise MarketDataError(f"No 'Close' column in data for '{symbol}'. Columns: {list(df.columns)}")

        market_tz = self._get_market_tz(ticker)
        df = self._filter_confirmed_closes(df, market_tz)

        if len(df) < 2:
            raise MarketDataError(
                f"Not enough confirmed trading days for '{symbol}' (got {len(df)}). "
                "Market may be closed or symbol has limited history."
            )

        last_close = float(df[close_col].iloc[-1])
        prev_close = float(df[close_col].iloc[-2])
        currency = self._get_currency(ticker)
        month_open = self._fetch_month_open(symbol, market_tz, close_col)

        return PriceEntry(
            symbol=symbol.upper(),
            last_close=last_close,
            prev_close=prev_close,
            month_open=month_open,
            currency=currency,
            market_tz=market_tz,
            fetched_at=datetime.now(timezone.utc),
        )

    def fetch_batch(self, symbols: list[str]) -> dict[str, PriceEntry | Exception]:
        """
        Fetch prices for multiple symbols. Uses individual ticker.history() calls
        for reliability (yf.download MultiIndex behavior changed in v1.x).
        """
        if not symbols:
            return {}
        results: dict[str, PriceEntry | Exception] = {}
        for sym in symbols:
            try:
                results[sym.upper()] = self.fetch_price_data(sym)
            except Exception as exc:
                results[sym.upper()] = exc
        return results

    def validate_ticker(self, symbol: str) -> bool:
        """
        Quick check: does Yahoo Finance know this symbol?
        Tries fetching 5d of history — if we get at least 1 row, it's valid.
        """
        import yfinance as yf

        try:
            df = yf.Ticker(symbol).history(period="5d")
            return df is not None and not df.empty
        except Exception:
            return False

    def _fetch_month_open(self, symbol: str, market_tz: str, close_col: str = "Close") -> float:
        """Fetch the first confirmed close of the current calendar month."""
        import yfinance as yf
        import pytz

        tz = pytz.timezone(market_tz)
        today_local = datetime.now(tz).date()
        month_start = date(today_local.year, today_local.month, 1)
        end_date = today_local + timedelta(days=1)

        try:
            df = yf.Ticker(symbol).history(
                start=month_start.isoformat(),
                end=end_date.isoformat(),
            )
        except Exception:
            return 0.0

        if df is None or df.empty:
            return 0.0

        df.columns = [str(c).strip() for c in df.columns]
        col = next((c for c in df.columns if c.lower() == "close"), close_col)
        df = self._filter_confirmed_closes(df, market_tz)
        if df.empty:
            return 0.0

        return float(df[col].iloc[0])

    def _filter_confirmed_closes(self, df, market_tz: str):
        """
        Remove today's row so we only use confirmed session closes.
        Filters any row whose index date matches today in the exchange's timezone.
        """
        import pytz

        try:
            tz = pytz.timezone(market_tz)
        except Exception:
            tz = pytz.UTC

        today_local = datetime.now(tz).date()

        try:
            if df.index.tz is None:
                import pytz as _pytz
                idx = df.index.tz_localize("UTC").tz_convert(tz)
            else:
                idx = df.index.tz_convert(tz)
            idx_dates = [ts.date() for ts in idx]
        except Exception:
            idx_dates = [ts.date() if hasattr(ts, "date") else ts for ts in df.index]

        mask = [d != today_local for d in idx_dates]
        return df[mask]

    def _get_market_tz(self, ticker) -> str:
        try:
            tz = ticker.fast_info.timezone
            if tz:
                return tz
        except Exception:
            pass
        return "America/New_York"

    def _get_currency(self, ticker) -> str:
        try:
            currency = ticker.fast_info.currency
            if currency:
                return currency.upper()
        except Exception:
            pass
        return "USD"
