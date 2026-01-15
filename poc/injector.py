"""
Injector Module - Template placeholder replacement

This module loads YAML templates and replaces {{placeholders}} with extracted values.

Reference: design.md Section 2.2
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml


# Type aliases
FieldName = str
FieldValue = str
ExtractedData = Dict[FieldName, Optional[FieldValue]]


@dataclass
class InjectionResult:
    """Result of template injection."""
    filled_text: str
    placeholders_found: List[FieldName]
    placeholders_filled: List[FieldName]
    placeholders_missing: List[FieldName]


def load_template(template_path: Path) -> str:
    """
    Load YAML template and return raw text content.

    Args:
        template_path: Path to YAML template file

    Returns:
        Template text content with {{placeholders}}

    Raises:
        FileNotFoundError: If template file doesn't exist
        ValueError: If template doesn't have 'content' key
    """
    if not template_path.exists():
        raise FileNotFoundError(f"Template file not found: {template_path}")

    with open(template_path, "r", encoding="utf-8") as f:
        template_data = yaml.safe_load(f)

    if "content" not in template_data:
        raise ValueError("Template must have a 'content' key with document text")

    return template_data["content"]


def find_placeholders(template_text: str) -> List[FieldName]:
    """
    Extract all {{field_name}} placeholders from template.

    Args:
        template_text: Template text with placeholders

    Returns:
        List of unique placeholder field names
    """
    # Match {{field_name}} pattern
    pattern = r'\{\{(\w+)\}\}'
    matches = re.findall(pattern, template_text)

    # Return unique field names preserving order
    seen = set()
    unique = []
    for match in matches:
        if match not in seen:
            seen.add(match)
            unique.append(match)

    return unique


def replace_placeholders(
    template_text: str,
    values: ExtractedData
) -> Tuple[str, List[FieldName], List[FieldName]]:
    """
    Replace placeholders with values.

    Args:
        template_text: Template text with {{placeholders}}
        values: Dictionary of field names to values

    Returns:
        Tuple of (filled_text, filled_fields, missing_fields)
    """
    filled_fields = []
    missing_fields = []

    # Find all placeholders
    placeholders = find_placeholders(template_text)

    result_text = template_text

    for placeholder in placeholders:
        pattern = r'\{\{' + placeholder + r'\}\}'

        if placeholder in values and values[placeholder] is not None:
            # Replace with value
            value = str(values[placeholder])
            result_text = re.sub(pattern, value, result_text)
            filled_fields.append(placeholder)
        else:
            # Keep placeholder or mark as missing
            missing_fields.append(placeholder)
            # Optionally replace with marker
            result_text = re.sub(pattern, f"[MISSING: {placeholder}]", result_text)

    return result_text, filled_fields, missing_fields


def inject_values_from_content(
    template_content: str,
    extracted_data: ExtractedData
) -> InjectionResult:
    """
    Replace placeholders in template content with extracted values.

    Args:
        template_content: Template text with {{placeholders}} (not a path)
        extracted_data: Dictionary of field names to values

    Returns:
        InjectionResult with filled text and statistics
    """
    # Find all placeholders
    placeholders_found = find_placeholders(template_content)

    # Replace placeholders
    filled_text, filled, missing = replace_placeholders(template_content, extracted_data)

    return InjectionResult(
        filled_text=filled_text,
        placeholders_found=placeholders_found,
        placeholders_filled=filled,
        placeholders_missing=missing
    )


def inject_values(
    template_path: Path,
    extracted_data: ExtractedData
) -> InjectionResult:
    """
    Replace placeholders in template with extracted values.

    Args:
        template_path: Path to YAML template file
        extracted_data: Dictionary of field names to values

    Returns:
        InjectionResult with filled text and statistics
    """
    # Load template and delegate to content-based version
    template_text = load_template(template_path)
    return inject_values_from_content(template_text, extracted_data)


def main():
    """Test injection with sample files."""
    # Define paths
    base_path = Path(__file__).parent
    template_path = base_path / "templates" / "minuta_template.yaml"
    extracted_path = base_path / "output" / "extracted_data.json"

    print(f"Template: {template_path}")
    print(f"Extracted data: {extracted_path}")

    # Load extracted data
    if not extracted_path.exists():
        print("Error: extracted_data.json not found. Run extractor.py first.")
        return

    with open(extracted_path, "r", encoding="utf-8") as f:
        extracted_data = json.load(f)

    # Run injection
    result = inject_values(template_path, extracted_data)

    # Print results
    print("\n" + "="*60)
    print("INJECTION RESULTS")
    print("="*60)
    print(f"Placeholders found: {len(result.placeholders_found)}")
    print(f"Placeholders filled: {len(result.placeholders_filled)}")
    print(f"Placeholders missing: {len(result.placeholders_missing)}")

    print("\nFilled placeholders:")
    for p in result.placeholders_filled:
        print(f"  - {p}")

    if result.placeholders_missing:
        print("\nMissing placeholders:")
        for p in result.placeholders_missing:
            print(f"  - {p}")

    # Save filled document
    output_path = base_path / "output" / "filled_document.txt"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(result.filled_text)
    print(f"\nFilled document saved to: {output_path}")

    # Preview first 2000 characters
    print("\n" + "="*60)
    print("DOCUMENT PREVIEW (first 2000 chars)")
    print("="*60)
    print(result.filled_text[:2000])
    if len(result.filled_text) > 2000:
        print("...")


if __name__ == "__main__":
    main()
