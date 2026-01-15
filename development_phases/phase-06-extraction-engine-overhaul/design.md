# Phase 06 — Extraction Engine Overhaul: Design

## Overview

This phase restructures `graph_extraction/` to fix broken Layer 2, add logging, and consolidate duplicate code. The design is **minimal** — we fix what's broken without over-engineering.

### Design Principles

1. **Fix, don't rebuild** — Layer 1 works; keep it working
2. **Single source of truth** — One schema, one normalize function
3. **Observable** — Every LLM call and node execution is logged
4. **Configurable** — All tunable parameters in YAML
5. **No dead code** — Every parameter must be used

---

## Architecture

### Current Structure (Known Issues)

```
graph_extraction/
├── config.py              # Pydantic settings (hardcoded defaults)
├── llm_client.py          # No logging
├── nodes/
│   ├── bulk_sampler.py    # Works (74.2% accuracy)
│   ├── passage_sampler.py # BROKEN - returns null for ALL fields (root cause UNKNOWN)
│   └── ...
├── prompts/
│   ├── bulk_extraction.yaml    # Layer 1 prompt template
│   └── passage_extraction.yaml # Layer 2 prompt template
└── schemas/
    └── minuta_schema.json # 43 fields (diverged from poc/)
```

### Target Structure (With Logging for Investigation)

```
graph_extraction/
├── config.py              # Loads from config.yaml
├── config.yaml            # NEW: All tunable parameters
├── llm_client.py          # WITH logging (to diagnose issues)
├── utils/
│   ├── __init__.py        # NEW
│   └── normalize.py       # NEW: Single normalization module
├── nodes/
│   ├── bulk_sampler.py    # WITH logging
│   ├── passage_sampler.py # WITH diagnostic logging (to find root cause)
│   └── ...                # All nodes with logging
├── prompts/
│   ├── bulk_extraction.yaml    # Layer 1 prompt template
│   └── passage_extraction.yaml # Layer 2 prompt template
└── schemas/
    └── minuta_schema.json # Single source of truth
```

---

## Component Design

### 1. Configuration (config.yaml)

**New file**: `graph_extraction/config.yaml`

```yaml
# Graph Extraction Configuration
# All tunable parameters in one place

llm:
  base_url: "http://localhost:8000/v1"
  model: "qwen3-1.7b"
  temperature: 0.0
  max_tokens: 4096

extraction:
  n_samples: 3  # Number of extraction passes for consensus

passage_retrieval:
  cluster_threshold: 600   # chars - cluster nearby keyword matches
  passage_window: 400      # chars - context around cluster center

logging:
  level: "INFO"  # DEBUG for full prompts/responses

paths:
  schema: "schemas/minuta_schema.json"
```

**Modified file**: `graph_extraction/config.py`

```python
import yaml
from pathlib import Path
from pydantic_settings import BaseSettings

class GraphConfig(BaseSettings):
    """Configuration loaded from YAML with env override support."""

    # LLM settings
    llm_base_url: str = "http://localhost:8000/v1"
    llm_model: str = "qwen3-1.7b"
    llm_temperature: float = 0.0
    llm_max_tokens: int = 4096

    # Extraction settings
    n_samples: int = 3

    # Passage retrieval settings
    cluster_threshold: int = 600
    passage_window: int = 400

    # Logging
    log_level: str = "INFO"

    @classmethod
    def from_yaml(cls, path: Path | None = None) -> "GraphConfig":
        """Load config from YAML file."""
        if path is None:
            path = Path(__file__).parent / "config.yaml"

        if path.exists():
            with open(path) as f:
                data = yaml.safe_load(f)
            # Flatten nested structure
            flat = {}
            if "llm" in data:
                flat["llm_base_url"] = data["llm"].get("base_url", cls.model_fields["llm_base_url"].default)
                flat["llm_model"] = data["llm"].get("model", cls.model_fields["llm_model"].default)
                flat["llm_temperature"] = data["llm"].get("temperature", cls.model_fields["llm_temperature"].default)
                flat["llm_max_tokens"] = data["llm"].get("max_tokens", cls.model_fields["llm_max_tokens"].default)
            if "extraction" in data:
                flat["n_samples"] = data["extraction"].get("n_samples", cls.model_fields["n_samples"].default)
            if "passage_retrieval" in data:
                flat["cluster_threshold"] = data["passage_retrieval"].get("cluster_threshold", cls.model_fields["cluster_threshold"].default)
                flat["passage_window"] = data["passage_retrieval"].get("passage_window", cls.model_fields["passage_window"].default)
            if "logging" in data:
                flat["log_level"] = data["logging"].get("level", cls.model_fields["log_level"].default)
            return cls(**flat)
        return cls()
```

---

### 2. Logging Infrastructure

**Modified file**: `graph_extraction/llm_client.py`

```python
import logging
import time
from typing import Any

logger = logging.getLogger("graph_extraction.llm")

def call_llm(prompt: str, temperature: float | None = None, max_tokens: int | None = None) -> str:
    """Call LLM with logging."""
    start = time.perf_counter()

    # Log request (truncated)
    logger.debug(f"LLM request: prompt={prompt[:500]}{'...' if len(prompt) > 500 else ''}")
    logger.debug(f"LLM params: temp={temperature}, max_tokens={max_tokens}")

    # ... existing LLM call code ...
    response_text = _make_llm_call(prompt, temperature, max_tokens)

    elapsed_ms = (time.perf_counter() - start) * 1000

    # Log response (truncated)
    logger.debug(f"LLM response: {response_text[:500]}{'...' if len(response_text) > 500 else ''}")
    logger.info(f"LLM call completed in {elapsed_ms:.0f}ms")

    return response_text
```

**Pattern for node files** (e.g., `nodes/bulk_sampler.py`):

```python
import logging

logger = logging.getLogger("graph_extraction.nodes.bulk_sampler")

def bulk_sample(state: ExtractionState) -> dict:
    """Run bulk extraction sampling."""
    logger.info("bulk_sampler: entering")

    # ... extraction logic ...

    extracted_count = len([v for v in result.values() if v is not None])
    logger.info(f"bulk_sampler: extracted {extracted_count} non-null fields")

    return {"bulk_samples": samples}
```

---

### 3. Normalization Module

**New file**: `graph_extraction/utils/normalize.py`

```python
"""
Single source of truth for value normalization.

Used for:
- Comparing extracted values across samples
- Deduplicating values in conflict resolution
- Preparing values for scoring
"""
from typing import Any

def normalize_value(value: Any) -> str | None:
    """
    Normalize a value for comparison.

    Rules:
    - None -> None
    - Empty string -> None
    - Strings: strip whitespace
    - Numbers: convert to string (preserve numeric precision)
    - Other: convert to string and strip

    Returns:
        Normalized string or None if empty/null.
    """
    if value is None:
        return None

    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None

    # Numbers: keep as-is after string conversion
    if isinstance(value, (int, float)):
        return str(value)

    # Fallback: stringify and strip
    return str(value).strip() or None


def normalize_for_comparison(value: Any) -> str | None:
    """
    Normalize value for fuzzy comparison (case-insensitive).

    Use this when comparing values for equality/similarity.
    Do NOT use for final output (preserves original case).
    """
    normalized = normalize_value(value)
    return normalized.lower() if normalized else None
```

---

### 4. Layer 2 Investigation & Fix

**ISSUE-003 Symptom**: Layer 2 returns null for ALL fields.

**Root Cause**: **UNKNOWN** — requires investigation with logging.

#### Layer 2 Architecture (Preserve Proven Patterns)

Layer 2 uses the same YAML + JSON schema pattern as Layer 1:

**KEEP (proven patterns):**
- `passage_extraction.yaml` — YAML template with $placeholder substitution
- `format_fields_from_schema()` — consistent field formatting
- JSON schema for field definitions

**REMOVE (unnecessary complexity):**
- mini-schema wrapper — just pass fields dict directly to format_fields_from_schema
- x-extraction parameter in build_passage_prompt — not used by passage_extraction.yaml

**ADD:**
- guided_json output enforcement — ensures LLM returns correct structure
- Diagnostic logging — to find root cause

#### Prompt Template (passage_extraction.yaml)

**CURRENT (verbose — causes empty {} from Qwen3-1.7B):**

```yaml
prompt: |-
  Eres un especialista en extracción de documentos. Tu tarea es extraer valores específicos de este fragmento de documento.

  Lee el fragmento cuidadosamente.
  Extrae únicamente los valores que coincidan con los campos solicitados.
  Devuelve los valores exactamente como aparecen en el texto.
  Para campos no encontrados en este fragmento, devuelve null.
  No inventes ni inferir valores.

  CAMPOS A EXTRAER:
  $fields_text

  FRAGMENTO DEL DOCUMENTO:
  ---
  $passage_text
  ---

  Devuelve un objeto JSON válido.
```

**PROPOSED (simplified — works with Qwen3-1.7B):**

```yaml
prompt: |-
  Extract these fields from the text:
  $fields_text

  Text:
  $passage_text

  Return JSON. Use null for fields not found.
```

**Rationale:**
- Small models (1.7B params) get overwhelmed by verbose instructions
- Tested via curl: verbose → `{}`, simplified → correct extraction
- Minimal prompt still includes: fields list, text, JSON instruction, null handling

**Placeholders (unchanged):**
- `$fields_text` — formatted field descriptions (via format_fields_from_schema)
- `$passage_text` — the ~800 char passage

#### Simplified build_passage_prompt()

```python
def build_passage_prompt(passage: str, fields_schema: dict) -> str:
    """Build prompt for passage extraction.

    Uses YAML template + format_fields_from_schema (consistent with Layer 1).
    """
    # Format fields using the shared utility
    fields_text = format_fields_from_schema({"properties": fields_schema})

    # Load and substitute YAML template
    prompt = load_yaml_prompt("passage_extraction.yaml", {
        "fields_text": fields_text,
        "passage_text": passage,
    })

    return prompt
```

Note: No mini-schema wrapper. No x-extraction parameter. Just the fields dict.

#### Investigation Approach (Milestone 3)

1. **Add diagnostic logging to passage_sampler.py**:
   - Log keyword extraction results per field
   - Log number of matches found per field
   - Log clusters formed
   - Log actual prompt being sent to LLM
   - Log LLM response

2. **Run with DEBUG logging**:
   - Trace through entire Layer 2 code path
   - Identify WHERE nulls originate

3. **Fix based on evidence**:
   - Add guided_json output enforcement
   - Fix actual root cause once identified
   - Do NOT guess — only fix what logs reveal

---

### 5. Schema Consolidation

**Single source of truth**: `graph_extraction/schemas/minuta_schema.json`

Decision: Use the `poc/schemas/minuta_schema.json` structure (54 fields with `_texto` pairs) but without the LLM instruction mixed into descriptions.

**Schema loading**:

```python
# In any file that needs the schema
from pathlib import Path
import json

SCHEMA_PATH = Path(__file__).parent.parent / "schemas" / "minuta_schema.json"

def load_schema() -> dict:
    """Load the single source of truth schema."""
    with open(SCHEMA_PATH) as f:
        return json.load(f)
```

---

## Data Flow

### Extraction Pipeline

```
Input: PDF text + Schema
         │
         ▼
┌─────────────────────┐
│   bulk_sampler      │ ← Layer 1: Full document, YAML template
│   (n_samples runs)  │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│  passage_sampler    │ ← Layer 2: Targeted passages, YAML template
│  (per cluster)      │   (BROKEN - needs investigation)
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│   layer_fusion      │ ← Combines L1 + L2 results
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ conflict_resolver   │ ← Detects disagreements
└─────────────────────┘
         │
         ▼ (if conflicts)
┌─────────────────────┐
│ sat_disambiguator   │ ← Multiple choice resolution
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│     finalizer       │ ← Output formatting
└─────────────────────┘
         │
         ▼
Output: Extracted JSON
```

---

## Logging Format

### Log Levels

| Level | What's Logged | When to Use |
|-------|---------------|-------------|
| DEBUG | Full prompts, full responses, internal state | Development/debugging |
| INFO | Node entry/exit, field counts, timing | Normal operation |
| WARNING | Extraction failures, missing fields | Issues that don't stop execution |
| ERROR | LLM errors, parsing failures | Errors that affect results |

### Log Format

```
2026-01-13 10:30:45 INFO  graph_extraction.nodes.bulk_sampler - bulk_sampler: entering
2026-01-13 10:30:45 DEBUG graph_extraction.llm - LLM request: prompt=Eres un experto...
2026-01-13 10:30:47 INFO  graph_extraction.llm - LLM call completed in 2134ms
2026-01-13 10:30:47 INFO  graph_extraction.nodes.bulk_sampler - bulk_sampler: extracted 31 non-null fields
```

---

## Interface Contracts

### Config Interface

```python
@dataclass
class GraphConfig:
    # LLM
    llm_base_url: str
    llm_model: str
    llm_temperature: float
    llm_max_tokens: int

    # Extraction
    n_samples: int

    # Passage retrieval
    cluster_threshold: int
    passage_window: int

    # Logging
    log_level: str
```

### Normalization Interface

```python
def normalize_value(value: Any) -> str | None:
    """Normalize for storage/output."""
    ...

def normalize_for_comparison(value: Any) -> str | None:
    """Normalize for equality comparison (lowercase)."""
    ...
```

### Prompt Approach

**Layer 1 (Bulk)**: Uses YAML template (`bulk_extraction.yaml`) with placeholders:
- `$fields_text`, `$document_text`

**Layer 2 (Passage)**: Uses YAML template (`passage_extraction.yaml`) with placeholders:
- `$fields_text`, `$passage_text`
- Uses `format_fields_from_schema()` for consistent field formatting
- Add guided_json for output enforcement

---

## Testing Strategy

### Unit Tests

| Component | Test |
|-----------|------|
| `normalize_value()` | None handling, string stripping, number conversion |
| `normalize_for_comparison()` | Case insensitivity |
| `GraphConfig.from_yaml()` | YAML loading, default values |

### Integration Tests

| Test | Verification |
|------|--------------|
| Layer 2 logging | passage_sampler.py produces diagnostic logs |
| Logging infrastructure | LLM calls produce log output |
| Config loading | YAML changes affect behavior |

### Experiment Tests

| Experiment | Success Criteria |
|------------|------------------|
| 2.1 repeat | Layer 2 returns non-null values |
| 2.1.1 | Layer 2 accuracy measurable independently |

---

## Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Break Layer 1 | Baseline test before changes |
| Layer 2 root cause unclear | Add diagnostic logging BEFORE attempting fix |
| Config loading fails | Fallback to defaults |
| Logging overhead | Use appropriate levels |

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-01-13 | YAML config structure with nested keys | Matches mental model of grouped settings |
| 2026-01-13 | Two normalize functions | Need both exact and fuzzy comparison |
| 2026-01-13 | Logger names by module | Easy to filter in log output |
| 2026-01-13 | Keep poc/ schema as reference | It has the complete 54-field structure |
| 2026-01-13 | Remove stopwords and min_keyword_length | Field names ARE the keywords — no NLP needed |
| 2026-01-14 | PENDING: Simplify passage_extraction.yaml prompt | Verbose prompt causes empty {} from Qwen3-1.7B; simplified prompt extracts correctly (tested via curl) |
| 2026-01-14 | Abandon clustering-based Layer 2 | Median position algorithm fails when keywords are scattered; 9.7% accuracy even with simplified prompt |
| 2026-01-14 | New Layer 2: Single-field SAT reading comprehension | N operations (one per field), no clustering, uses schema description as question |
| 2026-01-14 | Schema converted to all-Spanish | Language consistency critical for small models (mixed Spanish/English confused Qwen3-1.7B) |
| 2026-01-14 | **FINDING**: Entity confusion is primary error source | Exp 2.1.3 showed 45% of errors (14/31) from extracting wrong party's data |
| 2026-01-14 | **REMOVED x-extraction metadata** | The `x-extraction` JSON schema extension (locale, documentType, excludeEntities, entityNotes) was adding noise without proven value. Field descriptions should be self-sufficient. Negative instructions ("NO EXTRAER de...") are less effective than positive guidance. Removed from schema and all code that processed it. |
| 2026-01-14 | Entity context belongs in field descriptions | Instead of separate metadata, entity guidance should be embedded directly in field descriptions (e.g., "Edad del arrendador (propietario), NO del arrendatario") |

---

## 6. Layer 2 v2: Single-Field SAT Extraction (NEW)

### Rationale

The original Layer 2 (passage_sampler.py with clustering) failed because:
1. Median position of scattered keyword matches lands in wrong passages
2. Even with simplified prompts, accuracy was only 9.7%
3. Clustering multiple fields per passage introduces ambiguity

### New Architecture

**Approach**: N individual LLM calls, one per field. No clustering. SAT reading comprehension style.

```
Layer 1 (bulk_sampler)
         │
         ▼
    For each field:
         │
         ▼
┌─────────────────────────────────┐
│  field_extractor                │ ← SAT reading comprehension prompt
│  (one field at a time)          │    Uses schema description as question
│  (full document as passage)     │    guided_json for output schema
└─────────────────────────────────┘
         │
         ▼
    layer_fusion (unchanged)
```

### Prompt Template

**File**: `graph_extraction/prompts/field_extraction.yaml`

```yaml
prompt: |-
  # Comprensión de lectura

  Lee el siguiente pasaje y responde la pregunta basándote únicamente en la información del texto.

  ---

  ## Pasaje

  $document_text

  ---

  ## Pregunta

  Según el texto, ¿cuál es **$description**?

  ---

  ## Formato de respuesta

  Responde con JSON usando la clave `$field_name`.

  **Ejemplos:**

  Pregunta: ¿cuál es la edad en años del representante?
  Texto: "...compareció el señor Juan Pérez, de cuarenta y siete años de edad..."
  Respuesta: `{"representante_edad": 47}`

  Pregunta: ¿cuál es el nombre del notario?
  Texto: "...el inmueble ubicado en zona diez..."
  Respuesta: `{"notario_nombre": null}`

  ---

  ## Tu respuesta
```

**Placeholders**:
- `$document_text` — full document text
- `$description` — from schema (e.g., "Edad en años del representante del arrendador")
- `$field_name` — field key (e.g., "arrendador_edad")

### Output Schema (guided_json)

Each LLM call uses a single-field JSON schema for output enforcement:

```python
def build_field_schema(field_name: str, field_def: dict) -> dict:
    """Build guided_json schema for single field extraction."""
    return {
        "type": "object",
        "properties": {
            field_name: field_def  # Directly from minuta_schema.json
        },
        "required": [field_name]
    }

# Example for arrendador_edad:
# {
#   "type": "object",
#   "properties": {
#     "arrendador_edad": {"type": "integer", "description": "Edad en años..."}
#   },
#   "required": ["arrendador_edad"]
# }
```

Pass to vLLM via `extra_body={"guided_json": schema}`.

### Implementation: field_extractor.py

**New file**: `graph_extraction/nodes/field_extractor.py`

```python
"""
Layer 2 v2: Single-field SAT reading comprehension extraction.

Replaces passage_sampler.py. No clustering. One LLM call per field.
"""
import logging
from typing import Any
from ..prompts.loader import load_yaml_prompt
from ..llm_client import call_llm

logger = logging.getLogger("graph_extraction.nodes.field_extractor")

def extract_single_field(
    document_text: str,
    field_name: str,
    field_def: dict
) -> Any:
    """
    Extract a single field using SAT reading comprehension prompt.

    Args:
        document_text: Full document text
        field_name: Field key (e.g., "arrendador_edad")
        field_def: Field definition from schema (type, description)

    Returns:
        Extracted value or None
    """
    description = field_def.get("description", field_name)

    # Build prompt from YAML template
    prompt = load_yaml_prompt("field_extraction.yaml", {
        "document_text": document_text,
        "description": description,
        "field_name": field_name,
    })

    # Build guided_json schema
    output_schema = {
        "type": "object",
        "properties": {
            field_name: field_def
        },
        "required": [field_name]
    }

    logger.debug(f"Extracting field: {field_name}")
    logger.debug(f"Description: {description}")

    # Call LLM with guided_json
    result = call_llm(
        prompt=prompt,
        guided_json=output_schema
    )

    # Parse response
    import json
    try:
        parsed = json.loads(result)
        value = parsed.get(field_name)
        logger.info(f"Field {field_name}: {value}")
        return value
    except json.JSONDecodeError:
        logger.warning(f"Failed to parse response for {field_name}: {result}")
        return None


def field_sample(state: dict) -> dict:
    """
    Node function: Extract all fields one at a time.

    Replaces passage_sample in the graph.
    """
    document_text = state["document_text"]
    schema = state["schema"]

    logger.info(f"field_extractor: starting ({len(schema['properties'])} fields)")

    results = {}
    for field_name, field_def in schema["properties"].items():
        value = extract_single_field(document_text, field_name, field_def)
        results[field_name] = value

    non_null = len([v for v in results.values() if v is not None])
    logger.info(f"field_extractor: extracted {non_null} non-null fields")

    return {"field_samples": [results]}  # List for compatibility with layer_fusion
```

### LLM Client Changes

**Modified**: `graph_extraction/llm_client.py`

Add `guided_json` parameter support:

```python
def call_llm(
    prompt: str,
    temperature: float | None = None,
    max_tokens: int | None = None,
    guided_json: dict | None = None  # NEW
) -> str:
    """Call LLM with optional guided_json output schema."""
    extra_body = {}
    if guided_json:
        extra_body["guided_json"] = guided_json

    response = client.chat.completions.create(
        model=config.llm_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature or config.llm_temperature,
        max_tokens=max_tokens or config.llm_max_tokens,
        extra_body=extra_body if extra_body else None
    )
    return response.choices[0].message.content
```

### Performance Considerations

| Factor | Impact | Mitigation |
|--------|--------|------------|
| N LLM calls per document | Higher latency | Parallelize with asyncio |
| Token usage | Higher (full doc × N) | Only run for fields Layer 1 missed |
| API costs | Higher | Configurable field subset |

**Optimization**: Only run Layer 2 on fields where Layer 1 returned null:

```python
def field_sample(state: dict) -> dict:
    """Only extract fields that Layer 1 missed."""
    bulk_results = state.get("bulk_results", {})

    # Only process fields Layer 1 missed
    fields_to_extract = {
        k: v for k, v in schema["properties"].items()
        if bulk_results.get(k) is None
    }

    logger.info(f"field_extractor: {len(fields_to_extract)} fields to extract (skipping {len(schema['properties']) - len(fields_to_extract)} already extracted)")
```

### Integration with Existing Pipeline

1. **Replace** `passage_sampler.py` node with `field_extractor.py` in graph
2. **Keep** `layer_fusion.py` unchanged (expects list of sample dicts)
3. **Keep** `conflict_resolver.py` unchanged
4. **Keep** `sat_disambiguator.py` unchanged

### Experiment Plan

**Experiment 2.1.3**: Layer 2 v2 (Single-Field SAT) — ✅ COMPLETED

**Results** (2026-01-14):
- Accuracy: **54.8%** (17/31 scorable fields)
- Coverage: 83.7% (36/43 non-null)
- Latency: 10,407ms (43 LLM calls)

**Success Criteria**:
- ✅ Accuracy > 9.7% (beats cluster-based 2.1.2) — **54.8%**
- ✅ Extracts at least some fields Layer 1 missed
- N/A Layer 1 not run in isolation test

---

### 6.1 Entity Confusion Problem (Discovered in Exp 2.1.3)

**Finding**: 45% of errors (14/31 missed fields) are due to entity confusion.

The LOI document contains TWO parties:
1. **Arrendador** (landlord): INMOBILIARIA MATER TERRA, rep. by Oscar Leonidas Cabrera Escalante
2. **Arrendatario** (tenant): UNISUPER, rep. by another person

The model extracts data from the wrong party because:
1. Both parties have similar field patterns (name, age, CUI, address, profession)
2. The prompt doesn't specify WHICH party to extract

### 6.2 Entity Context Fix (Proposed)

**Decision (2026-01-14)**: x-extraction metadata was removed as unnecessary noise. Entity context should be embedded directly in field descriptions.

**Approach**: Improve field descriptions to be self-sufficient.

**Example field description improvements**:

```json
{
  "arrendador_edad": {
    "type": "integer",
    "description": "Edad en años del representante del ARRENDADOR (propietario). NO confundir con el arrendatario."
  },
  "arrendador_cui": {
    "type": "string",
    "description": "Código Único de Identificación (CUI) del representante del ARRENDADOR. NO del arrendatario."
  }
}
```

**Why this is better than x-extraction**:
1. Self-contained — each field has its own guidance
2. Positive instructions — "extract from X" rather than "don't extract from Y"
3. No metadata parsing — simpler code path
4. Clearer for models — guidance is in context where it's used

**Expected Impact**:
- Fix ~10 of 14 entity confusion errors
- Accuracy improvement: 54.8% → ~85%+
- Remaining errors: field mapping issues (folio vs finca number)

---

## Implementation Notes

### 2026-01-14: x-extraction Removal and Entity Disambiguation

**What was done:**

1. **Removed x-extraction metadata** from schema and all code:
   - `graph_extraction/schemas/minuta_schema.json` — removed x-extraction block
   - `graph_extraction/nodes/bulk_sampler.py` — removed x-extraction parsing
   - `graph_extraction/prompts/bulk_extraction.yaml` — removed placeholders ($locale, $doc_context, $exclude_text, $notes_text)
   - `benchmark/extract_v2.py` — removed x-extraction parsing
   - `poc/extractor.py` — removed x-extraction parsing
   - `poc/schemas/minuta_schema.json` — removed x-extraction block
   - `CLAUDE.md` — removed x-extraction documentation

2. **Updated field descriptions** for entity disambiguation (10 fields):
   - Pattern: UPPERCASE key term + "(dueño del inmueble)" definition + "NO del arrendatario" exclusion
   - Keeps all original useful context (units, etc.)
   - Self-sufficient — no external metadata needed

**Rationale:**
- x-extraction added noise to prompts without proven value
- Negative instructions ("NO EXTRAER de...") less effective than positive guidance
- Self-contained field descriptions are clearer for small models
- Simpler code path with no metadata parsing

**Files modified:**
- `graph_extraction/schemas/minuta_schema.json`
- `graph_extraction/nodes/bulk_sampler.py`
- `graph_extraction/prompts/bulk_extraction.yaml`
- `benchmark/extract_v2.py`
- `poc/extractor.py`
- `poc/schemas/minuta_schema.json`
- `CLAUDE.md`

**Next step:** Run Experiment 2.1.5 to validate improved accuracy.

### 2026-01-15: Phase 4 vs Phase 6 Accuracy Investigation

**What was investigated:**

Phase 4 claimed 91.7% accuracy with Qwen3-1.7B, but Phase 6 experiments show lower results:
- Exp 1.1 (bulk extraction): 74.2%
- Exp 2.1.3-2.1.5 (SAT extraction): 54-58%
- Exp 2.1.4 (dual-layer): 0% (bulk returned empty `{}`)

**Key findings:**

1. **Schema difference inflated Phase 4 score**: The poc schema (54 fields) included 11 `_texto` pairs that count as "free points" — if the model extracts the number, it likely also gets the Spanish text version correct. Adjusted Phase 4 estimate: ~90.3% on 31 fields.

2. **vLLM config may cause Exp 2.1.4 failure**: Exp 1.1 used default config (max_model_len=8192) and got 74.2%. Exp 2.1.4 used max_model_len=16384 and got 0%. This configuration difference is a prime suspect.

3. **Layer 2 at 58% is reasonable**: For a 1.7B model doing 43 individual extractions with entity confusion challenges, 58% is acceptable. The remaining 42% of errors are primarily entity confusion (arrendador vs arrendatario), which requires semantic understanding beyond prompt engineering.

4. **8 fields consistently fail** across all experiments (propiedad_*, local_area_m2, exclusividad_lista). These are NOT entity confusion — the model simply doesn't extract them.

**Next steps:**

See INVESTIGATION-FINDINGS.md for Layer 1 isolation experiment plan (Exp 3.1-3.4):
- Exp 3.2: vLLM config sweep (identify if config causes bulk failure)
- Exp 3.1: Reproduce Phase 4 exactly (verify baseline claim)
- Exp 3.3/3.4: Schema and prompt complexity analysis
