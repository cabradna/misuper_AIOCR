"""
Experiment 2.1: Dual-Layer Baseline

Runs the dual-layer extraction graph and collects outcome data for analysis.
Per experimental-plan.md protocol.

Usage:
    # First start vLLM server, then:
    python exp2_1_dual_layer.py --model qwen3-1.7b --save
"""

import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from graph_extraction.graph import build_dual_layer_graph
from graph_extraction.config import GraphConfig


# Paths (relative to project root)
PROJECT_ROOT = Path(__file__).parent.parent
DOCUMENT_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_LT_MASAGUA.md"
GROUND_TRUTH_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_ground_truth.json"
SCHEMA_PATH = PROJECT_ROOT / "graph_extraction" / "schemas" / "minuta_schema.json"
RESULTS_DIR = PROJECT_ROOT / "benchmark" / "results-v2" / "exp2.1"


def load_document() -> str:
    """Load the source document (markdown)."""
    with open(DOCUMENT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def load_ground_truth() -> dict:
    """Load the ground truth JSON."""
    with open(GROUND_TRUTH_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Remove _meta key
    return {k: v for k, v in data.items() if not k.startswith("_")}


def load_schema() -> dict:
    """Load the extraction schema."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_value(value: Any) -> Any:
    """Normalize a value for comparison."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    return str(value).lower().strip()


def values_match(v1: Any, v2: Any) -> bool:
    """Check if two values match (with normalization)."""
    n1 = normalize_value(v1)
    n2 = normalize_value(v2)

    if n1 == n2:
        return True

    # Try numeric comparison
    if isinstance(n1, (int, float)) or isinstance(n2, (int, float)):
        try:
            return float(n1) == float(n2)
        except (ValueError, TypeError):
            pass

    # Try containment check for strings
    if isinstance(n1, str) and isinstance(n2, str):
        if n1 in n2 or n2 in n1:
            return True

    return False


def get_gpu_memory() -> int:
    """Get current GPU memory usage in MiB."""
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


def run_experiment(model_name: str) -> dict:
    """
    Run Experiment 2.1: Dual-Layer Baseline.

    Protocol per experimental-plan.md:
    1. Run Layer 1 (bulk) and Layer 2 (passage) via dual-layer graph
    2. Capture outcome distribution
    3. Compare against ground truth
    4. Analyze the 8 previously failing fields
    """
    print(f"\n{'='*60}")
    print(f"EXPERIMENT 2.1: DUAL-LAYER BASELINE")
    print(f"Model: {model_name}")
    print(f"{'='*60}\n")

    # Pre-test GPU check
    vram_before = get_gpu_memory()
    print(f"[PRE-TEST] GPU Memory: {vram_before} MiB")

    # Load inputs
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

    # Build dual-layer graph
    print(f"\n[GRAPH] Building dual-layer graph...")
    graph = build_dual_layer_graph()

    # Run extraction
    print(f"[EXTRACT] Running dual-layer extraction...")
    start_time = time.time()

    try:
        result = graph.invoke(
            {
                "document_text": document,
                "schema": schema,
            },
            config={"configurable": {"thread_id": f"exp2.1-{int(time.time())}"}},
        )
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
        result = {}

    # Extract state data
    extracted_data = result.get("extracted_data", {})
    layer_comparison = result.get("layer_comparison", {})
    comparison_summary = result.get("comparison_summary", {})
    field_samples = result.get("field_samples", {})
    passage_extractions = result.get("passage_extractions", {})
    passage_clusters = result.get("passage_clusters", [])

    # Build per-field analysis
    print(f"\n[ANALYZE] Analyzing per-field outcomes...")
    field_analysis = []

    # The 8 previously failing fields
    previously_failing = [
        "propiedad_numero", "propiedad_folio", "propiedad_libro",
        "propiedad_municipio", "propiedad_departamento",
        "local_area_m2", "exclusividad_lista", "incremento_indice"
    ]

    # Outcome counters
    outcome_counts = {
        "AGREEMENT": 0,
        "DISAGREEMENT": 0,
        "BULK_ONLY": 0,
        "PASSAGE_ONLY": 0,
        "BOTH_ABSENT": 0,
    }
    outcome_correct = {k: 0 for k in outcome_counts}
    outcome_total = {k: 0 for k in outcome_counts}

    for field, gt_value in ground_truth.items():
        comparison = layer_comparison.get(field, {})
        outcome = comparison.get("outcome", "UNKNOWN")
        bulk_value = comparison.get("bulk_value")
        passage_value = comparison.get("passage_value")
        final_value = extracted_data.get(field)

        # Check correctness against ground truth
        is_correct = values_match(final_value, gt_value) if gt_value is not None else (final_value is None)

        # Count outcomes (only for scorable fields)
        if gt_value is not None and outcome in outcome_counts:
            outcome_counts[outcome] += 1
            outcome_total[outcome] += 1
            if is_correct:
                outcome_correct[outcome] += 1

        field_analysis.append({
            "field": field,
            "outcome": outcome,
            "bulk_value": bulk_value,
            "passage_value": passage_value,
            "final_value": final_value,
            "ground_truth": gt_value,
            "is_correct": is_correct,
            "previously_failing": field in previously_failing,
        })

    # Calculate accuracy
    total_scorable = sum(1 for f in field_analysis if f["ground_truth"] is not None)
    total_correct = sum(1 for f in field_analysis if f["is_correct"] and f["ground_truth"] is not None)
    accuracy_pct = round(total_correct / total_scorable * 100, 1) if total_scorable > 0 else 0

    # Calculate per-outcome accuracy
    outcome_accuracy = {}
    for outcome in outcome_counts:
        if outcome_total[outcome] > 0:
            outcome_accuracy[outcome] = round(outcome_correct[outcome] / outcome_total[outcome] * 100, 1)
        else:
            outcome_accuracy[outcome] = None

    # Analyze previously failing fields
    previously_failing_analysis = [f for f in field_analysis if f["previously_failing"]]
    recovered_count = sum(1 for f in previously_failing_analysis if f["is_correct"])

    print(f"[ANALYZE] Overall accuracy: {accuracy_pct}% ({total_correct}/{total_scorable})")
    print(f"[ANALYZE] Previously failing fields recovered: {recovered_count}/8")

    # Post-test GPU check
    vram_after = get_gpu_memory()
    print(f"\n[POST-TEST] GPU Memory: {vram_after} MiB")

    # Build result
    experiment_result = {
        "experiment": "2.1",
        "name": "Dual-Layer Baseline",
        "model": model_name,
        "timestamp": datetime.now().isoformat(),
        "status": status,
        "error": error,
        "latency_ms": latency_ms,
        "overall_metrics": {
            "accuracy_pct": accuracy_pct,
            "fields_correct": total_correct,
            "fields_total": total_scorable,
        },
        "outcome_distribution": outcome_counts,
        "outcome_accuracy": outcome_accuracy,
        "comparison_summary": comparison_summary,
        "previously_failing": {
            "recovered": recovered_count,
            "total": 8,
            "fields": previously_failing_analysis,
        },
        "passage_clusters": passage_clusters,
        "field_analysis": field_analysis,
        "gpu": {
            "vram_before_mb": vram_before,
            "vram_after_mb": vram_after,
        },
    }

    return experiment_result


def save_results(result: dict, model_name: str):
    """Save results to JSON and CSV files."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Save full JSON
    safe_name = model_name.replace("/", "_").replace(":", "_")
    json_path = RESULTS_DIR / f"{safe_name}-dual-layer.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n[SAVED] {json_path}")

    # Save per-field CSV
    csv_path = RESULTS_DIR / f"{safe_name}-field-analysis.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "field", "outcome", "bulk_value", "passage_value",
            "final_value", "ground_truth", "is_correct", "previously_failing"
        ])
        writer.writeheader()
        for row in result["field_analysis"]:
            writer.writerow(row)
    print(f"[SAVED] {csv_path}")


def print_results_markdown(result: dict):
    """Print results in the template format from experimental-plan.md."""
    print(f"\n{'='*60}")
    print("## Experiment 2.1 Results: Dual-Layer Baseline")
    print(f"{'='*60}")

    print("\n### Overall Metrics")
    print("| Metric | Layer 1 Only | Dual-Layer | Delta |")
    print("|--------|--------------|------------|-------|")
    print(f"| Accuracy | 74.2% | {result['overall_metrics']['accuracy_pct']}% | {result['overall_metrics']['accuracy_pct'] - 74.2:+.1f}% |")
    print(f"| Latency | 21,755ms | {result['latency_ms']}ms | {result['latency_ms'] - 21755:+,}ms |")

    print("\n### Outcome Distribution")
    print("| Outcome | Count | % Correct | Notes |")
    print("|---------|-------|-----------|-------|")
    for outcome, count in result['outcome_distribution'].items():
        acc = result['outcome_accuracy'].get(outcome)
        acc_str = f"{acc}%" if acc is not None else "N/A"
        print(f"| {outcome} | {count} | {acc_str} | |")

    print("\n### Per-Field Analysis (8 previously failing)")
    print("| Field | Layer 1 | Layer 2 | Outcome | Correct? |")
    print("|-------|---------|---------|---------|----------|")
    for f in result['previously_failing']['fields']:
        bulk = f['bulk_value'] if f['bulk_value'] is not None else "null"
        passage = f['passage_value'] if f['passage_value'] is not None else "null"
        # Truncate long values
        if isinstance(bulk, str) and len(bulk) > 20:
            bulk = bulk[:17] + "..."
        if isinstance(passage, str) and len(passage) > 20:
            passage = passage[:17] + "..."
        correct = "Y" if f['is_correct'] else "N"
        print(f"| {f['field']} | {bulk} | {passage} | {f['outcome']} | {correct} |")

    print(f"\n### Summary")
    print(f"- Previously failing fields recovered: {result['previously_failing']['recovered']}/8")
    print(f"- Passage clusters created: {len(result['passage_clusters'])}")


def main():
    parser = argparse.ArgumentParser(description="Experiment 2.1: Dual-Layer Baseline")
    parser.add_argument("--model", required=True, help="Model name (e.g., qwen3-1.7b)")
    parser.add_argument("--save", action="store_true", help="Save results to files")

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
    result = run_experiment(args.model)

    # Print markdown results
    print_results_markdown(result)

    # Save if requested
    if args.save:
        save_results(result, args.model)

    # Return non-zero on failure
    if result['status'] != 'success':
        sys.exit(1)


if __name__ == "__main__":
    main()
