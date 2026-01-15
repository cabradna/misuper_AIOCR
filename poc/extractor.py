"""
Extractor Module - PDF to JSON extraction using Google Gemini

This module extracts field values from PDF documents using:
1. Gemini's multimodal capabilities (PDF reading)
2. JSON Schema for structured output

Uses the new google-genai SDK (replaces deprecated google-generativeai)

Reference: design.md Section 4
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from google import genai
from google.genai import types


# Type aliases
SchemaDict = Dict[str, Any]
ExtractedData = Dict[str, Optional[str]]


@dataclass
class ExtractionResult:
    """Result of PDF extraction."""
    data: ExtractedData
    raw_response: str
    model_used: str


def load_schema(schema_path: Path) -> SchemaDict:
    """
    Load and validate JSON Schema from file.

    Args:
        schema_path: Path to JSON Schema file

    Returns:
        Parsed schema dictionary

    Raises:
        FileNotFoundError: If schema file doesn't exist
        json.JSONDecodeError: If schema is invalid JSON
    """
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found: {schema_path}")

    with open(schema_path, "r", encoding="utf-8") as f:
        schema = json.load(f)

    return schema


def convert_schema_types(schema: SchemaDict) -> SchemaDict:
    """
    Convert JSON Schema types to Gemini format (uppercase).

    JSON Schema uses: string, integer, number, object, array, boolean
    Gemini uses: STRING, INTEGER, NUMBER, OBJECT, ARRAY, BOOLEAN
    """
    type_map = {
        "string": "STRING",
        "integer": "INTEGER",
        "number": "NUMBER",
        "object": "OBJECT",
        "array": "ARRAY",
        "boolean": "BOOLEAN",
    }

    def convert_property(prop: dict) -> dict:
        result = {}
        for key, value in prop.items():
            if key == "type" and isinstance(value, str):
                result[key] = type_map.get(value.lower(), value.upper())
            elif key == "properties" and isinstance(value, dict):
                result[key] = {k: convert_property(v) for k, v in value.items()}
            elif key == "items" and isinstance(value, dict):
                result[key] = convert_property(value)
            else:
                result[key] = value
        return result

    return convert_property(schema)


def build_extraction_prompt(schema: SchemaDict) -> str:
    """
    Build prompt instructing Gemini to extract fields from document.

    Args:
        schema: JSON Schema with field definitions

    Returns:
        Extraction prompt string
    """
    # Build field descriptions from schema
    field_descriptions = []
    properties = schema.get("properties", {})

    for field_name, field_def in properties.items():
        desc = field_def.get("description", "")
        field_type = field_def.get("type", "string")
        field_descriptions.append(f"- {field_name} ({field_type}): {desc}")

    fields_text = "\n".join(field_descriptions)

    prompt = f"""Eres un especialista en extracción de documentos. Tu tarea es extraer valores específicos de este documento PDF.

INSTRUCCIONES:
1. Lee el documento completo cuidadosamente
2. Extrae ÚNICAMENTE los valores que coincidan con los campos solicitados
3. Devuelve los valores EXACTAMENTE como aparecen en el documento
4. Para campos no encontrados, devuelve null
5. NO inventes ni inferir valores - solo extrae lo que existe

CAMPOS A EXTRAER:
{fields_text}

Devuelve un objeto JSON con los valores extraídos."""

    return prompt


def extract_from_pdf_with_schema(
    pdf_path: Path,
    schema: SchemaDict,
    api_key: str,
    model: str = "gemini-3-pro-preview"
) -> ExtractionResult:
    """
    Extract field values from PDF using Gemini with an inline schema.

    Args:
        pdf_path: Path to source PDF file
        schema: JSON Schema as dict (not a path)
        api_key: Gemini API key
        model: Gemini model name

    Returns:
        ExtractionResult with extracted data

    Raises:
        FileNotFoundError: If PDF not found
        RuntimeError: If Gemini API call fails
    """
    # Validate inputs
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    # Initialize Gemini client
    client = genai.Client(api_key=api_key)

    # Build the response schema for structured output
    gemini_schema = convert_schema_types({
        "type": "object",
        "properties": schema.get("properties", {}),
        "required": schema.get("required", [])
    })

    # Build extraction prompt
    prompt = build_extraction_prompt(schema)

    # Upload PDF file
    print(f"Uploading PDF: {pdf_path}")
    uploaded_file = client.files.upload(file=pdf_path)
    print(f"Upload complete: {uploaded_file.name}")

    # Call Gemini API with structured output
    print("Calling Gemini API for extraction...")
    try:
        response = client.models.generate_content(
            model=model,
            contents=[uploaded_file, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=gemini_schema,
            ),
        )
        raw_response = response.text
        print("Extraction complete.")
    except Exception as e:
        raise RuntimeError(f"Gemini API call failed: {e}")

    # Parse JSON response
    try:
        extracted_data = json.loads(raw_response)
    except json.JSONDecodeError as e:
        print(f"Warning: Could not parse JSON response: {e}")
        print(f"Raw response: {raw_response}")
        extracted_data = {}

    return ExtractionResult(
        data=extracted_data,
        raw_response=raw_response,
        model_used=model
    )


def extract_from_pdf(
    pdf_path: Path,
    schema_path: Path,
    api_key: str,
    model: str = "gemini-3-pro-preview"
) -> ExtractionResult:
    """
    Extract field values from PDF using Gemini.

    Args:
        pdf_path: Path to source PDF file
        schema_path: Path to JSON Schema file
        api_key: Gemini API key
        model: Gemini model name

    Returns:
        ExtractionResult with extracted data

    Raises:
        FileNotFoundError: If PDF or schema not found
        ValueError: If schema is invalid
        RuntimeError: If Gemini API call fails
    """
    # Load schema and delegate to the inline version
    schema = load_schema(schema_path)
    return extract_from_pdf_with_schema(pdf_path, schema, api_key, model)


def main():
    """Test extraction with sample files."""
    from dotenv import load_dotenv

    # Load environment
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        print("Error: GEMINI_API_KEY not found in environment")
        return

    # Define paths
    base_path = Path(__file__).parent.parent
    pdf_path = base_path / "misuper_docs" / "LOI LT MASAGUA.pdf"
    schema_path = Path(__file__).parent / "schemas" / "minuta_schema.json"

    print(f"PDF: {pdf_path}")
    print(f"Schema: {schema_path}")

    # Run extraction
    result = extract_from_pdf(pdf_path, schema_path, api_key)

    # Print results
    print("\n" + "="*60)
    print("EXTRACTION RESULTS")
    print("="*60)
    print(f"Model: {result.model_used}")
    print(f"Fields extracted: {len(result.data)}")
    print("\nExtracted Data:")
    print(json.dumps(result.data, indent=2, ensure_ascii=False))

    # Save results
    output_path = Path(__file__).parent / "output" / "extracted_data.json"
    output_path.parent.mkdir(exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result.data, f, indent=2, ensure_ascii=False)
    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    main()
