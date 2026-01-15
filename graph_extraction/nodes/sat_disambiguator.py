"""
SAT Disambiguator Node - Resolve conflicts via multiple choice questions.

This node presents SAT-style reading comprehension questions to the LLM
to resolve conflicting field values. The question format:

"¿Cuál de las siguientes opciones representa de manera más precisa y completa
el valor del campo '<field_name>'?"

Options include:
- A) <unique_value_1>
- B) <unique_value_2>
- ...
- N) Ninguna de las anteriores

The LLM returns: {"respuesta": "<letter>", "confianza": <0.0-1.0>}
"""

from ..llm_client import call_llm_json
from ..prompts.loader import load_yaml_prompt
from ..state import ExtractionState, SATResult


# JSON schema for SAT response
SAT_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "respuesta": {
            "type": "string",
            "description": "The selected option letter (A, B, C, etc.)"
        },
        "confianza": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
            "description": "Confidence score from 0.0 to 1.0"
        }
    },
    "required": ["respuesta", "confianza"]
}


def disambiguate_sat(state: ExtractionState) -> dict:
    """Resolve conflicts via SAT-style multiple choice questions.

    For each conflicting field:
    1. Load SAT prompt from YAML template
    2. Substitute field-specific placeholders
    3. Call LLM with structured JSON output
    4. Parse response (respuesta, confianza)
    5. Store result in sat_results

    Args:
        state: Current extraction state with:
            - document_text: The source document
            - schema: JSON schema with field definitions
            - conflicting_fields: List of fields needing disambiguation
            - sat_options: Pre-built SAT options for each field

    Returns:
        Dict with sat_results mapping field_name to SATResult
    """
    conflicting_fields = state.get("conflicting_fields", [])

    # If no conflicts, return empty results
    if not conflicting_fields:
        return {"sat_results": {}}

    document_text = state.get("document_text", "")
    schema = state.get("schema", {})
    sat_options = state.get("sat_options", {})
    properties = schema.get("properties", {})

    sat_results: dict[str, SATResult] = {}

    for field_name in conflicting_fields:
        # Get field schema for description
        field_schema = properties.get(field_name, {})
        field_description = field_schema.get("description", "")

        # Get pre-built SAT options
        options = sat_options.get(field_name, [])
        if not options:
            # Skip if no options (shouldn't happen)
            continue

        # Build the SAT prompt
        prompt = load_yaml_prompt("sat_disambiguation.yaml", {
            "document_text": document_text,
            "field_name": field_name,
            "field_description": field_description,
            "options_formatted": "\n".join(options),
        })

        try:
            # Call LLM with structured JSON output
            result = call_llm_json(prompt, SAT_RESPONSE_SCHEMA, temperature=0)

            # Extract and validate response
            respuesta = result.get("respuesta", "").strip().upper()
            confianza = float(result.get("confianza", 0.5))

            # Clamp confidence to valid range
            confianza = max(0.0, min(1.0, confianza))

            sat_results[field_name] = SATResult(
                respuesta=respuesta,
                confianza=confianza,
            )

        except Exception as e:
            # Log error and use fallback
            print(f"Warning: SAT disambiguation failed for {field_name}: {e}")
            # Fallback: use first option with low confidence
            sat_results[field_name] = SATResult(
                respuesta="A",
                confianza=0.3,
            )

    return {"sat_results": sat_results}
