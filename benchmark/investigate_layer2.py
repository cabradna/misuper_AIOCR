"""
Layer 2 Investigation Script

Runs passage_sampler in isolation with DEBUG logging to diagnose
why Layer 2 returns null for all fields.

Usage:
    python investigate_layer2.py
"""

import json
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from graph_extraction.config import setup_logging
from graph_extraction.nodes.passage_sampler import passage_sample

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
DOCUMENT_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_LT_MASAGUA.md"
SCHEMA_PATH = PROJECT_ROOT / "graph_extraction" / "schemas" / "minuta_schema.json"


def main():
    # Enable DEBUG logging for graph_extraction
    setup_logging("DEBUG")

    # Also configure root logger to see output
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s %(levelname)-5s %(name)s - %(message)s",
        datefmt="%H:%M:%S"
    )

    print("=" * 60)
    print("LAYER 2 INVESTIGATION")
    print("=" * 60)

    # Load document
    print(f"\n[LOAD] Document: {DOCUMENT_PATH}")
    with open(DOCUMENT_PATH, "r", encoding="utf-8") as f:
        document_text = f.read()
    print(f"[LOAD] Document length: {len(document_text)} chars")

    # Load schema
    print(f"[LOAD] Schema: {SCHEMA_PATH}")
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)
    print(f"[LOAD] Schema fields: {len(schema.get('properties', {}))}")

    # Create state dict (simulating what the graph would pass)
    state = {
        "document_text": document_text,
        "schema": schema,
    }

    # Run passage_sample with full logging
    print("\n" + "=" * 60)
    print("RUNNING PASSAGE_SAMPLE")
    print("=" * 60 + "\n")

    try:
        result = passage_sample(state)

        # Analyze results
        passage_extractions = result.get("passage_extractions", {})
        passage_clusters = result.get("passage_clusters", [])

        non_null = {k: v for k, v in passage_extractions.items() if v is not None}
        null_fields = {k for k, v in passage_extractions.items() if v is None}

        print("\n" + "=" * 60)
        print("RESULTS SUMMARY")
        print("=" * 60)
        print(f"Total fields: {len(passage_extractions)}")
        print(f"Non-null fields: {len(non_null)}")
        print(f"Null fields: {len(null_fields)}")
        print(f"Clusters formed: {len(passage_clusters)}")

        if non_null:
            print("\n[NON-NULL VALUES]")
            for field, value in non_null.items():
                print(f"  {field}: {value}")
        else:
            print("\n[WARNING] ALL FIELDS ARE NULL!")

        if passage_clusters:
            print("\n[CLUSTER DETAILS]")
            for i, cluster in enumerate(passage_clusters):
                print(f"  Cluster {i}: {cluster}")
        else:
            print("\n[WARNING] NO CLUSTERS FORMED!")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
