"""
LangGraph StateGraph definition for multi-sample extraction.

This module provides two graph architectures:

1. build_extraction_graph() - Original single-layer with SAT disambiguation
   Nodes: initialize → bulk_sample → resolve_conflicts → [disambiguate_sat] → finalize

2. build_dual_layer_graph() - Dual-layer extraction (Layer 1 + Layer 2)
   Nodes: initialize → bulk_sample → passage_sample → fuse_layers → finalize

   Layer 1 (bulk): Full document context, may miss buried values
   Layer 2 (passage): Schema-driven passage retrieval, focused context
   Fusion: Compare layers, track agreements/disagreements
"""

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from .state import ExtractionState, FieldSamples


def initialize(state: ExtractionState) -> dict:
    """Initialize extraction state with empty containers.

    Note: PDF/OCR text extraction is out of scope for this phase.
    The graph receives pre-extracted document text as input.
    """
    schema = state.get("schema", {})
    field_names = list(schema.get("properties", {}).keys())

    return {
        "raw_extractions": [],
        "field_samples": {
            fn: FieldSamples(field_name=fn, samples=[], unique_values=[], is_unanimous=False)
            for fn in field_names
        },
        "unique_values": {},
        "unanimous_fields": [],
        "conflicting_fields": [],
        "absent_fields": [],
        "sat_options": {},
        "sat_results": {},
        # Layer 2 fields
        "passage_extractions": {},
        "passage_clusters": [],
        "layer_comparison": {},
        "comparison_summary": {},
        # Output
        "extracted_data": {},
        "confidence_scores": {},
        "audit_trail": [],
    }


def has_conflicts(state: ExtractionState) -> str:
    """Route based on whether there are conflicts to resolve."""
    conflicting_fields = state.get("conflicting_fields", [])
    if conflicting_fields:
        return "disambiguate_sat"
    return "finalize"


def build_extraction_graph(checkpointer=None) -> StateGraph:
    """Construct the LangGraph multi-sample extraction workflow.

    Args:
        checkpointer: Optional checkpointer for state persistence.
                     If None, uses MemorySaver.

    Returns:
        Compiled StateGraph ready for invocation.
    """
    # Import nodes here to avoid circular imports
    from .nodes import bulk_sample, resolve_conflicts, disambiguate_sat, finalize_results

    builder = StateGraph(ExtractionState)

    # Add nodes
    builder.add_node("initialize", initialize)
    builder.add_node("bulk_sample", bulk_sample)
    builder.add_node("resolve_conflicts", resolve_conflicts)
    builder.add_node("disambiguate_sat", disambiguate_sat)
    builder.add_node("finalize", finalize_results)

    # Define edges
    builder.add_edge(START, "initialize")
    builder.add_edge("initialize", "bulk_sample")
    builder.add_edge("bulk_sample", "resolve_conflicts")

    # Conditional: disambiguate if conflicts exist, else go to finalize
    builder.add_conditional_edges(
        "resolve_conflicts",
        has_conflicts,
        {
            "disambiguate_sat": "disambiguate_sat",
            "finalize": "finalize",
        }
    )

    builder.add_edge("disambiguate_sat", "finalize")
    builder.add_edge("finalize", END)

    # Add checkpointing for persistence
    memory = checkpointer or MemorySaver()

    return builder.compile(checkpointer=memory)


def build_dual_layer_graph(checkpointer=None) -> StateGraph:
    """Construct the dual-layer extraction workflow (v1 - cluster-based).

    This implements the dual-layer architecture:
    - Layer 1 (bulk_sample): Full document extraction
    - Layer 2 (passage_sample): Schema-driven passage extraction (cluster-based)
    - Fusion (fuse_layers): Compare layers, select final values

    Flow:
        initialize → bulk_sample → passage_sample → fuse_layers → finalize

    Args:
        checkpointer: Optional checkpointer for state persistence.
                     If None, uses MemorySaver.

    Returns:
        Compiled StateGraph ready for invocation.
    """
    from .nodes import bulk_sample, passage_sample, fuse_layers, finalize_results

    builder = StateGraph(ExtractionState)

    # Add nodes
    builder.add_node("initialize", initialize)
    builder.add_node("bulk_sample", bulk_sample)
    builder.add_node("passage_sample", passage_sample)
    builder.add_node("fuse_layers", fuse_layers)
    builder.add_node("finalize", finalize_results)

    # Define edges - sequential flow
    builder.add_edge(START, "initialize")
    builder.add_edge("initialize", "bulk_sample")
    builder.add_edge("bulk_sample", "passage_sample")
    builder.add_edge("passage_sample", "fuse_layers")
    builder.add_edge("fuse_layers", "finalize")
    builder.add_edge("finalize", END)

    # Add checkpointing for persistence
    memory = checkpointer or MemorySaver()

    return builder.compile(checkpointer=memory)


def build_dual_layer_v2_graph(checkpointer=None) -> StateGraph:
    """Construct the dual-layer extraction workflow (v2 - single-field SAT).

    This implements the improved dual-layer architecture:
    - Layer 1 (bulk_sample): Full document extraction
    - Layer 2 (field_sample): Single-field SAT reading comprehension (no clustering)
    - Fusion (fuse_layers): Compare layers, select final values

    Layer 2 v2 improvements over v1:
    - One LLM call per field (no clustering ambiguity)
    - SAT reading comprehension style prompts
    - Uses schema description as the question
    - guided_json for output schema enforcement
    - Only extracts fields Layer 1 missed (optimization)

    Flow:
        initialize → bulk_sample → field_sample → fuse_layers → finalize

    Args:
        checkpointer: Optional checkpointer for state persistence.
                     If None, uses MemorySaver.

    Returns:
        Compiled StateGraph ready for invocation.
    """
    from .nodes import bulk_sample, field_sample, fuse_layers, finalize_results

    builder = StateGraph(ExtractionState)

    # Add nodes
    builder.add_node("initialize", initialize)
    builder.add_node("bulk_sample", bulk_sample)
    builder.add_node("field_sample", field_sample)  # v2: single-field SAT extraction
    builder.add_node("fuse_layers", fuse_layers)
    builder.add_node("finalize", finalize_results)

    # Define edges - sequential flow
    builder.add_edge(START, "initialize")
    builder.add_edge("initialize", "bulk_sample")
    builder.add_edge("bulk_sample", "field_sample")
    builder.add_edge("field_sample", "fuse_layers")
    builder.add_edge("fuse_layers", "finalize")
    builder.add_edge("finalize", END)

    # Add checkpointing for persistence
    memory = checkpointer or MemorySaver()

    return builder.compile(checkpointer=memory)
