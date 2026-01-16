# Phase 05 — LangGraph Reasoning Engine: Design

## Overview

This document defines the technical architecture for a **LangGraph-based multi-sample extraction engine** that enhances small language model (SLM) accuracy through consensus voting and SAT-style disambiguation.

### Design Principles

1. **Document-agnostic** — Works with any document type given a schema
2. **User-friendly schemas** — No entity definitions or chunking hints required
3. **Reuse proven prompts** — Bulk extraction uses POC's `build_extraction_prompt()`
4. **SAT-style disambiguation** — Multiple choice questions leverage LLM training
5. **LLM-reported confidence** — Model returns confidence, not calculated from frequency
6. **YAML prompt templates** — Use `$placeholder` syntax for maintainability
7. **Constrain outputs** — vLLM structured output for schema compliance

---

## Architecture

### System Diagram (Dual-Layer Extraction)

The extraction engine uses **two independent layers** with different failure modes, then fuses results to detect agreements and disagreements.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│               LangGraph Dual-Layer Extraction Engine                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐                                       │
│  │ Document Text│───▶│  Initialize  │                                       │
│  │  (markdown)  │    │              │                                       │
│  └──────────────┘    └──────┬───────┘                                       │
│                             │                                                │
│              ┌──────────────┴──────────────┐                                │
│              ▼                              ▼                                │
│  ┌───────────────────────┐    ┌───────────────────────┐                     │
│  │    LAYER 1: BULK      │    │   LAYER 2: PASSAGE    │                     │
│  │  (Full Document)      │    │  (Targeted Passages)  │                     │
│  │                       │    │                       │                     │
│  │  Input: 14K chars     │    │  Input: ~800 chars    │                     │
│  │  Strength: Context    │    │  Strength: Focus      │                     │
│  │  Weakness: Attention  │    │  Weakness: Retrieval  │                     │
│  │           dilution    │    │           gaps        │                     │
│  └───────────┬───────────┘    └───────────┬───────────┘                     │
│              │                             │                                 │
│              └──────────────┬──────────────┘                                │
│                             ▼                                                │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ LAYER FUSION: Compare results per field                               │   │
│  │ ┌─────────────────────────────────────────────────────────────────┐  │   │
│  │ │  For each field:                                                 │  │   │
│  │ │  ├── Both layers agree (same value)  → AGREEMENT                 │  │   │
│  │ │  ├── Both layers null                → ABSENT                    │  │   │
│  │ │  ├── One null, one value             → SINGLE_SOURCE             │  │   │
│  │ │  └── Different non-null values       → DISAGREEMENT              │  │   │
│  │ └─────────────────────────────────────────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                             │                                                │
│                             ▼                                                │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ FINALIZER: Aggregate results                                          │   │
│  │ ├── Agreements: use the agreed value                                 │   │
│  │ ├── Single source: use available value                               │   │
│  │ ├── Disagreements: flag for resolution                               │   │
│  │ └── Track agreement/disagreement counts per field                    │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                             │                                                │
│                             ▼                                                │
│                    ┌──────────────────────────────┐                          │
│                    │    Final Output              │                          │
│                    │ {                            │                          │
│                    │   extracted_data: {...},    │                          │
│                    │   layer_comparison: {...},  │                          │
│                    │   audit_trail: [...]        │                          │
│                    │ }                            │                          │
│                    └──────────────────────────────┘                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Dual-Layer Rationale

| Layer | Input | Strength | Weakness | Failure Mode |
|-------|-------|----------|----------|--------------|
| **Layer 1 (Bulk)** | Full document (~14K chars) | Sees broad context, can infer | Attention dilution, needle-in-haystack | Misses deeply buried values |
| **Layer 2 (Passage)** | Targeted passages (~800 chars) | Focused attention, high recall | May miss context, retrieval can fail | Retrieval misses relevant passage |

**Key insight**: These failure modes are **orthogonal**. Agreement between layers is informative signal that neither layer alone provides.

### Layer Comparison Outcomes

| Layer 1 (Bulk) | Layer 2 (Passage) | Outcome | Action |
|----------------|-------------------|---------|--------|
| `"value_a"` | `"value_a"` | **AGREEMENT** | Use value, high confidence |
| `null` | `null` | **ABSENT** | Mark absent |
| `"value_a"` | `null` | **BULK_ONLY** | Use bulk (retrieval missed) |
| `null` | `"value_b"` | **PASSAGE_ONLY** | Use passage (recovered) |
| `"value_a"` | `"value_b"` | **DISAGREEMENT** | Flag for resolution |

**Note**: Confidence scoring will be developed after collecting experimental data on agreement/disagreement patterns.

### GPU Considerations

**Hardware**: GTX 4070 (12GB VRAM)

vLLM serves requests sequentially on a single GPU. "Parallel" in the graph means both requests are dispatched without Python blocking, but GPU processes them one at a time. This is acceptable—vLLM handles queuing efficiently.

```
Graph dispatches          GPU processes
─────────────────         ─────────────
Layer 1 request ──┐
                  ├──► vLLM ──► Sequential (batched if possible)
Layer 2 request ──┘
```

---

### Legacy Architecture (Single-Layer)

The original single-layer architecture is preserved below for reference:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│               LangGraph Multi-Sample Extraction Engine (v1)                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────────────────┐   │
│  │ Document Text│───▶│  Initialize  │───▶│    Extraction State          │   │
│  │  (markdown)  │    │              │    │  {document_text, schema,     │   │
│  └──────────────┘    └──────────────┘    │   n_samples, field_samples}  │   │
│                                          └──────────────┬───────────────┘   │
│                                                         │                    │
│                                                         ▼                    │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ BULK SAMPLER: Run extraction N times (N=3 default)                    │   │
│  │ ┌─────────────────────────────────────────────────────────────────┐  │   │
│  │ │  Sample 1 ──┐                                                    │  │   │
│  │ │  Sample 2 ──┼──► Accumulate per field ──► field_samples{}       │  │   │
│  │ │  Sample 3 ──┘                                                    │  │   │
│  │ └─────────────────────────────────────────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                          │                                   │
│                                          ▼                                   │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ CONFLICT RESOLVER: Per-field analysis (programmatic, no LLM)          │   │
│  │ ┌─────────────────────────────────────────────────────────────────┐  │   │
│  │ │  For each field:                                                 │  │   │
│  │ │  ├── Collapse identical values → unique_values[]                 │  │   │
│  │ │  ├── If 1 unique value → UNANIMOUS (accept immediately)          │  │   │
│  │ │  └── If >1 unique values → CONFLICT (needs SAT disambiguation)   │  │   │
│  │ └─────────────────────────────────────────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                          │                                   │
│                         ┌────────────────┴────────────────┐                  │
│                         ▼                                 ▼                  │
│                   Unanimous Fields              Conflicting Fields           │
│                   (skip to finalizer)           (need disambiguation)        │
│                                                         │                    │
│                                                         ▼                    │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ SAT DISAMBIGUATOR: Multiple choice reading comprehension              │   │
│  │ ┌─────────────────────────────────────────────────────────────────┐  │   │
│  │ │  For field "arrendador_nombre" with values [a, b, c]:            │  │   │
│  │ │                                                                  │  │   │
│  │ │  OPTIONS:                                                        │  │   │
│  │ │    A) Juan Perez Zaid                                            │  │   │
│  │ │    B) Juan P. Z.                                                 │  │   │
│  │ │    C) Juan Perez                                                 │  │   │
│  │ │    D) A y B                                                      │  │   │
│  │ │    E) B y C                                                      │  │   │
│  │ │    F) A y C                                                      │  │   │
│  │ │    G) Todas las anteriores                                       │  │   │
│  │ │    H) Ninguna de las anteriores                                  │  │   │
│  │ │                                                                  │  │   │
│  │ │  LLM returns: {"respuesta": "A", "confianza": 0.95}              │  │   │
│  │ └─────────────────────────────────────────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                          │                                   │
│                                          ▼                                   │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ FINALIZER: Aggregate results                                          │   │
│  │ ├── Unanimous fields: use the single value                           │   │
│  │ ├── Disambiguated fields: use SAT result + confidence                │   │
│  │ ├── "Ninguna" selection: null value                                  │   │
│  │ └── Build audit trail                                                │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                          │                                   │
│                                          ▼                                   │
│                    ┌──────────────────────────────┐                          │
│                    │    Final Output              │                          │
│                    │ {                            │                          │
│                    │   extracted_data: {...},    │                          │
│                    │   confidence_scores: {...}, │                          │
│                    │   audit_trail: [...]        │                          │
│                    │ }                            │                          │
│                    └──────────────────────────────┘                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Component Breakdown

| Component | Responsibility | Input | Output |
|-----------|---------------|-------|--------|
| **Initialize** | Set up extraction state | Document text + schema + config | Initialized state |
| **BulkSampler** | Run bulk extraction N times (Layer 1) | State with document + schema | bulk_extractions per field |
| **PassageSampler** | Schema-driven passage extraction (Layer 2) | State with document + schema | passage_extractions per field |
| **LayerFusion** | Compare Layer 1 and Layer 2 results | Both extraction results | layer_comparison, agreements, disagreements |
| **ConflictResolver** | Handle disagreements between layers | layer_comparison | resolved values |
| **Finalizer** | Aggregate results, build audit trail | All state | extracted_data, layer_comparison, audit_trail |

**Note**: PDF/OCR text extraction is **out of scope** — the graph receives pre-extracted document text (e.g., `misuper_docs/LOI_LT_MASAGUA.md`).

---

## Layer 2: Schema-Driven Passage Extraction

### Design Principles

1. **Schema is the source of truth** — Field descriptions drive retrieval, no hardcoded document-specific patterns
2. **Generalizable** — Works with any schema and document type without modification
3. **Organic grouping** — Fields that match the same passage are extracted together (emerges from document structure)

### Algorithm Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│ Schema-Driven Passage Extraction                                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  STEP 1: Extract keywords from field descriptions                    │
│  ────────────────────────────────────────────────                    │
│  "propiedad_numero" → description: "Número de finca inscrita en     │
│   el Registro de la Propiedad..."                                   │
│  Keywords: ["propiedad", "numero", "Registro", "Propiedad", "finca"]│
│                                                                      │
│  STEP 2: Search document for keyword matches                         │
│  ───────────────────────────────────────────                         │
│  For each field, find positions where keywords appear               │
│  propiedad_numero → matches at char 1842                            │
│  propiedad_folio  → matches at char 1890                            │
│  propiedad_libro  → matches at char 1920                            │
│                                                                      │
│  STEP 3: Cluster by proximity (organic grouping)                     │
│  ───────────────────────────────────────────────                     │
│  Positions within THRESHOLD chars → same passage                    │
│  Cluster: [1842, 1890, 1920] → center=1884                          │
│  Fields: [propiedad_numero, propiedad_folio, propiedad_libro]       │
│                                                                      │
│  STEP 4: Extract passage windows                                     │
│  ───────────────────────────────                                     │
│  For each cluster, extract text window around center                │
│  Passage: doc[1400:2400] (~1000 chars)                              │
│                                                                      │
│  STEP 5: LLM extraction from focused context                         │
│  ───────────────────────────────────────────                         │
│  Call LLM with passage + mini-schema (only clustered fields)        │
│  Fewer tokens, focused attention → better recall                    │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Keyword Extraction

Extract search terms from field name and description without NLP dependencies:

```python
STOPWORDS = {"de", "del", "la", "el", "en", "a", "o", "y", "que", "con",
             "para", "por", "un", "una", "los", "las", "es", "son", "como",
             "tipo", "solo", "número", "puede", "aparecer"}

def extract_search_terms(field_name: str, description: str) -> list[str]:
    """Extract search terms from field name and description."""
    # Start with field name parts
    terms = field_name.split("_")  # ["propiedad", "numero"]

    # Add significant words from description (≥4 chars, not stopwords)
    words = re.findall(r'\b[a-záéíóúñü]{4,}\b', description.lower())
    terms.extend([w for w in words if w not in STOPWORDS])

    # Deduplicate, preserve order
    seen = set()
    return [t for t in terms if not (t in seen or seen.add(t))]
```

### Clustering Algorithm

Fields whose keyword matches are near each other in the document are grouped:

```python
CLUSTER_THRESHOLD = 600  # chars

def cluster_by_proximity(field_positions: dict[str, int]) -> list[dict]:
    """Group fields whose match positions are within threshold."""
    # Sort by position
    sorted_fields = sorted(field_positions.items(), key=lambda x: x[1])

    clusters = []
    current_cluster = {"fields": [], "positions": []}

    for field, pos in sorted_fields:
        if not current_cluster["positions"]:
            current_cluster["fields"].append(field)
            current_cluster["positions"].append(pos)
        elif pos - current_cluster["positions"][-1] <= CLUSTER_THRESHOLD:
            # Within threshold, add to current cluster
            current_cluster["fields"].append(field)
            current_cluster["positions"].append(pos)
        else:
            # Start new cluster
            clusters.append({
                "fields": current_cluster["fields"],
                "center": median(current_cluster["positions"]),
            })
            current_cluster = {"fields": [field], "positions": [pos]}

    # Don't forget last cluster
    if current_cluster["fields"]:
        clusters.append({
            "fields": current_cluster["fields"],
            "center": median(current_cluster["positions"]),
        })

    return clusters
```

### Why Grouping Emerges Organically

| Scenario | Hardcoded Groups | Schema-Driven |
|----------|------------------|---------------|
| New document type | Need new config | Works automatically |
| Fields move in doc | Groups break | Re-clusters naturally |
| Schema changes | Update config | Just update schema |
| Different field density | Fixed groups | Adapts to structure |

**Example**: In our test document, property registration fields all match around char 1850. The algorithm naturally groups them without knowing anything about "property registration."

---

## Folder Structure

The LangGraph extraction engine lives in `graph_extraction/` at the project root:

```
graph_extraction/
├── __init__.py           # Package exports
├── config.py             # GraphConfig settings (LLM, thresholds, checkpointing)
├── graph.py              # LangGraph StateGraph definition with START/END
├── llm_client.py         # vLLM/Ollama client wrapper
├── state.py              # ExtractionState TypedDict and dataclasses
├── nodes/                # Graph node implementations
│   ├── __init__.py
│   ├── bulk_sampler.py   # Multi-sample bulk extraction
│   ├── conflict_resolver.py  # Collapse values, detect conflicts
│   ├── sat_disambiguator.py  # SAT-style multiple choice resolution
│   └── finalizer.py      # Aggregate results, build audit trail
├── prompts/              # YAML prompt templates
│   ├── __init__.py
│   ├── loader.py         # load_yaml_prompt() utility
│   ├── bulk_extraction.yaml
│   └── sat_disambiguation.yaml
├── schemas/              # JSON extraction schemas
│   └── minuta_schema.json
└── templates/            # Output templates
    └── minuta_template.yaml
```

**Key dependencies** (LangGraph 1.0.5):
- `StateGraph` - Defines the extraction workflow
- `START`, `END` - Graph entry/exit points
- `MemorySaver` - In-memory checkpointing

---

## State Management

### Graph State Definition

```python
from typing import TypedDict, Any
from dataclasses import dataclass

@dataclass
class FieldSamples:
    """All samples for a single field."""
    field_name: str
    samples: list[Any]  # Raw values from each extraction
    unique_values: list[Any]  # Collapsed unique values
    is_unanimous: bool  # True if only 1 unique value

@dataclass
class SATResult:
    """Result from SAT disambiguation."""
    respuesta: str  # Selected option letter or value
    confianza: float  # 0.0 - 1.0

class ExtractionState(TypedDict):
    # Input
    document_text: str  # Pre-extracted text (markdown/plaintext)
    schema: dict
    n_samples: int  # Number of bulk extraction samples (default 3)

    # Sampling phase
    raw_extractions: list[dict]  # N complete extraction results
    field_samples: dict[str, FieldSamples]  # field_name → samples

    # Conflict resolution phase
    unique_values: dict[str, list]  # field_name → collapsed unique values
    unanimous_fields: list[str]  # Fields with 1 unique value
    conflicting_fields: list[str]  # Fields with >1 unique values
    sat_options: dict[str, list[str]]  # field_name → SAT option strings

    # Disambiguation phase
    sat_results: dict[str, SATResult]  # field_name → {respuesta, confianza}

    # Final output
    extracted_data: dict
    confidence_scores: dict[str, float]
    audit_trail: list[dict]
```

### Example State Flow

```python
# After bulk sampling (N=3):
{
    "field_samples": {
        "arrendador_nombre": {
            "samples": ["Juan Perez Zaid", "Juan P. Z.", "Juan Perez Zaid"],
            "unique_values": ["Juan Perez Zaid", "Juan P. Z."],
            "is_unanimous": False
        },
        "fecha_documento": {
            "samples": ["15 de enero de 2025", "15 de enero de 2025", "15 de enero de 2025"],
            "unique_values": ["15 de enero de 2025"],
            "is_unanimous": True
        }
    }
}

# After conflict resolution:
{
    "unanimous_fields": ["fecha_documento", ...],
    "conflicting_fields": ["arrendador_nombre", ...],
    "sat_options": {
        "arrendador_nombre": [
            "A) Juan Perez Zaid",
            "B) Juan P. Z.",
            "C) A y B",
            "D) Todas las anteriores",
            "E) Ninguna de las anteriores"
        ]
    }
}

# After SAT disambiguation:
{
    "sat_results": {
        "arrendador_nombre": {"respuesta": "A", "confianza": 0.95}
    }
}

# Final output:
{
    "extracted_data": {
        "arrendador_nombre": "Juan Perez Zaid",
        "fecha_documento": "15 de enero de 2025",
        ...
    },
    "confidence_scores": {
        "arrendador_nombre": 0.95,
        "fecha_documento": 1.0,  # Unanimous = high confidence
        ...
    }
}
```

---

## Node Implementations

### Node 1: Initialize

```python
def initialize(state: ExtractionState) -> dict:
    """Initialize extraction state.

    Note: PDF/OCR text extraction is out of scope for this phase.
    The graph receives pre-extracted document text as input.
    """
    field_names = list(state["schema"].get("properties", {}).keys())

    return {
        "raw_extractions": [],
        "field_samples": {fn: FieldSamples(fn, [], [], False) for fn in field_names},
        "unique_values": {},
        "unanimous_fields": [],
        "conflicting_fields": [],
        "sat_options": {},
        "sat_results": {},
    }
```

### Node 2: Bulk Sampler

**Decision (2026-01-07)**: Reuse the proven prompt from `poc/extractor.py:build_extraction_prompt()`. Run it N times to gather samples.

```python
def bulk_sample(state: ExtractionState) -> dict:
    """Run bulk extraction N times, accumulate results per field."""
    schema = state["schema"]
    document_text = state["document_text"]
    n_samples = state.get("n_samples", 3)

    # Load prompt from YAML (reuses POC pattern)
    prompt = load_yaml_prompt("bulk_extraction.yaml", {
        "document_text": document_text,
        "fields_text": format_fields_from_schema(schema),
        "locale": schema.get("x-extraction", {}).get("locale", "es"),
        "doc_type": schema.get("x-extraction", {}).get("documentType", "documento"),
    })

    raw_extractions = []

    # Run extraction N times
    for i in range(n_samples):
        response = llm_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            extra_body={"guided_json": convert_schema_for_vllm(schema)},
            temperature=0.1,
        )
        extracted = json.loads(response.choices[0].message.content)
        raw_extractions.append(extracted)

    # Accumulate per field
    field_samples = {}
    for field_name in schema.get("properties", {}).keys():
        samples = [ext.get(field_name) for ext in raw_extractions]
        unique = list(set(str(s) for s in samples if s is not None))
        field_samples[field_name] = FieldSamples(
            field_name=field_name,
            samples=samples,
            unique_values=unique,
            is_unanimous=(len(unique) <= 1)
        )

    return {
        "raw_extractions": raw_extractions,
        "field_samples": field_samples,
    }
```

### Node 3: Conflict Resolver

```python
def resolve_conflicts(state: ExtractionState) -> dict:
    """Collapse values, detect conflicts, build SAT options."""
    unanimous_fields = []
    conflicting_fields = []
    sat_options = {}
    unique_values = {}

    for field_name, fs in state["field_samples"].items():
        unique_values[field_name] = fs.unique_values

        if fs.is_unanimous:
            unanimous_fields.append(field_name)
        elif len(fs.unique_values) > 1:
            conflicting_fields.append(field_name)
            sat_options[field_name] = build_sat_options(fs.unique_values)

    return {
        "unique_values": unique_values,
        "unanimous_fields": unanimous_fields,
        "conflicting_fields": conflicting_fields,
        "sat_options": sat_options,
    }


def build_sat_options(unique_values: list[str]) -> list[str]:
    """Build SAT-style options from unique values.

    No combinations or "Todas" — the question wording "más precisa y completa"
    guides the LLM to prefer the most complete answer naturally.
    """
    options = []
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    # Add each unique value
    for i, val in enumerate(unique_values):
        options.append(f"{labels[i]}) {val}")

    # Add "none of the above"
    options.append(f"{labels[len(unique_values)]}) Ninguna de las anteriores")

    return options
```

### Node 4: SAT Disambiguator

```python
def disambiguate_sat(state: ExtractionState) -> dict:
    """Resolve conflicts via SAT-style multiple choice questions."""
    if not state["conflicting_fields"]:
        return {"sat_results": {}}

    sat_results = {}

    for field_name in state["conflicting_fields"]:
        field_schema = state["schema"]["properties"][field_name]
        options = state["sat_options"][field_name]

        # Load SAT prompt from YAML
        prompt = load_yaml_prompt("sat_disambiguation.yaml", {
            "document_text": state["document_text"],
            "field_name": field_name,
            "field_description": field_schema.get("description", ""),
            "field_type": field_schema.get("type", "string"),
            "options_formatted": "\n".join(options),
        })

        # Call LLM with structured JSON output
        response = llm_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            extra_body={
                "guided_json": {
                    "type": "object",
                    "properties": {
                        "respuesta": {"type": "string"},
                        "confianza": {"type": "number", "minimum": 0, "maximum": 1}
                    },
                    "required": ["respuesta", "confianza"]
                }
            },
            temperature=0,
        )

        result = json.loads(response.choices[0].message.content)
        sat_results[field_name] = SATResult(
            respuesta=result["respuesta"],
            confianza=result["confianza"]
        )

    return {"sat_results": sat_results}
```

### Node 5: Finalizer

```python
def finalize_results(state: ExtractionState) -> dict:
    """Aggregate results and build audit trail."""
    extracted_data = {}
    confidence_scores = {}
    audit_trail = []

    for field_name, fs in state["field_samples"].items():
        # Determine final value and confidence
        if field_name in state["unanimous_fields"]:
            # Unanimous: use the single unique value
            final_value = fs.unique_values[0] if fs.unique_values else None
            confidence = 1.0 if final_value else 0.0

        elif field_name in state["sat_results"]:
            # Disambiguated: use SAT result
            sat = state["sat_results"][field_name]
            final_value = resolve_sat_answer(
                sat.respuesta,
                fs.unique_values,
                state["sat_options"][field_name]
            )
            confidence = sat.confianza

        else:
            # No samples
            final_value = None
            confidence = 0.0

        extracted_data[field_name] = final_value
        confidence_scores[field_name] = confidence

        audit_trail.append({
            "field": field_name,
            "samples": fs.samples,
            "unique_values": fs.unique_values,
            "was_unanimous": fs.is_unanimous,
            "disambiguation": state["sat_results"].get(field_name),
            "final_value": final_value,
            "confidence": confidence,
        })

    return {
        "extracted_data": extracted_data,
        "confidence_scores": confidence_scores,
        "audit_trail": audit_trail,
    }


def resolve_sat_answer(respuesta: str, unique_values: list, options: list) -> Any:
    """Convert SAT answer letter to actual value.

    Simplified: only unique values + "Ninguna". No combinations or "Todas".
    """
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    # Check if it's a direct value letter (A, B, C...)
    if respuesta.upper() in labels[:len(unique_values)]:
        idx = labels.index(respuesta.upper())
        return unique_values[idx]

    # Check for "Ninguna" (last option)
    if respuesta.upper() == labels[len(unique_values)]:
        return None

    # Fallback: return the response as-is
    return respuesta
```

---

## LangGraph Definition

```mermaid
graph TD
    __start__([__start__]) --> initialize
    initialize --> bulk_sample
    bulk_sample --> resolve_conflicts

    resolve_conflicts -.->|has conflicts| disambiguate_sat
    resolve_conflicts -.->|no conflicts| finalize

    disambiguate_sat --> finalize
    finalize --> __end__([__end__])
```

**Legend**: Solid lines = direct edges, Dashed lines = conditional edges

---

## Graph Definition

```python
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

def has_conflicts(state: ExtractionState) -> str:
    """Route based on whether there are conflicts to resolve."""
    if state["conflicting_fields"]:
        return "disambiguate_sat"
    return "finalize"

def build_extraction_graph() -> StateGraph:
    """Construct the LangGraph multi-sample extraction workflow."""

    builder = StateGraph(ExtractionState)

    # Add nodes
    builder.add_node("initialize", initialize)
    builder.add_node("bulk_sample", bulk_sample)
    builder.add_node("resolve_conflicts", resolve_conflicts)
    builder.add_node("disambiguate_sat", disambiguate_sat)
    builder.add_node("finalize", finalize_results)

    # Define edges
    builder.add_edge(START, "initialize")
    builder.add_edge("initialize", "bulk_sample")
    builder.add_edge("bulk_sample", "resolve_conflicts")

    # Conditional: disambiguate if conflicts exist
    builder.add_conditional_edges(
        "resolve_conflicts",
        has_conflicts,
        {
            "disambiguate_sat": "disambiguate_sat",
            "finalize": "finalize"
        }
    )

    builder.add_edge("disambiguate_sat", "finalize")
    builder.add_edge("finalize", END)

    # Add checkpointing for persistence
    memory = MemorySaver()

    return builder.compile(checkpointer=memory)


# Usage
graph = build_extraction_graph()

# Load schema from graph_extraction/schemas/
import json
with open("graph_extraction/schemas/minuta_schema.json") as f:
    minuta_schema = json.load(f)

# Load pre-extracted document text
with open("misuper_docs/LOI_LT_MASAGUA.md") as f:
    document_text = f.read()

result = graph.invoke({
    "document_text": document_text,  # Pre-extracted text (PDF/OCR deferred)
    "schema": minuta_schema,
    "n_samples": 3  # Configurable
})

print(result["extracted_data"])
print(result["confidence_scores"])
print(f"Conflicts resolved: {len(result['sat_results'])}")
```

---

## LLM Integration

### vLLM Configuration

```python
from openai import OpenAI

# vLLM serves OpenAI-compatible API
llm_client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="not-needed"  # vLLM doesn't require API key locally
)

MODEL_NAME = "Qwen/Qwen3-4B"  # Phase 4 winner (tied with llama32-3b at 66.7%)

def create_completion_with_schema(prompt: str, json_schema: dict) -> str:
    """Call vLLM with structured output constraint."""
    response = llm_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        extra_body={
            "guided_json": json_schema
        },
        temperature=0.1,  # Low temperature for extraction
        max_tokens=500
    )
    return response.choices[0].message.content
```

### Ollama Alternative

```python
from langchain_ollama import ChatOllama

# For development without vLLM
ollama_llm = ChatOllama(
    model="qwen3:8b",
    temperature=0.1,
    format="json"  # Request JSON output
)
```

---

## API Integration

### New Endpoint: /extract-graph

```python
from fastapi import FastAPI, Form
from pydantic import BaseModel
from graph_extraction.graph import build_extraction_graph

class GraphExtractionResponse(BaseModel):
    extracted_data: dict
    confidence_scores: dict[str, float]
    failed_fields: list[str]
    metrics: dict

@app.post("/extract-graph", response_model=GraphExtractionResponse)
async def extract_with_graph(
    document_text: str = Form(...),  # Pre-extracted text (PDF/OCR deferred)
    schema: str = Form(...)
):
    """Extract using LangGraph reasoning engine.

    Note: This endpoint accepts pre-extracted document text.
    PDF/OCR text extraction is deferred to a future phase.
    """
    schema_dict = json.loads(schema)

    # Build and run graph
    graph = build_extraction_graph()

    start_time = time.time()
    result = graph.invoke({
        "document_text": document_text,
        "schema": schema_dict,
        "max_passes": 3
    })
    elapsed_ms = (time.time() - start_time) * 1000

    return GraphExtractionResponse(
        extracted_data=result["extracted_data"],
        confidence_scores=result["confidence_scores"],
        failed_fields=result.get("failed_fields", []),
        metrics={
            "processing_time_ms": elapsed_ms,
            "fields_extracted": len(result["extracted_data"]),
            "fields_failed": len(result.get("failed_fields", []))
        }
    )
```

---

## Benchmark Integration

### Modified benchmark/extraction.py

```python
from graph_extraction.graph import build_extraction_graph

class GraphExtractionBenchmark(ExtractionBenchmark):
    """Benchmark the LangGraph reasoning engine."""

    def __init__(self, model_name: str, use_graph: bool = True):
        super().__init__(model_name)
        self.use_graph = use_graph
        if use_graph:
            self.graph = build_extraction_graph()

    def extract(self, document_text: str, schema: dict) -> dict:
        if self.use_graph:
            # Graph-based extraction (accepts pre-extracted text)
            result = self.graph.invoke({
                "document_text": document_text,
                "schema": schema,
                "max_passes": 3
            })
            return result["extracted_data"]
        else:
            # Single-pass extraction (baseline)
            return super().extract(document_text, schema)
```

---

## Configuration

### Graph Configuration (graph_extraction/config.py)

```python
from pydantic_settings import BaseSettings

class GraphConfig(BaseSettings):
    # LLM settings
    llm_base_url: str = "http://localhost:8000/v1"
    llm_model: str = "Qwen/Qwen3-4B"  # Phase 4 winner
    llm_temperature: float = 0.1
    llm_max_tokens: int = 500

    # Multi-pass extraction settings
    max_passes: int = 3
    confidence_threshold: float = 0.7
    disambiguation_majority_threshold: float = 0.8

    # Parallelism (for targeted extraction)
    max_parallel_extractions: int = 10

    # Checkpointing
    checkpoint_backend: str = "memory"  # "memory", "sqlite", "postgres"

    class Config:
        env_prefix = "GRAPH_"
```

---

## Data Flow

### Extraction Flow Sequence

```mermaid
sequenceDiagram
    participant User
    participant API
    participant Graph
    participant Initialize
    participant BulkExtractor
    participant ContextExtractor
    participant TargetedExtractor
    participant ConflictDetector
    participant Disambiguator
    participant Finalizer

    User->>API: POST /extract-graph (document_text + schema)
    API->>Graph: invoke(document_text, schema, max_passes)

    Graph->>Initialize: initialize()
    Initialize-->>Graph: field_histories initialized

    Graph->>BulkExtractor: bulk_extract() [Pass 1]
    BulkExtractor-->>Graph: ~60% fields extracted

    alt Missing fields remain
        Graph->>ContextExtractor: context_extract() [Pass 2]
        ContextExtractor-->>Graph: ~75% total extracted

        alt Still missing fields
            par Parallel Targeted Extraction [Pass 3+]
                Graph->>TargetedExtractor: Send(field_1)
                Graph->>TargetedExtractor: Send(field_2)
                Graph->>TargetedExtractor: Send(field_n)
            end
            TargetedExtractor-->>Graph: additional fields extracted
        end
    end

    Graph->>ConflictDetector: detect_conflicts()
    ConflictDetector-->>Graph: conflicts[]

    alt Conflicts detected
        Graph->>Disambiguator: disambiguate() [fact-checking]
        Disambiguator-->>Graph: resolved values
    end

    Graph->>Finalizer: finalize()
    Finalizer-->>Graph: confidence_scores, audit_trail

    Graph-->>API: ExtractionState
    API-->>User: GraphExtractionResponse
```

---

## Testing Strategy

### Unit Tests

| Component | Test Cases |
|-----------|------------|
| Initialize | Field history initialization, schema parsing |
| BulkExtractor | Prompt construction, response parsing, field history updates |
| ContextExtractor | Context building, missing field focus, fresh prompt |
| TargetedExtractor | Single-field prompts, Send generation, parallel merge |
| ConflictDetector | Conflict detection, frequency counting, no false positives |
| FactChecker | Yes/no prompts, majority rule, edge cases |
| Finalizer | Confidence scoring, needs_review flag, audit trail |

### Integration Tests

| Test | Verification |
|------|--------------|
| Full graph execution | End-to-end with `LOI_LT_MASAGUA.md` |
| Multi-pass progression | Pass 1 → Pass 2 → Pass 3 flow |
| Parallel targeted extraction | Multiple fields extracted concurrently |
| Conflict disambiguation | Fact-checking resolves inconsistent values |
| Checkpointing | Resume from saved state |

### Benchmark Comparison

| Comparison | Metrics |
|------------|---------|
| Graph vs Single-pass | Accuracy delta, time delta |
| Graph vs Gemini baseline | Accuracy percentage |
| Parallel vs Sequential | Throughput improvement |

---

## Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Graph overhead exceeds SLM speed gains | Profile MVP early; batch LLM calls where possible |
| Too many parallel calls OOM GPU | Limit `max_parallel_extractions`; queue remaining |
| Multi-pass extraction takes too long | Configurable `max_passes`; early exit if no improvement |
| Fact-checking fails (multiple "yes" or no "yes") | Use frequency as tiebreaker; flag for human review |
| vLLM structured output fails | Validate JSON post-generation; retry with regeneration |
| Context rot in accumulated prompts | **Mitigated**: Fresh prompt per pass (no conversation history) |

---

## Non-Functional Requirements Mapping

| Requirement | Implementation |
|-------------|----------------|
| **Performance** | Parallel extraction via Send API; target <30s for 54 fields |
| **Reliability** | Checkpointing enables resume; self-correction reduces failures |
| **Accuracy** | Decomposition + validation + cross-validation (measure vs Phase 4 baseline) |
| **Observability** | LangGraph Studio visualization; structured logging |
| **Maintainability** | Modular nodes; configuration-driven behavior |

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-01-05 | Use LangGraph v1.0.5 | Latest stable with all required features |
| 2026-01-05 | In-memory checkpointing for MVP | Simpler; upgrade to SQLite if persistence needed |
| 2026-01-06 | **Document-agnostic design** | Works without knowing document structure |
| 2026-01-06 | **Keep schema simple** | User-friendly; no entity definitions required |
| 2026-01-06 | **Defer PDF/OCR text extraction** | Focus on extraction logic; use pre-extracted markdown (`LOI_LT_MASAGUA.md`) |
| 2026-01-07 | **Reuse POC bulk extraction prompt** | `poc/extractor.py:build_extraction_prompt()` is proven |
| 2026-01-07 | **Multi-sample bulk (NOT 3-pass)** | Simpler: run same extraction N times, not different pass types |
| 2026-01-07 | **SAT-style disambiguation** | Multiple choice leverages LLM training on reading comprehension |
| 2026-01-07 | **LLM-reported confidence** | Model returns confidence in JSON, not calculated from frequency |
| 2026-01-07 | **YAML prompts with $placeholder** | Maintainable, consistent pattern |
| 2026-01-07 | **Default N=3 samples** | Balance accuracy vs cost; configurable |
| 2026-01-07 | **Collapse identical values** | Reduces SAT options, avoids combinatorial explosion |
| 2026-01-07 | **No combinations or "Todas"** | Wording "más precisa y completa" guides LLM to prefer complete answers |
| 2026-01-07 | **SAT wording: "más precisa y completa"** | Encourages LLM to pick most informative answer, not just technically correct |
| 2026-01-07 | **All-null samples = skip disambiguation** | Field is absent from document, not a conflict |
| 2026-01-13 | **Dual-layer extraction architecture** | Two independent extraction methods (bulk + passage) with different failure modes; agreement provides signal |
| 2026-01-13 | **Schema-driven passage retrieval** | Field descriptions drive keyword extraction, not hardcoded patterns; generalizes to any document type |
| 2026-01-13 | **Organic passage grouping via clustering** | Fields matching nearby positions grouped automatically; adapts to document structure |
| 2026-01-13 | **Track agreement/disagreement, not confidence** | Collect empirical data on outcome→accuracy correlation before assigning confidence scores |
| 2026-01-13 | **Layer 2 runs on ALL fields, not just nulls** | Provides validation signal even for fields Layer 1 found; enables confidence estimation |

---

## Implementation Notes (Dual-Layer Architecture)

**Implemented:** 2026-01-13

### Files Modified/Created

| File | Type | Description |
|------|------|-------------|
| `graph_extraction/state.py` | Modified | Added 3 new state fields for Layer 2 |
| `graph_extraction/nodes/passage_sampler.py` | **New** | Layer 2 schema-driven passage extraction |
| `graph_extraction/nodes/layer_fusion.py` | **New** | Compare Layer 1 vs Layer 2, classify outcomes |
| `graph_extraction/nodes/__init__.py` | Modified | Export new nodes |
| `graph_extraction/graph.py` | Modified | Added `build_dual_layer_graph()` function |
| `graph_extraction/nodes/finalizer.py` | Modified | Added dual-layer finalization path |
| `graph_extraction/prompts/passage_extraction.yaml` | **New** | Prompt template for passage extraction |

---

### state.py Changes

Added 3 new state fields to `ExtractionState`:

```python
# --- Layer 2: Passage extraction ---
passage_extractions: dict[str, Any]  # Layer 2 results per field
passage_clusters: list[dict]         # Cluster info for audit trail

# --- Layer fusion ---
layer_comparison: dict[str, dict]    # Per-field: {outcome, bulk_value, passage_value}
```

---

### passage_sampler.py — Layer 2 Implementation

**Location:** `graph_extraction/nodes/passage_sampler.py`

#### Constants

| Constant | Value | Purpose |
|----------|-------|---------|
| `STOPWORDS` | 60+ words | Spanish stopwords to ignore during keyword extraction |
| `CLUSTER_THRESHOLD` | 600 chars | Positions within this distance form same cluster |
| `PASSAGE_WINDOW` | 400 chars | Chars on each side of center (800 total passage) |
| `MIN_KEYWORD_LENGTH` | 4 chars | Minimum length for a keyword |

#### Functions

| Function | Signature | Purpose |
|----------|-----------|---------|
| `extract_search_terms` | `(field_name: str, description: str) -> list[str]` | Extract keywords from field name and description |
| `search_document` | `(document: str, terms: list[str], min_matches: int = 1) -> list[int]` | Case-insensitive search, returns match positions |
| `cluster_by_proximity` | `(field_positions: dict[str, int], threshold: int) -> list[dict]` | Group fields whose positions are within threshold |
| `extract_passage` | `(document: str, center: int, window: int) -> str` | Extract text window around center position |
| `build_passage_prompt` | `(passage: str, fields_schema: dict) -> str` | Build LLM prompt from template |
| `passage_sample` | `(state: ExtractionState) -> dict` | **Main node function** — orchestrates Layer 2 extraction |

#### Algorithm (passage_sample)

```
1. For each field in schema:
   a. Extract keywords from field_name + description
   b. Search document for keyword matches
   c. Store median position as field anchor

2. Cluster fields by position proximity (threshold=600)
   - Fields naturally near each other → same cluster

3. For each cluster:
   a. Extract passage window (800 chars around cluster center)
   b. Build mini-schema with only cluster's fields
   c. Call LLM with focused prompt
   d. Store results

4. Fields not clustered → null

Returns: {passage_extractions: dict, passage_clusters: list}
```

---

### layer_fusion.py — Layer Comparison

**Location:** `graph_extraction/nodes/layer_fusion.py`

#### Outcome Types

| Outcome | Layer 1 | Layer 2 | Meaning |
|---------|---------|---------|---------|
| `AGREEMENT` | value_a | value_a | Both layers found same value |
| `DISAGREEMENT` | value_a | value_b | Both found different values |
| `BULK_ONLY` | value_a | null | Layer 1 found, Layer 2 missed |
| `PASSAGE_ONLY` | null | value_b | Layer 2 recovered what Layer 1 missed |
| `BOTH_ABSENT` | null | null | Neither found the field |

#### Functions

| Function | Purpose |
|----------|---------|
| `normalize_for_comparison(value)` | Lowercase, strip whitespace, handle None |
| `values_match(v1, v2)` | Compare normalized values |
| `classify_outcome(bulk_value, passage_value)` | Return outcome type |
| `select_final_value(bulk, passage, outcome)` | Pick final value based on outcome |
| `fuse_layers(state)` | **Main node** — compare layers, build comparison dict |

#### Value Selection Strategy

| Outcome | Selected Value | Rationale |
|---------|----------------|-----------|
| AGREEMENT | bulk_value | Both agree, use original form |
| DISAGREEMENT | bulk_value | Conservative; flag for review |
| BULK_ONLY | bulk_value | Only bulk found it |
| PASSAGE_ONLY | passage_value | Layer 2 recovered it |
| BOTH_ABSENT | None | Neither found it |

#### Output

```python
{
    "layer_comparison": {
        "field_name": {
            "outcome": "AGREEMENT",
            "bulk_value": "...",
            "passage_value": "...",
            "final_value": "...",
        },
        ...
    },
    "extracted_data": {...},  # Final values
    "comparison_summary": {
        "total_fields": 31,
        "outcome_counts": {AGREEMENT: 20, ...},
        "agreement_rate": 0.645,
        "disagreement_fields": [...],
        "recovered_fields": [...],
    }
}
```

---

### graph.py Changes

Added new function `build_dual_layer_graph()`:

```python
def build_dual_layer_graph(checkpointer=None) -> StateGraph:
    """Dual-layer extraction workflow."""
    # Nodes: initialize → bulk_sample → passage_sample → fuse_layers → finalize
```

**Graph Flow:**
```
START → initialize → bulk_sample → passage_sample → fuse_layers → finalize → END
```

Original `build_extraction_graph()` preserved for backwards compatibility.

---

### finalizer.py Changes

Added dual-layer mode detection and handling:

```python
def finalize_results(state):
    # Check if dual-layer mode
    if state.get("layer_comparison"):
        return _finalize_dual_layer(state)
    # ... original single-layer logic
```

New function `_finalize_dual_layer(state)`:
- Uses `layer_comparison` from fuse_layers
- Placeholder confidence scores (all 1.0) — to be refined after empirical analysis
- Builds audit trail with outcome per field

---

### passage_extraction.yaml

**Location:** `graph_extraction/prompts/passage_extraction.yaml`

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

**Placeholders:**
- `$fields_text` — formatted field descriptions (from mini-schema)
- `$passage_text` — the extracted passage (~800 chars)

---

### Usage

```python
from graph_extraction.graph import build_dual_layer_graph

graph = build_dual_layer_graph()

result = graph.invoke({
    "document_text": document_text,
    "schema": schema,
    "n_samples": 3,
})

# Access results
extracted_data = result["extracted_data"]
comparison = result["layer_comparison"]
summary = result["comparison_summary"]
audit = result["audit_trail"]
```

---

### Not Yet Implemented

| Item | Status | Notes |
|------|--------|-------|
| Confidence scoring | Placeholder (1.0) | Needs empirical data on outcome→accuracy |
| Disagreement resolution | Uses bulk value | May need SAT-style disambiguation |
| Benchmark integration | Not updated | `extract_v2_graph.py` still uses single-layer |
| Tests | None | Should add unit tests for new nodes |

---

## Post-Implementation Review (2026-01-13)

### Issues Identified

Code review identified **5 critical issues** and **5 warnings** that must be addressed before testing.

#### Critical Issues

| # | Issue | File | Lines | Root Cause |
|---|-------|------|-------|------------|
| **C1** | `json_schema` parameter is dead code | `llm_client.py` | 75-95 | `call_llm()` accepts `json_schema` but never uses it. Uses `response_format: json_object` instead of `guided_json`. The `convert_schema_for_vllm()` function is called but result is ignored. |
| **C2** | Empty `layer_comparison` triggers wrong mode | `finalizer.py` | 79-81 | `if layer_comparison:` is False for empty dict `{}`. Falls through to single-layer mode incorrectly. |
| **C3** | `comparison_summary` not in state | `graph.py`, `state.py` | 32-52, 29-65 | Field returned by `fuse_layers` but not initialized in `initialize()` and not declared in `ExtractionState` TypedDict. |
| **C4** | `min_matches` logic incorrect | `passage_sampler.py` | 91-115 | Variable `matches_found` counts total match positions, not distinct terms. Docstring says "Minimum terms that must match" but logic checks total occurrences. |
| **C5** | Hardcoded Spanish locale | `passage_sampler.py` | 199-203 | `mini_schema` hardcodes `{"locale": "es"}` instead of extracting from input schema's `x-extraction`. |

#### Warnings

| # | Issue | File | Impact |
|---|-------|------|--------|
| **W1** | Return shape differs between modes | `finalizer.py` | Dual-layer returns `comparison_summary`, single-layer doesn't. Inconsistent API. |
| **W2** | Inconsistent value normalization | `bulk_sampler.py` vs `layer_fusion.py` | `bulk_sampler.normalize_value()` doesn't lowercase, `layer_fusion.normalize_for_comparison()` does. Could cause subtle bugs. |
| **W3** | `values_match()` is dead code | `layer_fusion.py:45-62` | Function defined but never called. |
| **W4** | Silent failures for empty input | `passage_sampler.py:231-234` | Empty document or schema returns empty results with no warning. |
| **W5** | Print statements instead of logging | Multiple files | Should use `logging` module for production. |

---

## Fix Plan

### C1: Dead `json_schema` Parameter

**Decision needed:** Remove dead code or implement schema enforcement?

**Option A: Remove dead code (simpler)**
- Remove `json_schema` parameter from `call_llm_json()`
- Remove `convert_schema_for_vllm()` function
- Remove calls to `convert_schema_for_vllm()` in `bulk_sampler.py` and `passage_sampler.py`
- Rationale: Current extraction works without schema enforcement

**Option B: Implement schema enforcement (more robust)**
- Modify `call_llm()` to use `guided_json` when schema provided:
  ```python
  if json_schema:
      kwargs["extra_body"] = {"guided_json": json_schema}
  else:
      kwargs["response_format"] = {"type": "json_object"}
  ```
- Rationale: Schema enforcement prevents malformed responses

**Recommendation:** Option A. Schema enforcement is nice-to-have, not critical. Current extraction achieves 74.2% without it. Can add later if needed.

### C2: Empty `layer_comparison` Mode Detection

**Fix:** Use explicit mode detection instead of truthiness check.

```python
# Before (broken):
if layer_comparison:
    return _finalize_dual_layer(state)

# After (robust):
# Check for Layer 2 results as mode indicator
if state.get("passage_extractions") is not None:
    return _finalize_dual_layer(state)
```

**Rationale:** `passage_extractions` is only set by `passage_sample` node, which only runs in dual-layer graph. More reliable than checking `layer_comparison` which could be empty.

### C3: Missing `comparison_summary` in State

**Fix:** Two changes required.

1. Add to `state.py` ExtractionState TypedDict:
   ```python
   comparison_summary: dict  # Layer fusion statistics
   ```

2. Add to `graph.py` initialize():
   ```python
   "comparison_summary": {},
   ```

### C4: Incorrect `min_matches` Logic

**Fix:** Track distinct terms matched, not total positions.

```python
# Before (wrong):
matches_found = 0
for term in terms:
    for match in pattern.finditer(document):
        positions.append(match.start())
        matches_found += 1  # Counts positions

# After (correct):
terms_matched = set()
for term in terms:
    pattern = re.compile(re.escape(term), re.IGNORECASE)
    term_positions = list(pattern.finditer(document))
    if term_positions:
        terms_matched.add(term)
        for match in term_positions:
            positions.append(match.start())

if len(terms_matched) >= min_matches:
    return positions
return []
```

**Also:** Rename parameter and update docstring for clarity.

### C5: Hardcoded Locale

**Fix:** Extract locale from input schema.

```python
# Before (hardcoded):
mini_schema = {
    "type": "object",
    "properties": fields_schema,
    "x-extraction": {"locale": "es"},
}

# After (dynamic):
extraction_config = schema.get("x-extraction", {})
mini_schema = {
    "type": "object",
    "properties": fields_schema,
    "x-extraction": extraction_config,  # Pass through original config
}
```

---

## Fix Implementation Order

| Order | Issue | Complexity | Risk |
|-------|-------|------------|------|
| 1 | C3: Add `comparison_summary` to state | Low | Low |
| 2 | C2: Fix mode detection in finalizer | Low | Low |
| 3 | C5: Fix hardcoded locale | Low | Low |
| 4 | C4: Fix `min_matches` logic | Medium | Medium |
| 5 | C1: Remove dead schema code | Medium | Low |

**Warnings (W1-W5)** will be addressed after critical fixes verified working.

---

## Fixes Completed (2026-01-13)

All 5 critical issues have been fixed:

| Issue | Status | Files Modified |
|-------|--------|----------------|
| **C1** | ✅ Fixed | `llm_client.py`: Removed dead `json_schema` parameter from `call_llm()` and `call_llm_json()`, removed `convert_schema_for_vllm()` function. `bulk_sampler.py`: Removed import and usage. `passage_sampler.py`: Removed import and usage. |
| **C2** | ✅ Fixed | `finalizer.py:81`: Changed from `if layer_comparison:` to `if state.get("passage_extractions") is not None:` |
| **C3** | ✅ Fixed | `state.py:61`: Added `comparison_summary: dict` to ExtractionState TypedDict. `graph.py:48`: Added `"comparison_summary": {}` to initialize(). |
| **C4** | ✅ Fixed | `passage_sampler.py:91-115`: Changed `matches_found` counter to `terms_matched` counter that only increments when a term has at least one match, ensuring `min_matches` correctly counts unique terms. |
| **C5** | ✅ Fixed | `passage_sampler.py:186-210`: Changed `build_passage_prompt()` to accept `extraction_config` parameter. Caller now passes `schema.get("x-extraction", {})` instead of hardcoding `{"locale": "es"}`. |

### Summary of Changes

**`llm_client.py`**
- `call_llm()`: Removed unused `json_schema: dict | None = None` parameter
- `call_llm_json()`: Removed `json_schema: dict` parameter, now just takes `prompt` and optional `temperature`
- Deleted `convert_schema_for_vllm()` function (35 lines of dead code removed)

**`bulk_sampler.py`**
- Removed `convert_schema_for_vllm` from imports
- Removed `vllm_schema = convert_schema_for_vllm(...)` block (5 lines)
- Updated `call_llm_json(prompt, vllm_schema)` to `call_llm_json(prompt)`

**`passage_sampler.py`**
- Removed `convert_schema_for_vllm` from imports
- `build_passage_prompt()`: Added `extraction_config: dict` parameter
- `passage_sample()`: Added `extraction_config = schema.get("x-extraction", {})` extraction
- `passage_sample()`: Passes `extraction_config` to `build_passage_prompt()`
- `search_document()`: Fixed `min_matches` to count unique terms, not total positions

**`finalizer.py`**
- Line 81: Changed mode detection from `if layer_comparison:` to `if state.get("passage_extractions") is not None:`

**`state.py`**
- Line 61: Added `comparison_summary: dict` to ExtractionState TypedDict

**`graph.py`**
- Line 48 in `initialize()`: Added `"comparison_summary": {}` initialization

### Ready for Testing

All critical issues resolved. Code is ready for testing with user's explicit command.
