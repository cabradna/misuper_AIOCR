"""
Bulk Sampler Node - Run extraction N times and accumulate results.

This node executes the bulk extraction prompt N times (configurable, default 3)
and accumulates all samples per field for later conflict resolution.
"""

import logging
from typing import Any

from ..config import config
from ..llm_client import call_llm_json
from ..prompts.loader import load_yaml_prompt, format_fields_from_schema
from ..state import ExtractionState, FieldSamples
from ..utils import normalize_value

logger = logging.getLogger("graph_extraction.nodes.bulk_sampler")


def collapse_to_unique(samples: list[Any]) -> list[str]:
    """Collapse a list of samples to unique non-null values.

    Args:
        samples: List of raw extracted values

    Returns:
        List of unique normalized values (excludes None)
    """
    seen = set()
    unique = []

    for sample in samples:
        normalized = normalize_value(sample)
        if normalized is not None and normalized not in seen:
            seen.add(normalized)
            unique.append(normalized)

    return unique


def build_extraction_prompt(schema: dict, document_text: str) -> str:
    """Build the bulk extraction prompt from YAML template.

    Args:
        schema: JSON Schema with field definitions
        document_text: Pre-extracted document text

    Returns:
        Formatted prompt string
    """
    # Load YAML template and substitute placeholders
    prompt = load_yaml_prompt("bulk_extraction.yaml", {
        "fields_text": format_fields_from_schema(schema),
        "document_text": document_text,
    })

    return prompt


def bulk_sample(state: ExtractionState) -> dict:
    """Run bulk extraction N times, accumulate results per field.

    For each of N extraction runs:
    1. Build the extraction prompt from YAML template
    2. Call LLM with structured JSON output
    3. Store the complete extraction result

    After all runs:
    4. Accumulate values per field
    5. Collapse identical values to get unique_values
    6. Mark fields as unanimous (1 unique) or not

    Args:
        state: Current extraction state with document_text and schema

    Returns:
        Dict with raw_extractions and field_samples
    """
    logger.info("bulk_sampler: entering")

    schema = state.get("schema", {})
    document_text = state.get("document_text", "")
    n_samples = state.get("n_samples", config.n_samples)

    field_names = list(schema.get("properties", {}).keys())
    logger.debug(f"bulk_sampler: {len(field_names)} fields to extract, {n_samples} samples")

    # Build the prompt once (same for all samples)
    prompt = build_extraction_prompt(schema, document_text)

    raw_extractions = []

    # Run extraction N times
    for i in range(n_samples):
        try:
            extracted = call_llm_json(prompt)
            raw_extractions.append(extracted)
            non_null = len([v for v in extracted.values() if v is not None])
            logger.debug(f"bulk_sampler: sample {i+1}/{n_samples} extracted {non_null} non-null fields")
        except Exception as e:
            logger.warning(f"bulk_sampler: sample {i+1}/{n_samples} failed: {e}")
            raw_extractions.append({})

    # Accumulate per field
    field_samples: dict[str, FieldSamples] = {}

    for field_name in field_names:
        # Collect all samples for this field
        samples = [ext.get(field_name) for ext in raw_extractions]

        # Collapse to unique non-null values
        unique = collapse_to_unique(samples)

        # A field is unanimous if there's 0 or 1 unique value
        # (0 unique means all null, 1 unique means all agree)
        is_unanimous = len(unique) <= 1

        field_samples[field_name] = FieldSamples(
            field_name=field_name,
            samples=samples,
            unique_values=unique,
            is_unanimous=is_unanimous,
        )

    # Summary statistics
    total_unanimous = sum(1 for fs in field_samples.values() if fs.is_unanimous)
    total_with_values = sum(1 for fs in field_samples.values() if fs.unique_values)
    logger.info(f"bulk_sampler: completed - {total_with_values}/{len(field_names)} fields with values, {total_unanimous} unanimous")

    return {
        "raw_extractions": raw_extractions,
        "field_samples": field_samples,
    }
