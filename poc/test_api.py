"""
Test script for MiSuper Extraction API

Usage:
    1. Start the server: uvicorn api:app --port 8000
    2. Run this script: python test_api.py

Tests the full pipeline: health → extract → inject
"""

import json
import requests
import yaml
from pathlib import Path

BASE_URL = "http://localhost:8000"
POC_DIR = Path(__file__).parent
MISUPER_DOCS = POC_DIR.parent / "misuper_docs"


def test_health():
    """Test health endpoint."""
    print("=" * 60)
    print("TEST: Health Check")
    print("=" * 60)

    resp = requests.get(f"{BASE_URL}/health")
    print(f"Status: {resp.status_code}")
    print(f"Response: {resp.json()}")

    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    print("✓ Health check passed\n")


def test_extract():
    """Test extraction endpoint."""
    print("=" * 60)
    print("TEST: Extract")
    print("=" * 60)

    # Load schema
    schema_path = POC_DIR / "schemas" / "minuta_schema.json"
    with open(schema_path) as f:
        schema = json.load(f)
    print(f"Schema loaded: {schema_path.name} ({len(schema['properties'])} fields)")

    # Load PDF
    pdf_path = MISUPER_DOCS / "LOI LT MASAGUA.pdf"
    if not pdf_path.exists():
        print(f"ERROR: PDF not found at {pdf_path}")
        return None
    print(f"PDF: {pdf_path.name}")

    # Call extract endpoint
    print("\nCalling /extract (this may take 15-30 seconds)...")
    with open(pdf_path, "rb") as pdf_file:
        resp = requests.post(
            f"{BASE_URL}/extract",
            files={"file": (pdf_path.name, pdf_file, "application/pdf")},
            data={"schema": json.dumps(schema)}
        )

    print(f"Status: {resp.status_code}")

    if resp.status_code != 200:
        print(f"ERROR: {resp.text}")
        return None

    result = resp.json()
    metrics = result["metrics"]

    print(f"\nMetrics:")
    print(f"  Fields in schema: {metrics['fields_in_schema']}")
    print(f"  Fields extracted: {metrics['fields_extracted']}")
    print(f"  Fields null: {metrics['fields_null']}")
    print(f"  Processing time: {metrics['processing_time_ms']}ms")

    # Show a few extracted values
    print(f"\nSample extracted data:")
    extracted = result["extracted_data"]
    for i, (key, value) in enumerate(extracted.items()):
        if i >= 5:
            print(f"  ... and {len(extracted) - 5} more fields")
            break
        print(f"  {key}: {value}")

    print("✓ Extraction passed\n")
    return extracted


def test_inject(extracted_data: dict):
    """Test injection endpoint."""
    print("=" * 60)
    print("TEST: Inject")
    print("=" * 60)

    # Load template
    template_path = POC_DIR / "templates" / "minuta_template.yaml"
    with open(template_path) as f:
        template_yaml = yaml.safe_load(f)
    template_content = template_yaml["content"]
    print(f"Template loaded: {template_path.name} ({len(template_content)} chars)")

    # Call inject endpoint
    print("\nCalling /inject...")
    resp = requests.post(
        f"{BASE_URL}/inject",
        json={
            "data": extracted_data,
            "template": template_content
        }
    )

    print(f"Status: {resp.status_code}")

    if resp.status_code != 200:
        print(f"ERROR: {resp.text}")
        return

    result = resp.json()
    metrics = result["metrics"]

    print(f"\nMetrics:")
    print(f"  Placeholders found: {metrics['placeholders_found']}")
    print(f"  Placeholders filled: {metrics['placeholders_filled']}")
    print(f"  Placeholders missing: {len(metrics['placeholders_missing'])}")

    if metrics["placeholders_missing"]:
        print(f"  Missing: {metrics['placeholders_missing'][:5]}...")

    # Show preview of filled document
    filled = result["filled_document"]
    print(f"\nFilled document preview (first 500 chars):")
    print("-" * 40)
    print(filled[:500])
    print("-" * 40)
    if len(filled) > 500:
        print(f"... ({len(filled)} total chars)")

    print("✓ Injection passed\n")


def main():
    print("\n" + "=" * 60)
    print("MiSuper API Test Suite")
    print("=" * 60 + "\n")

    # Test health
    try:
        test_health()
    except requests.ConnectionError:
        print("ERROR: Cannot connect to server.")
        print("Make sure the server is running:")
        print("  cd poc && uvicorn api:app --port 8000")
        return

    # Test extract
    extracted_data = test_extract()
    if not extracted_data:
        print("Skipping inject test due to extraction failure")
        return

    # Test inject
    test_inject(extracted_data)

    print("=" * 60)
    print("ALL TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
