# Hallucination Mitigation Plan

**Date:** 2026-01-12
**Context:** qwen3-1.7b achieved 76.2% accuracy with 4 true hallucinations and 10 false negatives

---

## Problem Analysis

### True Hallucinations (4 fields)

| Field | Got | Root Cause |
|-------|-----|------------|
| `centro_comercial_area_total` | `1500` | **Field confusion**: Copied `local_area_m2` (1500) to wrong field |
| `centro_comercial_estacionamientos` | `0` | **Invention**: No parking count exists, model guessed |
| `centro_comercial_locales` | `1` | **Invention**: No locale count exists, model guessed |
| `licencia_area_minima` | `1500` | **Field confusion**: Copied `local_area_m2` to wrong field |

**Pattern:**
- 2 field confusion errors (same value 1500 copied to multiple fields)
- 2 invention errors (guessed values when uncertain)

### False Negatives (10 fields)

| Field Group | Count | Root Cause |
|-------------|-------|------------|
| Property registration (`propiedad_*`) | 5 | Document section not parsed - registry data format |
| Adaptation period (`plazo_adaptacion_*`) | 2 | Specific term buried in numbered list |
| Complex list (`exclusividad_lista`) | 1 | Long comma-separated list hard to extract |
| Partial extraction (`incremento_indice`) | 1 | Missing quotes/full phrasing |
| Wrong format (`arrendador_cui_texto`) | 1 | Returned numeric instead of Spanish text |

---

## Mitigation Strategies

### Strategy 1: Enhanced Schema Descriptions

**Problem:** Model confuses similar-sounding fields

**Solution:** Add explicit disambiguation to schema field descriptions

```json
{
  "local_area_m2": {
    "type": "number",
    "description": "Area of the LOCAL being rented in square meters. NOT the total area of the shopping center.",
    "x-disambiguation": "This is the tenant's space only, not the entire building."
  },
  "centro_comercial_area_total": {
    "type": "number",
    "description": "Total area of the ENTIRE shopping center/building. NOT the local's area.",
    "x-disambiguation": "Only extract if the document explicitly states the total center area. If only local area is mentioned, return null."
  }
}
```

**Implementation:** Update `graph_extraction/schemas/minuta_schema.json`

### Strategy 2: Negative Constraints in Prompt

**Problem:** Model fills in fields even when uncertain

**Solution:** Add explicit "do NOT" instructions to extraction prompt

```yaml
# In bulk_extraction.yaml
constraints: |-
  CRITICAL RULES:
  - If information is NOT explicitly stated in the document, return null
  - Do NOT guess or infer values
  - Do NOT copy a value to multiple fields - each field has a DISTINCT meaning
  - If uncertain between two interpretations, return null

  FIELD CONFUSION WARNING:
  - local_area_m2 is the TENANT'S space only
  - centro_comercial_area_total is the ENTIRE building (different value)
  - These are NEVER the same number unless explicitly stated
```

**Implementation:** Update `graph_extraction/prompts/bulk_extraction.yaml`

### Strategy 3: Field Grouping with Context

**Problem:** Property registration fields all missed (5/5)

**Solution:** Group related fields and provide extraction context

```yaml
# Field groups with contextual hints
property_registration:
  hint: "Look for 'inscrito en el Registro General de la Propiedad' followed by número/folio/libro"
  fields:
    - propiedad_numero: "The 'número' value after registry reference"
    - propiedad_folio: "The 'folio' value after registry reference"
    - propiedad_libro: "The 'libro' value after registry reference"
    - propiedad_municipio: "The municipality name after 'de [Municipio]'"
    - propiedad_departamento: "The department name, often same as municipio"
```

**Implementation:** Modify prompt template to present fields by semantic group

### Strategy 4: Confidence-Based Null Default

**Problem:** Model invents values (estacionamientos=0, locales=1) rather than admitting uncertainty

**Solution:** In multi-sample extraction, if ANY sample returns null for a field, prefer null over invented values

```python
# In conflict_resolver.py
def resolve_with_null_preference(samples: list[Any]) -> Any:
    """If any sample is null, prefer null over invented values."""
    non_null_values = [s for s in samples if s is not None]

    # If not unanimous, and any sample was null, return null
    if len(set(non_null_values)) > 1 or len(non_null_values) < len(samples):
        return None

    return non_null_values[0] if non_null_values else None
```

**Implementation:** Update `graph_extraction/nodes/conflict_resolver.py`

### Strategy 5: Two-Pass Extraction

**Problem:** Some fields require different extraction strategies

**Solution:** First pass for simple fields, second pass for complex patterns

```
Pass 1: Standard extraction (names, dates, simple numbers)
Pass 2: Pattern-specific extraction
  - Registry data: Look for "inscrito en... número X folio Y libro Z"
  - Lists: Look for comma-separated items after specific keywords
  - CUI texto: Convert numeric CUI to Spanish words
```

**Implementation:** Add new node `pattern_extractor.py` to graph

---

## Priority Order

| Priority | Strategy | Impact | Effort |
|----------|----------|--------|--------|
| 1 | Negative constraints in prompt | Reduces hallucination | Low |
| 2 | Enhanced schema descriptions | Reduces field confusion | Low |
| 3 | Confidence-based null default | Reduces invention | Medium |
| 4 | Field grouping with context | Improves FN on grouped fields | Medium |
| 5 | Two-pass extraction | Handles complex patterns | High |

---

## Success Metrics

**Current baseline (qwen3-1.7b):**
- Accuracy: 76.2%
- Hallucination Rate: 33.3% (4/12)
- F1: 82.1%

**Target after mitigation:**
- Accuracy: >80%
- Hallucination Rate: <20%
- F1: >85%

---

## Next Steps

1. Implement Strategy 1 & 2 (schema + prompt improvements)
2. Re-run benchmark with qwen3-1.7b
3. Measure impact on hallucination rate
4. If still >20%, implement Strategy 3 & 4
5. Consider Strategy 5 only if complex patterns remain problematic
