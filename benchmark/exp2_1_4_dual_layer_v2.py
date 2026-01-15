"""
Experiment 2.1.4: Dual-Layer Synergy Test

Tests whether combining Layer 1 (bulk extraction) + Layer 2 (single-field SAT)
produces better accuracy than either layer alone.

Research Question: Can the two layers catch each other's errors?

Methodology:
1. Run Layer 1 (bulk_sampler) - get bulk extraction results
2. Run Layer 2 (field_extractor) on ALL fields - get SAT results
3. Run layer_fusion - combine results
4. Score all three: L1 solo, L2 solo, Combined
5. Analyze field-by-field: which layer contributed what

Usage:
    python exp2_1_4_dual_layer_v2.py --save
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from graph_extraction.config import setup_logging
from graph_extraction.nodes.bulk_sampler import bulk_sample
from graph_extraction.nodes.field_extractor import extract_single_field
from graph_extraction.nodes.layer_fusion import fuse_layers
from graph_extraction.state import FieldSamples

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
DOCUMENT_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_LT_MASAGUA.md"
GROUND_TRUTH_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_ground_truth.json"
SCHEMA_PATH = PROJECT_ROOT / "graph_extraction" / "schemas" / "minuta_schema.json"
RESULTS_DIR = PROJECT_ROOT / "benchmark" / "results-v2" / "exp2.1.4"


def load_document() -> str:
    with open(DOCUMENT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def load_ground_truth() -> dict:
    with open(GROUND_TRUTH_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {k: v for k, v in data.items() if not k.startswith("_")}


def load_schema() -> dict:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    return str(value).lower().strip()


def values_match(extracted: Any, ground_truth: Any) -> bool:
    e = normalize_value(extracted)
    g = normalize_value(ground_truth)

    if e == g:
        return True

    if isinstance(e, (int, float)) or isinstance(g, (int, float)):
        try:
            return float(e) == float(g)
        except (ValueError, TypeError):
            pass

    if isinstance(e, str) and isinstance(g, str):
        if e in g or g in e:
            return True

    return False


def get_layer1_value(field_samples: dict, field: str) -> Any:
    """Extract the consensus value from Layer 1 field_samples."""
    fs = field_samples.get(field)
    if fs is None:
        return None

    # Handle both FieldSamples dataclass and dict
    if hasattr(fs, 'unique_values'):
        unique = fs.unique_values
    else:
        unique = fs.get('unique_values', [])

    if unique:
        return unique[0]
    return None


def run_experiment() -> dict:
    print("=" * 70)
    print("EXPERIMENT 2.1.4: DUAL-LAYER SYNERGY TEST")
    print("=" * 70)

    setup_logging("INFO")

    # Load inputs
    print("\n[LOAD] Loading inputs...")
    document = load_document()
    schema = load_schema()
    ground_truth = load_ground_truth()

    print(f"  Document: {len(document)} chars")
    print(f"  Schema: {len(schema.get('properties', {}))} fields")
    print(f"  Ground truth: {len(ground_truth)} fields")

    scorable_fields = [f for f in schema["properties"].keys()
                       if ground_truth.get(f) is not None]
    print(f"  Scorable fields: {len(scorable_fields)}")

    # ===== LAYER 1: Bulk Extraction =====
    print("\n" + "=" * 50)
    print("[LAYER 1] Running bulk extraction (n=3 samples)...")
    print("=" * 50)

    state = {
        "document_text": document,
        "schema": schema,
        "n_samples": 3,
    }

    l1_start = time.time()
    l1_result = bulk_sample(state)
    l1_latency = int((time.time() - l1_start) * 1000)

    field_samples = l1_result.get("field_samples", {})

    # Extract L1 values
    l1_extractions = {}
    for field in schema["properties"].keys():
        l1_extractions[field] = get_layer1_value(field_samples, field)

    l1_non_null = len([v for v in l1_extractions.values() if v is not None])
    print(f"[LAYER 1] Complete in {l1_latency}ms - {l1_non_null} non-null values")

    # ===== LAYER 2: Single-Field SAT Extraction =====
    print("\n" + "=" * 50)
    print("[LAYER 2] Running single-field SAT extraction (43 calls)...")
    print("=" * 50)

    l2_start = time.time()
    l2_extractions = {}

    for field_name, field_def in schema["properties"].items():
        value = extract_single_field(document, field_name, field_def)
        l2_extractions[field_name] = value

    l2_latency = int((time.time() - l2_start) * 1000)
    l2_non_null = len([v for v in l2_extractions.values() if v is not None])
    print(f"[LAYER 2] Complete in {l2_latency}ms - {l2_non_null} non-null values")

    # ===== LAYER FUSION =====
    print("\n" + "=" * 50)
    print("[FUSION] Combining Layer 1 + Layer 2...")
    print("=" * 50)

    # Prepare state for layer_fusion
    fusion_state = {
        "schema": schema,
        "field_samples": field_samples,
        "passage_extractions": l2_extractions,
    }

    fusion_start = time.time()
    fusion_result = fuse_layers(fusion_state)
    fusion_latency = int((time.time() - fusion_start) * 1000)

    fused_extractions = fusion_result.get("fused_extractions", {})
    fusion_sources = fusion_result.get("fusion_sources", {})

    fused_non_null = len([v for v in fused_extractions.values() if v is not None])
    print(f"[FUSION] Complete in {fusion_latency}ms - {fused_non_null} non-null values")

    # ===== SCORING =====
    print("\n" + "=" * 50)
    print("[SCORE] Scoring all three approaches...")
    print("=" * 50)

    field_analysis = []
    l1_correct = 0
    l2_correct = 0
    fused_correct = 0

    for field in schema["properties"].keys():
        gt = ground_truth.get(field)
        l1_val = l1_extractions.get(field)
        l2_val = l2_extractions.get(field)
        fused_val = fused_extractions.get(field)
        source = fusion_sources.get(field, "unknown")

        is_scorable = gt is not None
        l1_match = values_match(l1_val, gt) if is_scorable else None
        l2_match = values_match(l2_val, gt) if is_scorable else None
        fused_match = values_match(fused_val, gt) if is_scorable else None

        if is_scorable:
            if l1_match:
                l1_correct += 1
            if l2_match:
                l2_correct += 1
            if fused_match:
                fused_correct += 1

        # Determine winner
        winner = None
        if is_scorable:
            if fused_match and not l1_match and not l2_match:
                winner = "fusion_magic"  # shouldn't happen
            elif l1_match and l2_match:
                winner = "both"
            elif l1_match and not l2_match:
                winner = "L1"
            elif l2_match and not l1_match:
                winner = "L2"
            elif not l1_match and not l2_match:
                winner = "neither"

        field_analysis.append({
            "field": field,
            "ground_truth": gt,
            "l1_value": l1_val,
            "l2_value": l2_val,
            "fused_value": fused_val,
            "fusion_source": source,
            "is_scorable": is_scorable,
            "l1_correct": l1_match,
            "l2_correct": l2_match,
            "fused_correct": fused_match,
            "winner": winner,
        })

    # Calculate metrics
    l1_accuracy = round(l1_correct / len(scorable_fields) * 100, 1)
    l2_accuracy = round(l2_correct / len(scorable_fields) * 100, 1)
    fused_accuracy = round(fused_correct / len(scorable_fields) * 100, 1)

    print(f"\n[RESULTS SUMMARY]")
    print(f"  Layer 1 (bulk):     {l1_accuracy}% ({l1_correct}/{len(scorable_fields)})")
    print(f"  Layer 2 (SAT):      {l2_accuracy}% ({l2_correct}/{len(scorable_fields)})")
    print(f"  Combined (fused):   {fused_accuracy}% ({fused_correct}/{len(scorable_fields)})")

    # Synergy analysis
    l1_only = [f for f in field_analysis if f["winner"] == "L1"]
    l2_only = [f for f in field_analysis if f["winner"] == "L2"]
    both_correct = [f for f in field_analysis if f["winner"] == "both"]
    neither_correct = [f for f in field_analysis if f["winner"] == "neither"]

    print(f"\n[SYNERGY ANALYSIS]")
    print(f"  Both correct:       {len(both_correct)} fields")
    print(f"  Only L1 correct:    {len(l1_only)} fields")
    print(f"  Only L2 correct:    {len(l2_only)} fields")
    print(f"  Neither correct:    {len(neither_correct)} fields")

    if l1_only:
        print(f"\n  [L1 WINS] Fields where only Layer 1 was correct:")
        for f in l1_only[:5]:
            print(f"    - {f['field']}: L1={f['l1_value']}, L2={f['l2_value']}, GT={f['ground_truth']}")
        if len(l1_only) > 5:
            print(f"    ... and {len(l1_only) - 5} more")

    if l2_only:
        print(f"\n  [L2 WINS] Fields where only Layer 2 was correct:")
        for f in l2_only[:5]:
            print(f"    - {f['field']}: L1={f['l1_value']}, L2={f['l2_value']}, GT={f['ground_truth']}")
        if len(l2_only) > 5:
            print(f"    ... and {len(l2_only) - 5} more")

    # Fusion source analysis
    source_counts = {}
    for f in field_analysis:
        src = f["fusion_source"]
        source_counts[src] = source_counts.get(src, 0) + 1

    print(f"\n[FUSION SOURCES]")
    for src, count in sorted(source_counts.items(), key=lambda x: -x[1]):
        print(f"  {src}: {count} fields")

    # Theoretical max (if fusion picked optimally)
    theoretical_max = len(both_correct) + len(l1_only) + len(l2_only)
    print(f"\n[THEORETICAL CEILING]")
    print(f"  If fusion always picked the correct layer: {round(theoretical_max / len(scorable_fields) * 100, 1)}% ({theoretical_max}/{len(scorable_fields)})")

    total_latency = l1_latency + l2_latency + fusion_latency

    experiment_result = {
        "experiment": "2.1.4",
        "name": "Dual-Layer Synergy Test",
        "timestamp": datetime.now().isoformat(),
        "status": "success",
        "latency_ms": {
            "layer1": l1_latency,
            "layer2": l2_latency,
            "fusion": fusion_latency,
            "total": total_latency,
        },
        "metrics": {
            "layer1_accuracy_pct": l1_accuracy,
            "layer1_correct": l1_correct,
            "layer2_accuracy_pct": l2_accuracy,
            "layer2_correct": l2_correct,
            "fused_accuracy_pct": fused_accuracy,
            "fused_correct": fused_correct,
            "scorable_count": len(scorable_fields),
            "both_correct": len(both_correct),
            "l1_only_correct": len(l1_only),
            "l2_only_correct": len(l2_only),
            "neither_correct": len(neither_correct),
            "theoretical_max_pct": round(theoretical_max / len(scorable_fields) * 100, 1),
        },
        "synergy": {
            "l1_unique_wins": [f["field"] for f in l1_only],
            "l2_unique_wins": [f["field"] for f in l2_only],
            "both_correct": [f["field"] for f in both_correct],
            "neither_correct": [f["field"] for f in neither_correct],
        },
        "fusion_sources": source_counts,
        "field_analysis": field_analysis,
    }

    return experiment_result


def save_results(result: dict):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    json_path = RESULTS_DIR / f"dual-layer-v2-{timestamp}.json"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"\n[SAVED] {json_path}")


def main():
    parser = argparse.ArgumentParser(description="Experiment 2.1.4: Dual-Layer Synergy Test")
    parser.add_argument("--save", action="store_true", help="Save results to file")
    args = parser.parse_args()

    for path in [DOCUMENT_PATH, GROUND_TRUTH_PATH, SCHEMA_PATH]:
        if not path.exists():
            print(f"ERROR: File not found: {path}")
            sys.exit(1)

    result = run_experiment()

    if args.save:
        save_results(result)


if __name__ == "__main__":
    main()
