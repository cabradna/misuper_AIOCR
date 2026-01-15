"""
Layer Fusion Node - Compare Layer 1 and Layer 2 extraction results.

This node implements the fusion stage of dual-layer extraction:
- Compares bulk_extractions (Layer 1) with passage_extractions (Layer 2)
- Classifies each field outcome: AGREEMENT, DISAGREEMENT, etc.
- Tracks outcome distribution for later analysis

Design principles:
- Track outcomes, don't assign confidence scores (collect data first)
- Orthogonal failure modes provide meaningful signal
- Agreements are more reliable than single-source extractions
"""

from typing import Any

from ..state import ExtractionState


# Outcome types for layer comparison
AGREEMENT = "AGREEMENT"           # Both layers agree (same non-null value)
DISAGREEMENT = "DISAGREEMENT"     # Both layers have different non-null values
BULK_ONLY = "BULK_ONLY"           # Layer 1 found value, Layer 2 null
PASSAGE_ONLY = "PASSAGE_ONLY"     # Layer 2 found value, Layer 1 null
BOTH_ABSENT = "BOTH_ABSENT"       # Both layers returned null


def normalize_for_comparison(value: Any) -> str | None:
    """Normalize a value for comparison between layers.

    Args:
        value: Any extracted value

    Returns:
        Normalized string or None
    """
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped.lower() if stripped else None
    return str(value).strip().lower()


def values_match(v1: Any, v2: Any) -> bool:
    """Check if two values match (case-insensitive, whitespace-normalized).

    Args:
        v1: First value
        v2: Second value

    Returns:
        True if values match
    """
    n1 = normalize_for_comparison(v1)
    n2 = normalize_for_comparison(v2)

    if n1 is None and n2 is None:
        return True
    if n1 is None or n2 is None:
        return False
    return n1 == n2


def classify_outcome(bulk_value: Any, passage_value: Any) -> str:
    """Classify the outcome type for a field based on both layer results.

    Args:
        bulk_value: Value from Layer 1 (bulk extraction)
        passage_value: Value from Layer 2 (passage extraction)

    Returns:
        One of: AGREEMENT, DISAGREEMENT, BULK_ONLY, PASSAGE_ONLY, BOTH_ABSENT
    """
    bulk_norm = normalize_for_comparison(bulk_value)
    passage_norm = normalize_for_comparison(passage_value)

    bulk_has_value = bulk_norm is not None
    passage_has_value = passage_norm is not None

    if bulk_has_value and passage_has_value:
        if bulk_norm == passage_norm:
            return AGREEMENT
        else:
            return DISAGREEMENT
    elif bulk_has_value:
        return BULK_ONLY
    elif passage_has_value:
        return PASSAGE_ONLY
    else:
        return BOTH_ABSENT


def select_final_value(
    bulk_value: Any,
    passage_value: Any,
    outcome: str
) -> Any:
    """Select the final value based on outcome type.

    Current strategy (simple):
    - AGREEMENT: Use either (they're the same)
    - DISAGREEMENT: Use bulk (conservative, flag for review)
    - BULK_ONLY: Use bulk
    - PASSAGE_ONLY: Use passage (recovered)
    - BOTH_ABSENT: null

    Note: This may be refined after collecting empirical data.

    Args:
        bulk_value: Value from Layer 1
        passage_value: Value from Layer 2
        outcome: The classified outcome type

    Returns:
        The selected final value
    """
    if outcome == AGREEMENT:
        # Both agree, use bulk (original form, not normalized)
        return bulk_value
    elif outcome == DISAGREEMENT:
        # Conservative: use bulk, but this should be flagged
        return bulk_value
    elif outcome == BULK_ONLY:
        return bulk_value
    elif outcome == PASSAGE_ONLY:
        return passage_value
    else:  # BOTH_ABSENT
        return None


def fuse_layers(state: ExtractionState) -> dict:
    """Compare Layer 1 and Layer 2 results, classify outcomes.

    For each field:
    1. Get values from both layers
    2. Classify outcome (AGREEMENT, DISAGREEMENT, etc.)
    3. Select final value based on outcome
    4. Record comparison for analysis

    Args:
        state: Current extraction state with bulk and passage extractions

    Returns:
        Dict with layer_comparison, extracted_data, and outcome counts
    """
    schema = state.get("schema", {})
    properties = schema.get("properties", {})
    field_names = list(properties.keys())

    # Get results from both layers
    # Layer 1: from field_samples (bulk extraction)
    field_samples = state.get("field_samples", {})
    # Layer 2: from passage_extractions
    passage_extractions = state.get("passage_extractions", {})

    layer_comparison = {}
    extracted_data = {}

    # Count outcomes for summary
    outcome_counts = {
        AGREEMENT: 0,
        DISAGREEMENT: 0,
        BULK_ONLY: 0,
        PASSAGE_ONLY: 0,
        BOTH_ABSENT: 0,
    }

    for field_name in field_names:
        # Get Layer 1 value (from field_samples unique_values)
        fs = field_samples.get(field_name)
        if fs:
            # FieldSamples can be dataclass or dict
            if hasattr(fs, 'unique_values'):
                unique = fs.unique_values
            else:
                unique = fs.get("unique_values", [])
            bulk_value = unique[0] if unique else None
        else:
            bulk_value = None

        # Get Layer 2 value
        passage_value = passage_extractions.get(field_name)

        # Classify outcome
        outcome = classify_outcome(bulk_value, passage_value)
        outcome_counts[outcome] += 1

        # Select final value
        final_value = select_final_value(bulk_value, passage_value, outcome)

        # Record comparison
        layer_comparison[field_name] = {
            "outcome": outcome,
            "bulk_value": bulk_value,
            "passage_value": passage_value,
            "final_value": final_value,
        }

        extracted_data[field_name] = final_value

    # Build summary for audit trail
    comparison_summary = {
        "total_fields": len(field_names),
        "outcome_counts": outcome_counts,
        "agreement_rate": outcome_counts[AGREEMENT] / len(field_names) if field_names else 0,
        "disagreement_fields": [
            f for f, c in layer_comparison.items()
            if c["outcome"] == DISAGREEMENT
        ],
        "recovered_fields": [
            f for f, c in layer_comparison.items()
            if c["outcome"] == PASSAGE_ONLY
        ],
    }

    return {
        "layer_comparison": layer_comparison,
        "extracted_data": extracted_data,
        "comparison_summary": comparison_summary,
    }
