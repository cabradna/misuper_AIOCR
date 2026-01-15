"""
Single source of truth for value normalization.

This module consolidates the 5 different normalize implementations that
existed across the codebase (bulk_sampler.py, layer_fusion.py, benchmark/*.py).

Use Cases:
- normalize_value(): For storage/output - preserves case, strips whitespace
- normalize_for_comparison(): For equality checks - lowercase for fuzzy matching
"""

from typing import Any


def normalize_value(value: Any) -> str | None:
    """Normalize a value for storage and output.

    This is the primary normalization function. Use for:
    - Preparing extracted values for final output
    - Deduplicating values in conflict resolution
    - Storing values in extraction results

    Rules:
    - None -> None
    - Empty string or whitespace-only -> None
    - Strings: strip whitespace, preserve case
    - Numbers: convert to string (preserve precision)
    - Other: convert to string and strip

    Args:
        value: Any extracted value

    Returns:
        Normalized string or None if empty/null

    Examples:
        >>> normalize_value(None)
        None
        >>> normalize_value("  Juan Perez  ")
        'Juan Perez'
        >>> normalize_value("")
        None
        >>> normalize_value(42)
        '42'
        >>> normalize_value(3.14159)
        '3.14159'
    """
    if value is None:
        return None

    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None

    # Numbers: convert to string, preserve precision
    if isinstance(value, (int, float)):
        return str(value)

    # Fallback: stringify and strip
    result = str(value).strip()
    return result if result else None


def normalize_for_comparison(value: Any) -> str | None:
    """Normalize value for case-insensitive comparison.

    Use this when comparing values for equality or similarity matching.
    Do NOT use for final output (destroys case information).

    This function:
    1. Applies normalize_value() first
    2. Lowercases the result

    Args:
        value: Any value to normalize for comparison

    Returns:
        Lowercase normalized string or None

    Examples:
        >>> normalize_for_comparison("Juan PEREZ")
        'juan perez'
        >>> normalize_for_comparison("  GUATEMALA  ")
        'guatemala'
        >>> normalize_for_comparison(None)
        None
    """
    normalized = normalize_value(value)
    return normalized.lower() if normalized else None
