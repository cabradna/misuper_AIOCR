#!/usr/bin/env python3
"""
CLI entry point for semantic embedding extraction.

Phase 07 experiment: Extract fields using paragraph chunking,
Jina embeddings, and sequential retrieval.

Usage:
    python src/run_extraction.py
    python src/run_extraction.py --output results.json
    python src/run_extraction.py --debug
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from embedding_extractor import SemanticExtractor


def setup_logging(level: str = "INFO") -> None:
    """Configure logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s %(levelname)-5s %(name)s - %(message)s",
        datefmt="%H:%M:%S",
    )


def load_document(path: Path) -> str:
    """Load document text."""
    with open(path) as f:
        return f.read()


def load_schema(path: Path) -> dict:
    """Load JSON schema."""
    with open(path) as f:
        return json.load(f)


def load_ground_truth(path: Path) -> dict:
    """Load ground truth for comparison."""
    with open(path) as f:
        return json.load(f)


def score_results(extracted: dict, ground_truth: dict) -> dict:
    """
    Score extracted results against ground truth.

    Returns dict with accuracy metrics.
    """
    correct = 0
    incorrect = 0
    missing = 0
    not_in_gt = 0

    details = []

    for field, expected in ground_truth.items():
        actual = extracted.get(field)

        if actual is None:
            missing += 1
            details.append({"field": field, "status": "MISSING", "expected": expected})
        elif str(actual).strip().lower() == str(expected).strip().lower():
            correct += 1
            details.append({"field": field, "status": "CORRECT", "value": actual})
        else:
            incorrect += 1
            details.append({
                "field": field,
                "status": "INCORRECT",
                "expected": expected,
                "actual": actual,
            })

    # Fields extracted but not in ground truth
    for field in extracted:
        if field not in ground_truth:
            not_in_gt += 1

    total = correct + incorrect + missing
    accuracy = correct / total if total > 0 else 0

    return {
        "correct": correct,
        "incorrect": incorrect,
        "missing": missing,
        "not_in_ground_truth": not_in_gt,
        "total_scorable": total,
        "accuracy": accuracy,
        "accuracy_pct": f"{accuracy * 100:.1f}%",
        "details": details,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Extract fields using semantic embeddings"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        help="Output JSON file for results",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Path to config.yaml",
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging("DEBUG" if args.debug else "INFO")
    logger = logging.getLogger("run_extraction")

    # Resolve paths relative to src/
    src_dir = Path(__file__).parent
    config_path = args.config or src_dir / "config.yaml"

    # Load config to get paths
    import yaml
    with open(config_path) as f:
        config = yaml.safe_load(f)

    # Resolve paths relative to src/
    doc_path = src_dir / config["paths"]["document"]
    schema_path = src_dir / config["paths"]["schema"]
    gt_path = src_dir / config["paths"]["ground_truth"]

    logger.info(f"Document: {doc_path}")
    logger.info(f"Schema: {schema_path}")
    logger.info(f"Ground truth: {gt_path}")

    # Load inputs
    document = load_document(doc_path)
    schema = load_schema(schema_path)
    ground_truth = load_ground_truth(gt_path)

    logger.info(f"Document length: {len(document)} chars")
    logger.info(f"Schema fields: {len(schema['properties'])}")
    logger.info(f"Ground truth fields: {len(ground_truth)}")

    # Initialize extractor
    logger.info("Initializing SemanticExtractor...")
    extractor = SemanticExtractor(config_path)

    # Run extraction
    logger.info("Starting extraction...")
    results = extractor.extract(document, schema)

    logger.info(f"Extracted {len(results)} fields")

    # Score against ground truth
    scores = score_results(results, ground_truth)

    # Print summary
    print("\n" + "=" * 60)
    print("EXTRACTION RESULTS")
    print("=" * 60)
    print(f"Accuracy: {scores['accuracy_pct']} ({scores['correct']}/{scores['total_scorable']})")
    print(f"  Correct:   {scores['correct']}")
    print(f"  Incorrect: {scores['incorrect']}")
    print(f"  Missing:   {scores['missing']}")
    print()
    print("Extraction Stats:")
    print(f"  Total LLM calls: {extractor.stats['total_llm_calls']}")
    print(f"  Found at rank 1: {extractor.stats['fields_found_at_rank'][1]}")
    print(f"  Found at rank 2: {extractor.stats['fields_found_at_rank'][2]}")
    print(f"  Found at rank 3: {extractor.stats['fields_found_at_rank'][3]}")
    print(f"  Not found:       {extractor.stats['fields_not_found']}")
    print("=" * 60)

    # Print details for incorrect/missing
    print("\nINCORRECT EXTRACTIONS:")
    for d in scores["details"]:
        if d["status"] == "INCORRECT":
            print(f"  {d['field']}: expected '{d['expected']}', got '{d['actual']}'")

    print("\nMISSING EXTRACTIONS:")
    for d in scores["details"]:
        if d["status"] == "MISSING":
            print(f"  {d['field']}: expected '{d['expected']}'")

    # Save results if requested
    if args.output:
        output_data = {
            "extracted": results,
            "scores": {k: v for k, v in scores.items() if k != "details"},
            "stats": extractor.stats,
            "details": scores["details"],
        }
        with open(args.output, "w") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        logger.info(f"Results saved to {args.output}")

    # Return exit code based on accuracy
    return 0 if scores["accuracy"] > 0.5 else 1


if __name__ == "__main__":
    sys.exit(main())
