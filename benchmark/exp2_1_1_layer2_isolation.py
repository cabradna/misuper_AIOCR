"""
Experiment 2.1.1: Layer 2 Isolation Test

Tests Layer 2 (passage extraction) independently to measure its accuracy
without Layer 1 fusion. This isolates Layer 2's contribution.

Research Question: What is Layer 2's standalone accuracy?

Usage:
    # First start vLLM server, then:
    python exp2_1_1_layer2_isolation.py --save
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from graph_extraction.config import setup_logging
from graph_extraction.nodes.passage_sampler import passage_sample

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
DOCUMENT_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_LT_MASAGUA.md"
GROUND_TRUTH_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_ground_truth.json"
SCHEMA_PATH = PROJECT_ROOT / "graph_extraction" / "schemas" / "minuta_schema.json"
RESULTS_DIR = PROJECT_ROOT / "benchmark" / "results-v2" / "exp2.1.1"


def load_document() -> str:
    """Load the source document."""
    with open(DOCUMENT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def load_ground_truth() -> dict:
    """Load ground truth, excluding metadata."""
    with open(GROUND_TRUTH_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {k: v for k, v in data.items() if not k.startswith("_")}


def load_schema() -> dict:
    """Load extraction schema."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_value(value: Any) -> Any:
    """Normalize value for comparison."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    return str(value).lower().strip()


def values_match(extracted: Any, ground_truth: Any) -> bool:
    """Check if extracted value matches ground truth."""
    e = normalize_value(extracted)
    g = normalize_value(ground_truth)

    if e == g:
        return True

    # Numeric comparison
    if isinstance(e, (int, float)) or isinstance(g, (int, float)):
        try:
            return float(e) == float(g)
        except (ValueError, TypeError):
            pass

    # Containment check for strings
    if isinstance(e, str) and isinstance(g, str):
        if e in g or g in e:
            return True

    return False


def run_experiment() -> dict:
    """Run Layer 2 isolation test."""
    print("=" * 60)
    print("EXPERIMENT 2.1.1: LAYER 2 ISOLATION TEST")
    print("=" * 60)

    # Enable logging
    setup_logging("INFO")

    # Load inputs
    print("\n[LOAD] Loading inputs...")
    document = load_document()
    schema = load_schema()
    ground_truth = load_ground_truth()

    print(f"  Document: {len(document)} chars")
    print(f"  Schema: {len(schema.get('properties', {}))} fields")
    print(f"  Ground truth: {len(ground_truth)} fields")

    scorable_fields = [f for f, v in ground_truth.items() if v is not None]
    print(f"  Scorable fields: {len(scorable_fields)}")

    # Create state for passage_sample
    state = {
        "document_text": document,
        "schema": schema,
    }

    # Run Layer 2
    print("\n[EXTRACT] Running Layer 2 (passage extraction)...")
    start_time = time.time()

    try:
        result = passage_sample(state)
        latency_ms = int((time.time() - start_time) * 1000)
        status = "success"
        error = None
        print(f"[EXTRACT] Complete in {latency_ms}ms")
    except Exception as e:
        import traceback
        latency_ms = int((time.time() - start_time) * 1000)
        status = "failed"
        error = f"{str(e)}\n{traceback.format_exc()}"
        print(f"[EXTRACT] FAILED: {error}")
        result = {"passage_extractions": {}, "passage_clusters": []}

    # Extract results
    extractions = result.get("passage_extractions", {})
    clusters = result.get("passage_clusters", [])

    # Score against ground truth
    print("\n[SCORE] Scoring against ground truth...")
    field_results = []
    correct_count = 0
    non_null_count = 0

    for field, gt_value in ground_truth.items():
        extracted_value = extractions.get(field)

        if extracted_value is not None:
            non_null_count += 1

        # Only score scorable fields
        if gt_value is not None:
            is_correct = values_match(extracted_value, gt_value)
            if is_correct:
                correct_count += 1
        else:
            # For non-scorable fields, "correct" means we returned null
            is_correct = extracted_value is None

        field_results.append({
            "field": field,
            "extracted": extracted_value,
            "ground_truth": gt_value,
            "is_correct": is_correct,
            "is_scorable": gt_value is not None,
        })

    # Calculate metrics
    accuracy_pct = round(correct_count / len(scorable_fields) * 100, 1) if scorable_fields else 0
    coverage_pct = round(non_null_count / len(extractions) * 100, 1) if extractions else 0

    print(f"\n[RESULTS]")
    print(f"  Accuracy: {accuracy_pct}% ({correct_count}/{len(scorable_fields)} scorable fields)")
    print(f"  Coverage: {coverage_pct}% ({non_null_count}/{len(extractions)} non-null)")
    print(f"  Clusters: {len(clusters)}")

    # Identify correctly extracted fields
    correct_fields = [r["field"] for r in field_results if r["is_correct"] and r["is_scorable"]]
    missed_fields = [r["field"] for r in field_results if not r["is_correct"] and r["is_scorable"]]

    print(f"\n[CORRECT FIELDS] ({len(correct_fields)})")
    for f in correct_fields[:10]:
        print(f"  + {f}")
    if len(correct_fields) > 10:
        print(f"  ... and {len(correct_fields) - 10} more")

    print(f"\n[MISSED FIELDS] ({len(missed_fields)})")
    for f in missed_fields:
        r = next(x for x in field_results if x["field"] == f)
        print(f"  - {f}: extracted={r['extracted']}, expected={r['ground_truth']}")

    # Build experiment result
    experiment_result = {
        "experiment": "2.1.1",
        "name": "Layer 2 Isolation Test",
        "timestamp": datetime.now().isoformat(),
        "status": status,
        "error": error,
        "latency_ms": latency_ms,
        "metrics": {
            "accuracy_pct": accuracy_pct,
            "correct_count": correct_count,
            "scorable_count": len(scorable_fields),
            "non_null_count": non_null_count,
            "total_fields": len(extractions),
            "coverage_pct": coverage_pct,
            "cluster_count": len(clusters),
        },
        "correct_fields": correct_fields,
        "missed_fields": missed_fields,
        "field_results": field_results,
        "passage_clusters": clusters,
    }

    return experiment_result


def save_results(result: dict):
    """Save results to JSON."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    json_path = RESULTS_DIR / f"layer2-isolation-{timestamp}.json"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"\n[SAVED] {json_path}")


def main():
    parser = argparse.ArgumentParser(description="Experiment 2.1.1: Layer 2 Isolation Test")
    parser.add_argument("--save", action="store_true", help="Save results to file")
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

    # Run experiment
    result = run_experiment()

    # Save if requested
    if args.save:
        save_results(result)

    # Return non-zero on failure
    if result["status"] != "success":
        sys.exit(1)


if __name__ == "__main__":
    main()
