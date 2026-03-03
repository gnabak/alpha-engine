from datetime import datetime, timezone

CURRENCY_SYMBOLS: dict[str, str] = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
    "CAD": "CA$",
    "AUD": "A$",
    "CHF": "CHF ",
    "HKD": "HK$",
}


def format_currency(value: float, currency: str = "USD") -> str:
    """Format a number as currency, e.g. '$1,234.56'."""
    sym = CURRENCY_SYMBOLS.get(currency.upper(), f"{currency} ")
    if value < 0:
        return f"-{sym}{abs(value):,.2f}"
    return f"{sym}{value:,.2f}"


def format_pct(value: float, sign: bool = True) -> str:
    """Format as percentage, e.g. '+2.34%' or '-1.20%'."""
    if sign and value >= 0:
        return f"+{value:.2f}%"
    return f"{value:.2f}%"


def format_pnl(value: float, currency: str = "USD") -> str:
    """Format P&L with sign and currency symbol, e.g. '+$123.45'."""
    sym = CURRENCY_SYMBOLS.get(currency.upper(), f"{currency} ")
    if value >= 0:
        return f"+{sym}{value:,.2f}"
    return f"-{sym}{abs(value):,.2f}"


def format_quantity(qty: float) -> str:
    """Show decimals only if fractional, e.g. '100' vs '0.543200'."""
    if qty == int(qty):
        return f"{int(qty):,}"
    return f"{qty:,.6f}".rstrip("0")


def time_ago(dt_utc: datetime) -> str:
    """Return a human-readable time delta, e.g. '2 minutes ago'."""
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    delta = datetime.now(timezone.utc) - dt_utc
    seconds = int(delta.total_seconds())
    if seconds < 60:
        return f"{seconds}s ago"
    if seconds < 3600:
        mins = seconds // 60
        return f"{mins}m ago"
    if seconds < 86400:
        hours = seconds // 3600
        return f"{hours}h ago"
    days = seconds // 86400
    return f"{days}d ago"
