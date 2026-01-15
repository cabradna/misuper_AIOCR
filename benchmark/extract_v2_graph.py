"""
Benchmark v2.0 Graph Extraction Script

Graph-based extraction using LangGraph reasoning engine.
Follows extract_v2.py pattern exactly for apples-to-apples comparison.

Usage:
    # First start vLLM server, then:
    python extract_v2_graph.py --model qwen3-4b --save
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from graph_extraction.graph import build_extraction_graph
from graph_extraction.config import GraphConfig


# Paths (relative to project root) - SAME AS extract_v2.py
PROJECT_ROOT = Path(__file__).parent.parent
DOCUMENT_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_LT_MASAGUA.md"
GROUND_TRUTH_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_ground_truth.json"
SCHEMA_PATH = PROJECT_ROOT / "graph_extraction" / "schemas" / "minuta_schema.json"
RESULTS_DIR = PROJECT_ROOT / "benchmark" / "results-v2"


def load_document() -> str:
    """Load the source document (markdown). SAME AS extract_v2.py."""
    with open(DOCUMENT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def load_ground_truth() -> dict:
    """Load the ground truth JSON. SAME AS extract_v2.py."""
    with open(GROUND_TRUTH_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Remove _meta key
    return {k: v for k, v in data.items() if not k.startswith("_")}


def load_schema() -> dict:
    """Load the extraction schema. SAME AS extract_v2.py."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_value(value: Any) -> Any:
    """Normalize a value for comparison. SAME AS extract_v2.py."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    # String normalization
    return str(value).lower().strip()


def score_extraction(extracted: dict, ground_truth: dict) -> dict:
    """
    Score extracted fields against ground truth.
    SAME AS extract_v2.py for consistent comparison.
    """
    fields_correct = 0
    fields_total = 0
    fields_extracted = 0
    hallucinations = 0
    field_details = {}

    for field, expected in ground_truth.items():
        got = extracted.get(field)
        norm_expected = normalize_value(expected)
        norm_got = normalize_value(got)

        if got is not None:
            fields_extracted += 1

        if norm_expected is None:
            # Field not in ground truth
            if norm_got is not None:
                hallucinations += 1
                field_details[field] = {"status": "hallucination", "got": got}
            continue

        # Scorable field
        fields_total += 1

        # Compare: exact match first, then fallbacks
        if norm_expected == norm_got:
            fields_correct += 1
            field_details[field] = {"status": "correct", "expected": expected, "got": got}
        else:
            matched = False

            # Try numeric comparison
            if isinstance(norm_expected, (int, float)):
                try:
                    if float(norm_got) == norm_expected:
                        fields_correct += 1
                        field_details[field] = {"status": "correct", "expected": expected, "got": got}
                        matched = True
                except (ValueError, TypeError):
                    pass

            # Try containment check for strings (if expected is contained in got, or vice versa)
            if not matched and isinstance(norm_expected, str) and isinstance(norm_got, str):
                if norm_expected in norm_got or norm_got in norm_expected:
                    fields_correct += 1
                    field_details[field] = {"status": "correct", "expected": expected, "got": got}
                    matched = True

            if not matched:
                field_details[field] = {"status": "incorrect", "expected": expected, "got": got}

    accuracy_pct = (fields_correct / fields_total * 100) if fields_total > 0 else 0

    return {
        "fields_correct": fields_correct,
        "fields_total": fields_total,
        "accuracy_pct": round(accuracy_pct, 1),
        "fields_extracted": fields_extracted,
        "hallucinations": hallucinations,
        "field_details": field_details,
    }


def get_gpu_memory() -> int:
    """Get current GPU memory usage in MiB. SAME AS extract_v2.py."""
    try:
        import subprocess
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
        )
        return int(result.stdout.strip())
    except Exception:
        return -1


def extract_with_graph(document: str, schema: dict, config: GraphConfig) -> tuple[dict, dict]:
    """
    Run extraction using LangGraph reasoning engine.

    This replaces extract_with_vllm() from extract_v2.py.
    The graph internally calls vLLM N times + SAT voting.

    Returns: (extracted_data, graph_metadata)
    """
    # Build the graph
    graph = build_extraction_graph()

    start_time = time.time()

    # Invoke the graph
    result = graph.invoke(
        {
            "document_text": document,
            "schema": schema,
        },
        config={"configurable": {"thread_id": f"benchmark-{int(time.time())}"}},
    )

    latency_ms = int((time.time() - start_time) * 1000)

    # Extract results from graph state
    extracted_data = result.get("extracted_data", {})
    confidence_scores = result.get("confidence_scores", {})
    unanimous_fields = result.get("unanimous_fields", [])
    conflicting_fields = result.get("conflicting_fields", [])
    absent_fields = result.get("absent_fields", [])
    audit_trail = result.get("audit_trail", [])

    metadata = {
        "latency_ms": latency_ms,
        "n_samples": config.n_samples,
        "unanimous_count": len(unanimous_fields),
        "conflicting_count": len(conflicting_fields),
        "absent_count": len(absent_fields),
        "unanimous_fields": unanimous_fields,
        "conflicting_fields": conflicting_fields,
        "absent_fields": absent_fields,
        "confidence_scores": confidence_scores,
        "audit_trail_length": len(audit_trail),
    }

    return extracted_data, metadata


def run_test(model_name: str, n_samples: int = 3) -> dict:
    """
    Run a graph extraction test.
    Follows extract_v2.py pattern for comparable results.
    """
    print(f"\n{'='*60}")
    print(f"BENCHMARK v2.0 GRAPH TEST")
    print(f"Model: {model_name}")
    print(f"N Samples: {n_samples}")
    print(f"{'='*60}\n")

    # Pre-test GPU check
    vram_before = get_gpu_memory()
    print(f"[PRE-TEST] GPU Memory: {vram_before} MiB")

    # Load inputs - SAME AS extract_v2.py
    print("[LOAD] Loading document...")
    document = load_document()
    print(f"[LOAD] Document: {len(document)} chars")

    print("[LOAD] Loading schema...")
    schema = load_schema()
    print(f"[LOAD] Schema: {len(schema.get('properties', {}))} fields")

    print("[LOAD] Loading ground truth...")
    ground_truth = load_ground_truth()
    scorable = len([v for v in ground_truth.values() if v is not None])
    print(f"[LOAD] Ground truth: {len(ground_truth)} fields ({scorable} scorable)")

    # Configure graph
    config = GraphConfig()
    config.n_samples = n_samples
    print(f"\n[CONFIG] Graph config: n_samples={config.n_samples}")

    # Run graph extraction
    print(f"\n[EXTRACT] Running graph extraction...")
    try:
        extracted, meta = extract_with_graph(document, schema, config)
        status = "success"
        error = None
        print(f"[EXTRACT] Complete in {meta['latency_ms']}ms")
        print(f"[EXTRACT] Unanimous: {meta['unanimous_count']}, Conflicting: {meta['conflicting_count']}, Absent: {meta['absent_count']}")

    except Exception as e:
        import traceback
        extracted = {}
        meta = {
            "latency_ms": 0,
            "n_samples": n_samples,
            "unanimous_count": 0,
            "conflicting_count": 0,
            "absent_count": 0,
        }
        status = "failed"
        error = f"{str(e)}\n{traceback.format_exc()}"
        print(f"[EXTRACT] FAILED: {error}")

    # Score - SAME AS extract_v2.py
    print("\n[SCORE] Scoring extraction...")
    scores = score_extraction(extracted, ground_truth)
    print(f"[SCORE] Accuracy: {scores['accuracy_pct']}% ({scores['fields_correct']}/{scores['fields_total']})")
    print(f"[SCORE] Fields extracted: {scores['fields_extracted']}")
    print(f"[SCORE] Hallucinations: {scores['hallucinations']}")

    # Post-test GPU check
    vram_after = get_gpu_memory()
    print(f"\n[POST-TEST] GPU Memory: {vram_after} MiB")

    # Build result - compatible with extract_v2.py format
    result = {
        "model": model_name,
        "backend": "graph",
        "timestamp": datetime.now().isoformat(),
        "status": status,
        "metrics": {
            "fields_correct": scores["fields_correct"],
            "fields_total": scores["fields_total"],
            "accuracy_pct": scores["accuracy_pct"],
            "fields_extracted": scores["fields_extracted"],
            "hallucinations": scores["hallucinations"],
            "latency_ms": meta["latency_ms"],
        },
        "graph_metrics": {
            "n_samples": meta.get("n_samples", n_samples),
            "unanimous_count": meta.get("unanimous_count", 0),
            "conflicting_count": meta.get("conflicting_count", 0),
            "absent_count": meta.get("absent_count", 0),
            "unanimous_fields": meta.get("unanimous_fields", []),
            "conflicting_fields": meta.get("conflicting_fields", []),
            "absent_fields": meta.get("absent_fields", []),
            "confidence_scores": meta.get("confidence_scores", {}),
        },
        "gpu": {
            "vram_before_mb": vram_before,
            "vram_after_mb": vram_after,
        },
        "error": error,
        "extraction_result": extracted if status == "success" else None,
        "field_details": scores.get("field_details", {}),
    }

    return result


def save_result(result: dict, model_name: str):
    """Save result to JSON file. SAME AS extract_v2.py."""
    # Sanitize model name for filename
    safe_name = model_name.replace("/", "_").replace(":", "_")
    result_path = RESULTS_DIR / f"{safe_name}-graph.json"

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"\n[SAVED] {result_path}")


def main():
    parser = argparse.ArgumentParser(description="Benchmark v2.0 Graph Extraction Test")
    parser.add_argument("--model", required=True, help="Model name (e.g., qwen3-4b)")
    parser.add_argument("--n-samples", type=int, default=3, help="Number of extraction samples (default: 3)")
    parser.add_argument("--save", action="store_true", help="Save result to file")

    args = parser.parse_args()

    # Verify inputs exist
    if not DOCUMENT_PATH.exists():
        print(f"ERROR: Document not found: {DOCUMENT_PATH}")
        sys.exit(1)
    if not GROUND_TRUTH_PATH.exists():
        print(f"ERROR: Ground truth not found: {GROUND_TRUTH_PATH}")
        sys.exit(1)
    if not SCHEMA_PATH.exists():
        print(f"ERROR: Schema not found: {SCHEMA_PATH}")
        sys.exit(1)

    # Run test
    result = run_test(args.model, args.n_samples)

    # Print summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"Model: {result['model']}")
    print(f"Backend: {result['backend']}")
    print(f"Status: {result['status']}")
    print(f"Accuracy: {result['metrics']['accuracy_pct']}%")
    print(f"Correct: {result['metrics']['fields_correct']}/{result['metrics']['fields_total']}")
    print(f"Latency: {result['metrics']['latency_ms']}ms")
    print(f"Graph - Unanimous: {result['graph_metrics']['unanimous_count']}")
    print(f"Graph - Conflicting: {result['graph_metrics']['conflicting_count']}")
    print(f"Graph - Absent: {result['graph_metrics']['absent_count']}")
    if result['error']:
        print(f"Error: {result['error'][:500]}")

    # Save if requested
    if args.save:
        save_result(result, args.model)

    # Return non-zero exit code on failure
    if result['status'] != 'success':
        sys.exit(1)


if __name__ == "__main__":
    main()
