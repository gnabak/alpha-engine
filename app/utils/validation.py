import re

# Covers NYSE/NASDAQ (1-5 alpha), with optional exchange suffix like BRK.B, BTC-USD
SYMBOL_PATTERN = re.compile(r'^[A-Z0-9]{1,6}([\.\-][A-Z0-9]{1,4})?$')


def sanitize_symbol(symbol: str) -> str:
    """Strip whitespace and uppercase the symbol."""
    return symbol.strip().upper()


def validate_symbol_format(symbol: str) -> tuple[bool, str]:
    """
    Check symbol format only (no network call).
    Returns (is_valid, error_message). error_message is '' on success.
    """
    s = sanitize_symbol(symbol)
    if not s:
        return False, "Symbol cannot be empty."
    if len(s) > 10:
        return False, "Symbol is too long (max 10 characters)."
    if not SYMBOL_PATTERN.match(s):
        return False, f"'{s}' is not a valid ticker format."
    return True, ""


def validate_quantity(value: str) -> tuple[bool, float | None]:
    """
    Parse a quantity string to float. Allows commas (e.g. '1,000').
    Returns (is_valid, parsed_float_or_None).
    """
    cleaned = value.strip().replace(",", "")
    if not cleaned:
        return False, None
    try:
        qty = float(cleaned)
    except ValueError:
        return False, None
    if qty <= 0:
        return False, None
    return True, qty
