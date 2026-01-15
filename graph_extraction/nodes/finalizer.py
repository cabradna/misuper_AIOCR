"""
Finalizer Node - Aggregate results and build audit trail.

This node combines unanimous and disambiguated field values into the
final extraction output, along with confidence scores and audit trail.
"""

from typing import Any

from ..state import ExtractionState, FieldSamples, SATResult


def resolve_sat_answer(
    respuesta: str,
    unique_values: list[str],
    options: list[str]
) -> Any:
    """Convert SAT answer letter to actual value.

    Simplified: only unique values + "Ninguna". No combinations or "Todas".

    Args:
        respuesta: The letter selected (A, B, C, etc.)
        unique_values: List of unique values that were options
        options: Full list of formatted options (for reference)

    Returns:
        The actual value corresponding to the letter, or None for "Ninguna"
    """
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    respuesta = respuesta.strip().upper()

    # Check if it's a valid letter
    if not respuesta or respuesta not in labels:
        # Invalid response, return None
        return None

    idx = labels.index(respuesta)

    # Check if it's one of the value options
    if idx < len(unique_values):
        return unique_values[idx]

    # Check if it's the "Ninguna" option (last option)
    if idx == len(unique_values):
        return None

    # Out of range, return None
    return None


def finalize_results(state: ExtractionState) -> dict:
    """Aggregate results and build audit trail.

    Supports two modes:
    1. Dual-layer mode (if layer_comparison exists): Use fused results
    2. Single-layer mode: Use SAT-based disambiguation

    For dual-layer mode:
    - extracted_data comes from fuse_layers
    - confidence_scores based on agreement/disagreement (placeholder for now)
    - audit_trail includes layer comparison info

    For single-layer mode:
    1. Unanimous fields: use the single unique value, confidence = 1.0
    2. Absent fields: use None, confidence = 1.0 (confident it's not there)
    3. Disambiguated fields: use SAT result value and LLM confidence

    Args:
        state: Current extraction state with all field data

    Returns:
        Dict with:
        - extracted_data: Final extracted values per field
        - confidence_scores: Confidence score per field
        - audit_trail: Detailed extraction history
    """
    # Check if we're in dual-layer mode
    # Use passage_extractions as indicator - only set by passage_sample node in dual-layer graph
    # Don't use layer_comparison truthiness - empty dict {} is falsy but still means dual-layer mode
    if state.get("passage_extractions") is not None:
        return _finalize_dual_layer(state)

    # Original single-layer logic
    field_samples = state.get("field_samples", {})
    unanimous_fields = state.get("unanimous_fields", [])
    conflicting_fields = state.get("conflicting_fields", [])
    absent_fields = state.get("absent_fields", [])
    sat_results = state.get("sat_results", {})
    sat_options = state.get("sat_options", {})
    unique_values = state.get("unique_values", {})

    extracted_data: dict[str, Any] = {}
    confidence_scores: dict[str, float] = {}
    audit_trail: list[dict] = []

    # Process all fields from field_samples
    for field_name, fs in field_samples.items():
        # Handle both FieldSamples objects and dicts
        if isinstance(fs, FieldSamples):
            samples = fs.samples
            field_unique = fs.unique_values
        else:
            samples = fs.get("samples", [])
            field_unique = fs.get("unique_values", [])

        # Determine final value and confidence based on field category
        final_value = None
        confidence = 0.0
        resolution_method = "unknown"

        if field_name in absent_fields:
            # Field not present in document (all samples null)
            final_value = None
            confidence = 1.0  # Confident it's absent
            resolution_method = "absent"

        elif field_name in unanimous_fields:
            # All samples agree
            final_value = field_unique[0] if field_unique else None
            confidence = 1.0  # Full consensus
            resolution_method = "unanimous"

        elif field_name in conflicting_fields:
            # Was disambiguated via SAT
            sat_result = sat_results.get(field_name)
            options = sat_options.get(field_name, [])
            field_uniq = unique_values.get(field_name, field_unique)

            if sat_result:
                if isinstance(sat_result, SATResult):
                    respuesta = sat_result.respuesta
                    confidence = sat_result.confianza
                else:
                    respuesta = sat_result.get("respuesta", "")
                    confidence = sat_result.get("confianza", 0.5)

                final_value = resolve_sat_answer(respuesta, field_uniq, options)
                resolution_method = "sat_disambiguation"
            else:
                # No SAT result available (shouldn't happen)
                final_value = field_unique[0] if field_unique else None
                confidence = 0.5
                resolution_method = "fallback"

        else:
            # Uncategorized field (shouldn't happen, but handle gracefully)
            if field_unique:
                final_value = field_unique[0]
                confidence = 0.5
            resolution_method = "uncategorized"

        extracted_data[field_name] = final_value
        confidence_scores[field_name] = confidence

        # Build audit entry
        audit_entry = {
            "field": field_name,
            "samples": samples,
            "unique_values": field_unique,
            "resolution_method": resolution_method,
            "final_value": final_value,
            "confidence": confidence,
        }

        # Add SAT info if applicable
        if field_name in sat_results:
            sat_result = sat_results[field_name]
            if isinstance(sat_result, SATResult):
                audit_entry["sat_response"] = sat_result.respuesta
                audit_entry["sat_options"] = sat_options.get(field_name, [])
            else:
                audit_entry["sat_response"] = sat_result.get("respuesta")
                audit_entry["sat_options"] = sat_options.get(field_name, [])

        audit_trail.append(audit_entry)

    return {
        "extracted_data": extracted_data,
        "confidence_scores": confidence_scores,
        "audit_trail": audit_trail,
    }


def _finalize_dual_layer(state: ExtractionState) -> dict:
    """Finalize results for dual-layer extraction mode.

    Uses layer_comparison from fuse_layers node.
    Confidence scores are placeholders (1.0) - will be refined after
    collecting empirical data on outcome→accuracy correlation.

    Args:
        state: Extraction state with layer_comparison

    Returns:
        Dict with extracted_data, confidence_scores, audit_trail
    """
    layer_comparison = state.get("layer_comparison", {})
    field_samples = state.get("field_samples", {})
    passage_extractions = state.get("passage_extractions", {})
    passage_clusters = state.get("passage_clusters", [])

    # extracted_data is already set by fuse_layers
    extracted_data = state.get("extracted_data", {})

    # Placeholder confidence scores (all 1.0 for now)
    # Will be refined after empirical analysis
    confidence_scores = {field: 1.0 for field in extracted_data}

    # Build detailed audit trail
    audit_trail = []
    for field_name, comparison in layer_comparison.items():
        # Get Layer 1 samples
        fs = field_samples.get(field_name)
        if fs:
            if isinstance(fs, FieldSamples):
                samples = fs.samples
            else:
                samples = fs.get("samples", [])
        else:
            samples = []

        audit_entry = {
            "field": field_name,
            "resolution_method": "dual_layer",
            "outcome": comparison.get("outcome"),
            "bulk_value": comparison.get("bulk_value"),
            "passage_value": comparison.get("passage_value"),
            "final_value": comparison.get("final_value"),
            "confidence": confidence_scores.get(field_name, 1.0),
            "layer1_samples": samples,
        }
        audit_trail.append(audit_entry)

    # Add summary info
    comparison_summary = state.get("comparison_summary", {})

    return {
        "extracted_data": extracted_data,
        "confidence_scores": confidence_scores,
        "audit_trail": audit_trail,
        "comparison_summary": comparison_summary,
    }
