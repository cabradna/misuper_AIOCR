"""
Conflict Resolver Node - Detect unanimous vs conflicting fields.

This node analyzes the samples collected for each field and determines:
- Unanimous fields: All samples agree (1 unique value)
- Conflicting fields: Samples disagree (>1 unique values)
- Absent fields: All samples were null (field not in document)

For conflicting fields, it builds SAT-style options for disambiguation.
"""

from ..state import ExtractionState, FieldSamples


def build_sat_options(unique_values: list[str]) -> list[str]:
    """Build SAT-style options from unique values.

    Options format:
    - A) <value_1>
    - B) <value_2>
    - ...
    - N) Ninguna de las anteriores

    No combinations or "Todas" — the question wording "más precisa y completa"
    guides the LLM to prefer the most complete answer naturally.

    Args:
        unique_values: List of unique extracted values

    Returns:
        List of formatted option strings
    """
    options = []
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    # Add each unique value as an option
    for i, val in enumerate(unique_values):
        if i >= len(labels) - 1:
            # Reserve last label for "Ninguna"
            break
        options.append(f"{labels[i]}) {val}")

    # Add "none of the above" as final option
    ninguna_label = labels[len(options)]
    options.append(f"{ninguna_label}) Ninguna de las anteriores")

    return options


def resolve_conflicts(state: ExtractionState) -> dict:
    """Collapse values, detect conflicts, build SAT options.

    For each field:
    1. Check if all samples were null → absent field
    2. Check if only 1 unique value → unanimous field
    3. If multiple unique values → conflicting field, build SAT options

    Args:
        state: Current extraction state with field_samples

    Returns:
        Dict with:
        - unique_values: field_name → list of unique values
        - unanimous_fields: list of field names with consensus
        - conflicting_fields: list of field names needing SAT
        - absent_fields: list of field names not in document
        - sat_options: field_name → list of SAT option strings
    """
    field_samples = state.get("field_samples", {})

    unique_values: dict[str, list] = {}
    unanimous_fields: list[str] = []
    conflicting_fields: list[str] = []
    absent_fields: list[str] = []
    sat_options: dict[str, list[str]] = {}

    for field_name, fs in field_samples.items():
        # Handle both FieldSamples objects and dicts (for flexibility)
        if isinstance(fs, FieldSamples):
            field_unique = fs.unique_values
            is_unanimous = fs.is_unanimous
        else:
            # Dict fallback
            field_unique = fs.get("unique_values", [])
            is_unanimous = fs.get("is_unanimous", len(field_unique) <= 1)

        unique_values[field_name] = field_unique

        # Categorize the field
        if len(field_unique) == 0:
            # All samples were null → field is absent from document
            absent_fields.append(field_name)
        elif is_unanimous or len(field_unique) == 1:
            # All samples agree on the same value
            unanimous_fields.append(field_name)
        else:
            # Multiple different values → needs SAT disambiguation
            conflicting_fields.append(field_name)
            sat_options[field_name] = build_sat_options(field_unique)

    return {
        "unique_values": unique_values,
        "unanimous_fields": unanimous_fields,
        "conflicting_fields": conflicting_fields,
        "absent_fields": absent_fields,
        "sat_options": sat_options,
    }
