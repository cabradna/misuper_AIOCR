"""
State types for the multi-sample extraction graph.

Defines the TypedDict structure used by LangGraph to track extraction progress.
"""

from dataclasses import dataclass, field
from typing import Any, TypedDict


@dataclass
class FieldSamples:
    """All samples collected for a single field across N extractions."""

    field_name: str
    samples: list[Any] = field(default_factory=list)  # Raw values from each extraction
    unique_values: list[Any] = field(default_factory=list)  # Collapsed unique values
    is_unanimous: bool = False  # True if only 1 unique non-null value


@dataclass
class SATResult:
    """Result from SAT-style disambiguation."""

    respuesta: str  # Selected option letter (A, B, C, etc.)
    confianza: float  # Confidence score 0.0 - 1.0


class ExtractionState(TypedDict, total=False):
    """Full state for the extraction graph.

    Using total=False allows fields to be optional, which is necessary
    for incremental state updates in LangGraph.
    """

    # --- Input (required at invocation) ---
    document_text: str  # Pre-extracted document text (markdown/plaintext)
    schema: dict  # JSON Schema with field definitions
    n_samples: int  # Number of bulk extraction samples (default 3)

    # --- Sampling phase ---
    raw_extractions: list[dict]  # N complete extraction results
    field_samples: dict[str, FieldSamples]  # field_name -> FieldSamples

    # --- Conflict resolution phase ---
    unique_values: dict[str, list]  # field_name -> collapsed unique values
    unanimous_fields: list[str]  # Fields with 1 unique value (accept immediately)
    conflicting_fields: list[str]  # Fields with >1 unique values (need SAT)
    absent_fields: list[str]  # Fields where all samples were null
    sat_options: dict[str, list[str]]  # field_name -> SAT option strings

    # --- Disambiguation phase ---
    sat_results: dict[str, SATResult]  # field_name -> {respuesta, confianza}

    # --- Layer 2: Passage extraction ---
    passage_extractions: dict[str, Any]  # Layer 2 extraction results per field
    passage_clusters: list[dict]  # Clusters with fields and passage info

    # --- Layer fusion ---
    layer_comparison: dict[str, dict]  # Per-field: {outcome, bulk_value, passage_value}
    comparison_summary: dict  # Layer fusion statistics (outcome counts, rates)

    # --- Final output ---
    extracted_data: dict[str, Any]  # Final extracted values
    confidence_scores: dict[str, float]  # Per-field confidence scores
    audit_trail: list[dict]  # Detailed extraction history per field
