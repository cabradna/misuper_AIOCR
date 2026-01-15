"""
Passage Sampler Node - Schema-driven passage extraction (Layer 2).

This node implements Layer 2 of the dual-layer extraction architecture:
1. Extract keywords from field names (schema-driven, no hardcoding)
2. Search document for keyword matches
3. Cluster nearby matches into passages (organic grouping)
4. Extract fields from focused passages (~800 chars vs 14K full doc)

Design principles:
- Schema is the source of truth (field names ARE the keywords)
- Grouping emerges from document structure (no hardcoded patterns)
- Focused context improves model attention
"""

import logging
import re
from statistics import median
from typing import Any

from ..config import config
from ..llm_client import call_llm_json
from ..prompts.loader import load_yaml_prompt, format_fields_from_schema
from ..state import ExtractionState

logger = logging.getLogger("graph_extraction.nodes.passage_sampler")


# Configuration
CLUSTER_THRESHOLD = 600  # chars - positions within this distance form same cluster
PASSAGE_WINDOW = 400  # chars on each side of cluster center (800 total)


def extract_search_terms(field_name: str) -> list[str]:
    """Extract search terms from field name.

    Schema-driven: field names ARE the keywords. No NLP, no stopwords.
    Example: "propiedad_numero" -> ["propiedad", "numero"]

    Args:
        field_name: The field name (e.g., "propiedad_numero")

    Returns:
        List of unique search terms from field name parts
    """
    terms = []
    seen = set()

    for part in field_name.split("_"):
        normalized = part.lower().strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            terms.append(normalized)

    return terms


def search_document(document: str, terms: list[str], min_matches: int = 1) -> list[int]:
    """Search document for keyword matches, return match positions.

    Args:
        document: Full document text
        terms: List of search terms
        min_matches: Minimum unique terms that must match to return positions

    Returns:
        List of character positions where matches were found
    """
    positions = []
    terms_matched = 0

    for term in terms:
        # Case-insensitive search
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        term_matches = list(pattern.finditer(document))
        if term_matches:
            terms_matched += 1
            for match in term_matches:
                positions.append(match.start())

    # Only return positions if enough unique terms matched
    if terms_matched >= min_matches:
        return positions
    return []


def cluster_by_proximity(
    field_positions: dict[str, int],
    threshold: int = CLUSTER_THRESHOLD
) -> list[dict]:
    """Group fields whose match positions are within threshold.

    This implements organic grouping - fields that naturally appear
    near each other in the document are extracted together.

    Args:
        field_positions: Dict of field_name -> median match position
        threshold: Maximum distance between positions to form cluster

    Returns:
        List of clusters, each with 'fields' and 'center' keys
    """
    if not field_positions:
        return []

    # Sort by position
    sorted_fields = sorted(field_positions.items(), key=lambda x: x[1])

    clusters = []
    current_cluster = {"fields": [], "positions": []}

    for field, pos in sorted_fields:
        if not current_cluster["positions"]:
            # First field starts a new cluster
            current_cluster["fields"].append(field)
            current_cluster["positions"].append(pos)
        elif pos - current_cluster["positions"][-1] <= threshold:
            # Within threshold, add to current cluster
            current_cluster["fields"].append(field)
            current_cluster["positions"].append(pos)
        else:
            # Too far, finalize current cluster and start new one
            clusters.append({
                "fields": current_cluster["fields"],
                "center": int(median(current_cluster["positions"])),
            })
            current_cluster = {"fields": [field], "positions": [pos]}

    # Don't forget last cluster
    if current_cluster["fields"]:
        clusters.append({
            "fields": current_cluster["fields"],
            "center": int(median(current_cluster["positions"])),
        })

    return clusters


def extract_passage(document: str, center: int, window: int = PASSAGE_WINDOW) -> str:
    """Extract a passage window around a center position.

    Args:
        document: Full document text
        center: Center character position
        window: Characters on each side of center

    Returns:
        Extracted passage text
    """
    start = max(0, center - window)
    end = min(len(document), center + window)
    return document[start:end]


def build_passage_prompt(passage: str, fields_schema: dict) -> str:
    """Build extraction prompt for a focused passage.

    Uses YAML template + format_fields_from_schema (consistent with Layer 1).

    Args:
        passage: The focused passage text (~800 chars)
        fields_schema: Dict of field definitions (field_name -> schema)

    Returns:
        Formatted prompt string
    """
    # format_fields_from_schema expects {"properties": ...} structure
    prompt = load_yaml_prompt("passage_extraction.yaml", {
        "fields_text": format_fields_from_schema({"properties": fields_schema}),
        "passage_text": passage,
    })

    return prompt


def passage_sample(state: ExtractionState) -> dict:
    """Schema-driven passage extraction (Layer 2).

    Algorithm:
    1. For each field, extract keywords from its name (e.g., propiedad_numero -> [propiedad, numero])
    2. Search document for keyword matches
    3. Cluster nearby matches into passages
    4. Extract fields from focused passages

    This runs independently of Layer 1 (bulk_sample) and provides
    a second extraction with different failure mode.

    Args:
        state: Current extraction state with document_text and schema

    Returns:
        Dict with passage_extractions and passage_clusters
    """
    logger.info("passage_sampler: entering")

    schema = state.get("schema", {})
    document_text = state.get("document_text", "")
    properties = schema.get("properties", {})

    logger.debug(f"Schema has {len(properties)} fields, document is {len(document_text)} chars")

    # Step 1: Find match positions for each field
    field_positions: dict[str, int] = {}
    field_keywords: dict[str, list[str]] = {}  # For debugging

    for field_name, field_schema in properties.items():
        terms = extract_search_terms(field_name)
        field_keywords[field_name] = terms

        positions = search_document(document_text, terms)
        if positions:
            # Use median position as anchor for this field
            field_positions[field_name] = int(median(positions))
            logger.debug(f"Field '{field_name}': terms={terms}, matches={len(positions)}, median_pos={field_positions[field_name]}")
        else:
            logger.debug(f"Field '{field_name}': terms={terms}, NO MATCHES")

    logger.info(f"Step 1 complete: {len(field_positions)}/{len(properties)} fields found matches")

    # Step 2: Cluster fields by position proximity
    clusters = cluster_by_proximity(field_positions, CLUSTER_THRESHOLD)

    logger.info(f"Step 2 complete: {len(clusters)} clusters formed")
    for i, cluster in enumerate(clusters):
        logger.debug(f"Cluster {i}: fields={cluster['fields']}, center={cluster['center']}")

    # Track which fields were clustered
    clustered_fields = set()
    for cluster in clusters:
        clustered_fields.update(cluster["fields"])

    # Step 3: Extract from each passage cluster
    passage_extractions: dict[str, Any] = {}
    passage_clusters_info = []  # For audit trail

    for i, cluster in enumerate(clusters):
        cluster_fields = cluster["fields"]
        center = cluster["center"]

        # Extract passage window
        passage = extract_passage(document_text, center, PASSAGE_WINDOW)
        logger.debug(f"Cluster {i} passage ({len(passage)} chars): {passage[:200]}...")

        # Build schema subset for just these fields
        cluster_schema = {f: properties[f] for f in cluster_fields}

        try:
            # Build prompt and call LLM
            prompt = build_passage_prompt(passage, cluster_schema)
            logger.debug(f"Cluster {i} prompt ({len(prompt)} chars): {prompt[:500]}...")

            result = call_llm_json(prompt)
            logger.debug(f"Cluster {i} LLM result: {result}")

            # Store results for each field in cluster
            for field in cluster_fields:
                value = result.get(field)
                passage_extractions[field] = value
                logger.debug(f"Field '{field}' extracted: {value}")

            # Record cluster info
            passage_clusters_info.append({
                "fields": cluster_fields,
                "center": center,
                "passage_length": len(passage),
                "extraction_success": True,
            })

        except Exception as e:
            logger.warning(f"Passage extraction failed for cluster {cluster_fields}: {e}")
            # Mark all fields in cluster as null
            for field in cluster_fields:
                passage_extractions[field] = None

            passage_clusters_info.append({
                "fields": cluster_fields,
                "center": center,
                "passage_length": len(passage),
                "extraction_success": False,
                "error": str(e),
            })

    # Step 4: Fields that weren't clustered get null
    unclustered_count = 0
    for field_name in properties:
        if field_name not in passage_extractions:
            passage_extractions[field_name] = None
            unclustered_count += 1

    if unclustered_count > 0:
        logger.info(f"Step 4: {unclustered_count} fields had no matches, set to null")

    # Summary
    non_null_count = sum(1 for v in passage_extractions.values() if v is not None)
    logger.info(f"passage_sampler: exiting with {non_null_count}/{len(passage_extractions)} non-null fields")

    return {
        "passage_extractions": passage_extractions,
        "passage_clusters": passage_clusters_info,
    }
