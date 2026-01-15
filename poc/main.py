"""
POC Main - Orchestrates extraction and injection flow

Usage:
    python main.py                      # Run with defaults
    python main.py --pdf path/to.pdf    # Specify custom PDF
    python main.py --extract-only       # Only run extraction
    python main.py --inject-only        # Only run injection (requires existing extracted_data.json)

Reference: design.md Section 6
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from extractor import extract_from_pdf, ExtractionResult
from injector import inject_values, InjectionResult


def run_poc(
    pdf_path: Path,
    template_path: Path,
    schema_path: Path,
    output_dir: Path,
    api_key: str,
    extract_only: bool = False,
    inject_only: bool = False
) -> dict:
    """
    Run complete POC: extraction → injection.

    Args:
        pdf_path: Path to source PDF
        template_path: Path to YAML template
        schema_path: Path to JSON Schema
        output_dir: Directory for output files
        api_key: Gemini API key
        extract_only: Only run extraction step
        inject_only: Only run injection step

    Returns:
        Dictionary with results summary
    """
    results = {
        "timestamp": datetime.now().isoformat(),
        "pdf_path": str(pdf_path),
        "template_path": str(template_path),
        "schema_path": str(schema_path),
        "extraction": None,
        "injection": None
    }

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    extracted_data_path = output_dir / "extracted_data.json"
    filled_doc_path = output_dir / "filled_document.txt"

    # Step 1: Extraction
    if not inject_only:
        print("\n" + "="*60)
        print("STEP 1: EXTRACTION")
        print("="*60)

        try:
            extraction_result = extract_from_pdf(
                pdf_path=pdf_path,
                schema_path=schema_path,
                api_key=api_key
            )

            # Save extracted data
            with open(extracted_data_path, "w", encoding="utf-8") as f:
                json.dump(extraction_result.data, f, indent=2, ensure_ascii=False)

            # Save raw response for debugging
            raw_response_path = output_dir / "raw_response.txt"
            with open(raw_response_path, "w", encoding="utf-8") as f:
                f.write(extraction_result.raw_response)

            results["extraction"] = {
                "status": "success",
                "model": extraction_result.model_used,
                "fields_extracted": len(extraction_result.data),
                "output_file": str(extracted_data_path)
            }

            print(f"\nExtraction successful!")
            print(f"Fields extracted: {len(extraction_result.data)}")
            print(f"Output: {extracted_data_path}")

        except Exception as e:
            results["extraction"] = {
                "status": "error",
                "error": str(e)
            }
            print(f"\nExtraction failed: {e}")
            if not inject_only:
                return results

    # Step 2: Injection
    if not extract_only:
        print("\n" + "="*60)
        print("STEP 2: INJECTION")
        print("="*60)

        # Load extracted data
        if not extracted_data_path.exists():
            print(f"Error: {extracted_data_path} not found. Run extraction first.")
            results["injection"] = {
                "status": "error",
                "error": "extracted_data.json not found"
            }
            return results

        with open(extracted_data_path, "r", encoding="utf-8") as f:
            extracted_data = json.load(f)

        try:
            injection_result = inject_values(
                template_path=template_path,
                extracted_data=extracted_data
            )

            # Save filled document
            with open(filled_doc_path, "w", encoding="utf-8") as f:
                f.write(injection_result.filled_text)

            results["injection"] = {
                "status": "success",
                "placeholders_found": len(injection_result.placeholders_found),
                "placeholders_filled": len(injection_result.placeholders_filled),
                "placeholders_missing": len(injection_result.placeholders_missing),
                "missing_list": injection_result.placeholders_missing,
                "output_file": str(filled_doc_path)
            }

            print(f"\nInjection successful!")
            print(f"Placeholders found: {len(injection_result.placeholders_found)}")
            print(f"Placeholders filled: {len(injection_result.placeholders_filled)}")
            print(f"Placeholders missing: {len(injection_result.placeholders_missing)}")

            if injection_result.placeholders_missing:
                print(f"\nMissing: {injection_result.placeholders_missing}")

            print(f"Output: {filled_doc_path}")

        except Exception as e:
            results["injection"] = {
                "status": "error",
                "error": str(e)
            }
            print(f"\nInjection failed: {e}")

    # Save results summary
    results_path = output_dir / "poc_results.json"
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print("\n" + "="*60)
    print("POC COMPLETE")
    print("="*60)
    print(f"Results summary: {results_path}")

    return results


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Data Extraction POC - Extract from PDF and inject into template"
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        help="Path to source PDF file"
    )
    parser.add_argument(
        "--template",
        type=Path,
        help="Path to YAML template file"
    )
    parser.add_argument(
        "--schema",
        type=Path,
        help="Path to JSON Schema file"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output directory"
    )
    parser.add_argument(
        "--extract-only",
        action="store_true",
        help="Only run extraction step"
    )
    parser.add_argument(
        "--inject-only",
        action="store_true",
        help="Only run injection step"
    )

    args = parser.parse_args()

    # Load environment
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key and not args.inject_only:
        print("Error: GEMINI_API_KEY not found in environment")
        print("Please set it in .env file or environment variable")
        sys.exit(1)

    # Set default paths
    poc_dir = Path(__file__).parent
    base_dir = poc_dir.parent

    pdf_path = args.pdf or base_dir / "misuper_docs" / "LOI LT MASAGUA.pdf"
    template_path = args.template or poc_dir / "templates" / "minuta_template.yaml"
    schema_path = args.schema or poc_dir / "schemas" / "minuta_schema.json"
    output_dir = args.output or poc_dir / "output"

    print("="*60)
    print("DATA EXTRACTION POC")
    print("="*60)
    print(f"PDF: {pdf_path}")
    print(f"Template: {template_path}")
    print(f"Schema: {schema_path}")
    print(f"Output: {output_dir}")

    # Validate files exist
    if not args.inject_only and not pdf_path.exists():
        print(f"\nError: PDF not found: {pdf_path}")
        sys.exit(1)

    if not args.extract_only and not template_path.exists():
        print(f"\nError: Template not found: {template_path}")
        sys.exit(1)

    if not args.inject_only and not schema_path.exists():
        print(f"\nError: Schema not found: {schema_path}")
        sys.exit(1)

    # Run POC
    results = run_poc(
        pdf_path=pdf_path,
        template_path=template_path,
        schema_path=schema_path,
        output_dir=output_dir,
        api_key=api_key or "",
        extract_only=args.extract_only,
        inject_only=args.inject_only
    )

    # Exit with appropriate code
    if results.get("extraction", {}).get("status") == "error":
        sys.exit(1)
    if results.get("injection", {}).get("status") == "error":
        sys.exit(1)


if __name__ == "__main__":
    main()
