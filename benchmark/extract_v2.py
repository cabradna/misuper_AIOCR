"""
Benchmark v2.0 Extraction Script

Minimal extraction script for single-model testing.
Mirrors poc/extractor.py but targets local vLLM/Ollama servers.

Usage:
    python extract_v2.py --model qwen3-4b --backend vllm
    python extract_v2.py --model qwen3:0.6b --backend ollama
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

# OpenAI client for vLLM/Ollama compatibility
from openai import OpenAI


# Paths (relative to project root)
PROJECT_ROOT = Path(__file__).parent.parent
DOCUMENT_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_LT_MASAGUA.md"
GROUND_TRUTH_PATH = PROJECT_ROOT / "misuper_docs" / "LOI_ground_truth.json"
SCHEMA_PATH = PROJECT_ROOT / "poc" / "schemas" / "minuta_schema.json"
RESULTS_DIR = PROJECT_ROOT / "benchmark" / "results-v2"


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


def build_extraction_prompt(document: str, schema: dict) -> str:
    """
    Build extraction prompt.
    """
    # Build field descriptions
    field_descriptions = []
    properties = schema.get("properties", {})
    for field_name, field_def in properties.items():
        desc = field_def.get("description", "")
        field_type = field_def.get("type", "string")
        field_descriptions.append(f"- {field_name} ({field_type}): {desc}")

    fields_text = "\n".join(field_descriptions)

    prompt = f"""Eres un especialista en extracción de documentos. Tu tarea es extraer valores específicos de este documento.

INSTRUCCIONES:
1. Lee el documento completo cuidadosamente
2. Extrae ÚNICAMENTE los valores que coincidan con los campos solicitados
3. Devuelve los valores EXACTAMENTE como aparecen en el documento
4. Para campos no encontrados, devuelve null
5. NO inventes ni inferir valores - solo extrae lo que existe

CAMPOS A EXTRAER:
{fields_text}

DOCUMENTO:
---
{document}
---

Devuelve SOLO un objeto JSON válido con los valores extraídos. Sin explicaciones."""

    return prompt


def normalize_value(value: Any) -> Any:
    """Normalize a value for comparison."""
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

    Returns metrics dict.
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

        # Compare
        if norm_expected == norm_got:
            fields_correct += 1
            field_details[field] = {"status": "correct", "expected": expected, "got": got}
        else:
            # Try numeric comparison
            if isinstance(norm_expected, (int, float)):
                try:
                    if float(norm_got) == norm_expected:
                        fields_correct += 1
                        field_details[field] = {"status": "correct", "expected": expected, "got": got}
                        continue
                except (ValueError, TypeError):
                    pass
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


def extract_with_vllm(prompt: str, model_name: str, port: int = 8000) -> tuple[dict, dict]:
    """
    Call vLLM server for extraction.

    Returns: (extracted_data, metadata)
    """
    client = OpenAI(
        base_url=f"http://localhost:{port}/v1",
        api_key="not-needed",
    )

    start_time = time.time()

    response = client.chat.completions.create(
        model="benchmark-model",  # vLLM served-model-name
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        # NOTE: max_tokens removed - some models (Qwen3) use internal "thinking" tokens
        # that count against max_tokens, causing premature termination
        response_format={"type": "json_object"},  # Enforce JSON output
    )

    latency_ms = int((time.time() - start_time) * 1000)

    raw_response = response.choices[0].message.content
    tokens_in = response.usage.prompt_tokens if response.usage else 0
    tokens_out = response.usage.completion_tokens if response.usage else 0

    # Parse JSON from response
    try:
        # Try to extract JSON from response
        text = raw_response.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        extracted = json.loads(text.strip())
    except json.JSONDecodeError as e:
        extracted = {"_parse_error": str(e), "_raw": raw_response[:500]}

    metadata = {
        "latency_ms": latency_ms,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "raw_response_length": len(raw_response),
    }

    return extracted, metadata


def extract_with_ollama(prompt: str, model_name: str, port: int = 11434) -> tuple[dict, dict]:
    """
    Call Ollama server for extraction.

    Returns: (extracted_data, metadata)
    """
    client = OpenAI(
        base_url=f"http://localhost:{port}/v1",
        api_key="ollama",
    )

    start_time = time.time()

    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        # NOTE: max_tokens removed - some models use internal "thinking" tokens
        response_format={"type": "json_object"},  # Enforce JSON output
    )

    latency_ms = int((time.time() - start_time) * 1000)

    raw_response = response.choices[0].message.content
    tokens_in = response.usage.prompt_tokens if response.usage else 0
    tokens_out = response.usage.completion_tokens if response.usage else 0

    # Parse JSON from response (should be clean JSON with response_format set)
    try:
        text = raw_response.strip()
        # Still handle markdown blocks in case model ignores response_format
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        extracted = json.loads(text.strip())
    except json.JSONDecodeError as e:
        extracted = {"_parse_error": str(e), "_raw": raw_response[:500]}

    metadata = {
        "latency_ms": latency_ms,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "raw_response_length": len(raw_response),
    }

    return extracted, metadata


def run_test(model_name: str, backend: str, port: Optional[int] = None) -> dict:
    """
    Run a single extraction test.

    Returns full result dict ready to save.
    """
    # Defaults
    if port is None:
        port = 8000 if backend == "vllm" else 11434

    print(f"\n{'='*60}")
    print(f"BENCHMARK v2.0 TEST")
    print(f"Model: {model_name}")
    print(f"Backend: {backend}")
    print(f"Port: {port}")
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

    # Build prompt
    print("[PROMPT] Building extraction prompt...")
    prompt = build_extraction_prompt(document, schema)
    print(f"[PROMPT] Prompt length: {len(prompt)} chars")

    # Run extraction
    print(f"\n[EXTRACT] Calling {backend} server...")
    try:
        if backend == "vllm":
            extracted, meta = extract_with_vllm(prompt, model_name, port)
        elif backend == "ollama":
            extracted, meta = extract_with_ollama(prompt, model_name, port)
        else:
            raise ValueError(f"Unknown backend: {backend}")

        status = "success"
        error = None
        print(f"[EXTRACT] Complete in {meta['latency_ms']}ms")

    except Exception as e:
        extracted = {}
        meta = {"latency_ms": 0, "tokens_in": 0, "tokens_out": 0}
        status = "failed"
        error = str(e)
        print(f"[EXTRACT] FAILED: {error}")

    # Score
    print("\n[SCORE] Scoring extraction...")
    if "_parse_error" in extracted:
        print(f"[SCORE] WARNING: JSON parse failed: {extracted.get('_parse_error')}")
        scores = {
            "fields_correct": 0,
            "fields_total": scorable,
            "accuracy_pct": 0,
            "fields_extracted": 0,
            "hallucinations": 0,
            "field_details": {},
        }
        error = f"JSON parse error: {extracted.get('_parse_error')}"
        status = "parse_error"
    else:
        scores = score_extraction(extracted, ground_truth)

    print(f"[SCORE] Accuracy: {scores['accuracy_pct']}% ({scores['fields_correct']}/{scores['fields_total']})")
    print(f"[SCORE] Fields extracted: {scores['fields_extracted']}")
    print(f"[SCORE] Hallucinations: {scores['hallucinations']}")

    # Post-test GPU check
    vram_after = get_gpu_memory()
    print(f"\n[POST-TEST] GPU Memory: {vram_after} MiB")

    # Build result
    result = {
        "model": model_name,
        "backend": backend,
        "timestamp": datetime.now().isoformat(),
        "status": status,
        "metrics": {
            "fields_correct": scores["fields_correct"],
            "fields_total": scores["fields_total"],
            "accuracy_pct": scores["accuracy_pct"],
            "fields_extracted": scores["fields_extracted"],
            "hallucinations": scores["hallucinations"],
            "latency_ms": meta["latency_ms"],
            "tokens_in": meta["tokens_in"],
            "tokens_out": meta["tokens_out"],
        },
        "gpu": {
            "vram_before_mb": vram_before,
            "vram_after_mb": vram_after,
        },
        "error": error,
        "extraction_result": extracted if "_parse_error" not in extracted else None,
        "field_details": scores.get("field_details", {}),
    }

    return result


def save_result(result: dict, model_name: str):
    """Save result to JSON file."""
    # Sanitize model name for filename
    safe_name = model_name.replace("/", "_").replace(":", "_")
    result_path = RESULTS_DIR / f"{safe_name}.json"

    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"\n[SAVED] {result_path}")


def main():
    parser = argparse.ArgumentParser(description="Benchmark v2.0 Extraction Test")
    parser.add_argument("--model", required=True, help="Model name (e.g., qwen3-4b)")
    parser.add_argument("--backend", required=True, choices=["vllm", "ollama"], help="Backend to use")
    parser.add_argument("--port", type=int, help="Server port (default: 8000 for vLLM, 11434 for Ollama)")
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
    result = run_test(args.model, args.backend, args.port)

    # Print summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"Model: {result['model']}")
    print(f"Status: {result['status']}")
    print(f"Accuracy: {result['metrics']['accuracy_pct']}%")
    print(f"Correct: {result['metrics']['fields_correct']}/{result['metrics']['fields_total']}")
    print(f"Latency: {result['metrics']['latency_ms']}ms")
    if result['error']:
        print(f"Error: {result['error']}")

    # Save if requested
    if args.save:
        save_result(result, args.model)

    # Return non-zero exit code on failure
    if result['status'] != 'success':
        sys.exit(1)


if __name__ == "__main__":
    main()
