"""
Layer 2 v2: Single-field SAT reading comprehension extraction.

Replaces passage_sampler.py. No clustering. One LLM call per field.
Uses schema description as the question in SAT reading comprehension style.

Created: 2026-01-14
Updated: 2026-01-14 - Added guided_json support, fixed layer_fusion interface
"""

import json
import logging
from typing import Any

from ..prompts.loader import load_yaml_prompt
from ..llm_client import call_llm

logger = logging.getLogger("graph_extraction.nodes.field_extractor")


def build_field_schema(field_name: str, field_def: dict) -> dict:
    """Build guided_json schema for single field extraction.

    Args:
        field_name: The field key (e.g., "arrendador_edad")
        field_def: Field definition from schema (type, description)

    Returns:
        JSON Schema for vLLM guided decoding
    """
    # Copy field_def to avoid mutation, include only type-relevant keys
    field_schema = {"type": field_def.get("type", "string")}
    if "description" in field_def:
        field_schema["description"] = field_def["description"]

    return {
        "type": "object",
        "properties": {
            field_name: field_schema
        },
        "required": [field_name]
    }


def extract_single_field(
    document_text: str,
    field_name: str,
    field_def: dict,
    use_guided_json: bool = True
) -> Any:
    """
    Extract a single field using SAT reading comprehension prompt.

    Args:
        document_text: Full document text
        field_name: Field key (e.g., "arrendador_edad")
        field_def: Field definition from schema (type, description)
        use_guided_json: Whether to use vLLM guided decoding (default True)

    Returns:
        Extracted value or None
    """
    description = field_def.get("description", field_name)

    # Build prompt from YAML template
    prompt = load_yaml_prompt("field_extraction.yaml", {
        "document_text": document_text,
        "description": description,
        "field_name": field_name,
    })

    # Build guided_json schema for output enforcement
    guided_schema = build_field_schema(field_name, field_def) if use_guided_json else None

    logger.debug(f"Extracting field: {field_name}")
    logger.debug(f"Description: {description}")

    try:
        # Call LLM with guided_json for structured output
        result = call_llm(prompt=prompt, guided_json=guided_schema)

        # Parse response
        parsed = json.loads(result)
        value = parsed.get(field_name)
        logger.info(f"Field {field_name}: {value}")
        return value
    except json.JSONDecodeError as e:
        logger.warning(f"Failed to parse response for {field_name}: {e}")
        return None
    except Exception as e:
        logger.error(f"Error extracting {field_name}: {e}")
        return None


def field_sample(state: dict) -> dict:
    """
    Node function: Extract all fields one at a time.

    Replaces passage_sample in the graph.

    Args:
        state: Dict containing "document_text" and "schema"

    Returns:
        Dict with "passage_extractions" key for layer_fusion compatibility
    """
    document_text = state["document_text"]
    schema = state["schema"]

    # Optional: only extract fields that Layer 1 missed
    # This comes from bulk_sampler via field_samples -> unique_values
    field_samples = state.get("field_samples", {})

    logger.info(f"field_extractor: starting ({len(schema['properties'])} fields)")

    results = {}
    skipped = 0
    extracted = 0

    for field_name, field_def in schema["properties"].items():
        # Check if Layer 1 already extracted this field
        fs = field_samples.get(field_name)
        bulk_value = None
        if fs:
            # FieldSamples can be dataclass or dict
            if hasattr(fs, 'unique_values'):
                unique = fs.unique_values
            else:
                unique = fs.get("unique_values", [])
            bulk_value = unique[0] if unique else None

        # Skip fields Layer 1 already extracted (optimization)
        if bulk_value is not None:
            skipped += 1
            continue

        value = extract_single_field(document_text, field_name, field_def)
        results[field_name] = value
        extracted += 1

    non_null = len([v for v in results.values() if v is not None])
    logger.info(f"field_extractor: extracted {extracted} fields, skipped {skipped}, non-null: {non_null}")

    # Return passage_extractions for layer_fusion compatibility
    return {"passage_extractions": results}
