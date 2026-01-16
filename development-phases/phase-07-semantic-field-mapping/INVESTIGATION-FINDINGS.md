# Phase 07 — Semantic Field Mapping: Pre-Implementation Investigation Findings

## Date: 2026-01-15
## Status: COMPLETE

---

## Executive Summary

**Critical Finding**: Pure paragraph-level embedding retrieval **will not work** for entity-specific fields (arrendador_*). The approach shows promise for non-entity fields (rent, property, contract terms) but fundamentally fails for the 45% of fields that require entity disambiguation.

| Metric | Value | Implication |
|--------|-------|-------------|
| Recall@1 | 25.9% | Top-1 retrieval is insufficient |
| Recall@3 | 59.3% | Even top-3 misses 40% of fields |
| Recall@5 | 66.7% | 33% of fields not found in top-5 |
| Entity fields in top-5 | **0%** | All arrendador_* fields fail |

**Recommendation**: Do not proceed with pure paragraph chunking. Consider alternative strategies before implementation.

---

## Task 1: LOI Document Paragraph Structure Analysis

**Status**: ✅ COMPLETE

### Findings

| Metric | Value |
|--------|-------|
| Total paragraphs | 21 |
| Total characters | 14,144 |
| Min paragraph length | 8 chars |
| Max paragraph length | 5,364 chars |
| Avg paragraph length | 672 chars |
| Median paragraph length | 117 chars |

### Paragraph Distribution

The document has **highly uneven** paragraph sizes:

| Paragraph | Length | Content |
|-----------|--------|---------|
| 0 | 8 | Header: "UniSuper" |
| 1 | 103 | Title |
| 2 | 26 | Project name |
| **3** | **1,334** | **Both parties' information (arrendador + arrendatario)** |
| 4 | 707 | PRIMERO clause (property details) |
| 5 | 509 | SEGUNDO clause (rental interest) |
| **6** | **1,816** | **Items 1-5 (rent, maintenance, contract terms)** |
| **7** | **5,364** | **Items 6-18 (conditions, parking, energy, etc.)** |
| 8 | 1,073 | Items 19-21 (contract type, exclusivity) |
| 16 | 1,619 | Notary authentication (contains duplicate identity info) |

### Critical Issue: Entity Data in Single Dense Paragraph

**Paragraph 3** contains ALL party information for BOTH arrendador and arrendatario in a single 1,334-character block. This makes entity disambiguation via embedding impossible at the paragraph level.

```
"En la ciudad de Guatemala... NOSOTROS: a) Oscar Leonidas Cabrera Escalante,
de cuarenta y siete años de edad, casado, guatemalteco, comerciante...
actúo en mi calidad de ADMINISTRADOR ÚNICO Y REPRESENTANTE LEGAL de la
entidad INMOBILIARIA MATER TERRA, SOCIEDAD ANONIMA; b) Alejandro Arriola
Taracena, de sesenta y dos años de edad, casado, guatemalteco..."
```

Both parties' age, nationality, profession, CUI, etc. are in this one paragraph.

---

## Task 2: Jina Embeddings Model Validation

**Status**: ✅ COMPLETE

### Model Specifications

| Property | Value |
|----------|-------|
| Model | `jinaai/jina-embeddings-v2-base-es` |
| Parameters | 200M |
| Embedding dimension | **768** |
| Max sequence length | 8,192 tokens |
| Languages | Spanish + English (bilingual) |

### Performance

| Metric | Value |
|--------|-------|
| Model load time | 14.45s (first load, includes download) |
| Encoding time | 31ms per text (average) |
| Batch encoding | ~150ms for 5 texts |

### Similarity Discrimination Test

```
Field: "Edad en años del representante del ARRENDADOR"
  vs "cuarenta y siete años de edad": 0.369 (correct - HIGH)
  vs "compareció el señor Oscar...":  0.127 (correct - LOWER)
```

**Conclusion**: Model loads, encodes, and discriminates similarity correctly. Performance is acceptable.

---

## Task 3: Field-to-Paragraph Similarity Analysis

**Status**: ✅ COMPLETE

### Similarity Matrix

- 43 fields × 21 paragraphs
- Computed using cosine similarity of normalized embeddings

### Key Findings by Field Category

#### Entity Fields (arrendador_*) — FAILING

| Field | Correct Para | Top-1 Para | Score at Correct | Score at Top-1 |
|-------|--------------|------------|------------------|----------------|
| arrendador_edad | 3 | 5 | 0.255 | 0.380 |
| arrendador_cui | 3 | 8 | 0.277 | 0.428 |
| arrendador_nombre | 3 | 17 | — | 0.433 |
| arrendador_profesion | 3 | 5 | 0.215 | 0.412 |

**The correct paragraph (3) is never in top-3 for entity fields.**

#### Property Fields — WORKING

| Field | Correct Para | Top-1 Para | Match? |
|-------|--------------|------------|--------|
| propiedad_municipio | 4 | 4 | ✅ |
| propiedad_numero | 4 | 16 | Top-2 |
| local_area_m2 | 4 | 7 | Top-2 |

#### Contract/Rent Fields — WORKING

| Field | Correct Para | Top-1 Para | Match? |
|-------|--------------|------------|--------|
| plazo_contrato_anos | 6 | 6 | ✅ |
| plazo_adaptacion_meses | 6 | 6 | ✅ |
| renta_ano1_2_por_m2 | 6 | 6 | ✅ |
| renta_ano1_2_porcentaje | 6 | 6 | ✅ |

---

## Task 4: Recall@k Analysis

**Status**: ✅ COMPLETE

### Results (n=27 fields with manual annotation)

| Metric | Value | Percentage |
|--------|-------|------------|
| Recall@1 | 7/27 | **25.9%** |
| Recall@3 | 16/27 | **59.3%** |
| Recall@5 | 18/27 | **66.7%** |

### Hypothesis Validation

**User Hypothesis**: "Top-1 won't always be correct"

**VALIDATED**: Top-1 recall is only 25.9%. Sequential retrieval (top-1 → top-2 → top-3) would improve to 59.3%.

### Fields NOT in Top-5 (9 fields, all entity-related)

```
fecha_documento
arrendador_nombre
arrendador_edad
arrendador_estado_civil
arrendador_profesion
arrendador_domicilio
arrendador_cui
arrendador_cargo
arrendador_empresa
```

**All arrendador_* fields fail at any recall threshold tested.**

---

## Task 5: Existing Code Reuse Analysis

**Status**: ✅ COMPLETE

### Reusable Components

| Component | Path | Reuse Strategy |
|-----------|------|----------------|
| Schema | `graph_extraction/schemas/minuta_schema.json` | Direct import |
| Ground truth | `misuper_docs/LOI_ground_truth.json` | Direct import |
| Config pattern | `graph_extraction/config.py` | Adapt pattern (pydantic + YAML) |
| LLM call pattern | `graph_extraction/llm_client.py` | Adapt pattern (not direct import) |

### Why Not Direct Import of llm_client

The `llm_client.py` has tight coupling to `config.py` via:
```python
from .config import config
```

For Phase 7's isolated `src/` directory, better to:
1. Copy the pattern (OpenAI client, call_llm function)
2. Use own config.yaml
3. Avoid import dependency on graph_extraction

---

## Root Cause Analysis: Why Entity Fields Fail

### The Problem

Paragraph 3 contains BOTH parties' complete information. When we embed the whole paragraph, the embedding represents an average of all content, not entity-specific content.

**Field description**: "Edad en años del representante del ARRENDADOR (dueño del inmueble)"

**Paragraph 3 contains**:
- "Oscar Leonidas Cabrera Escalante, de cuarenta y siete años de edad" (arrendador)
- "Alejandro Arriola Taracena, de sesenta y dos años de edad" (arrendatario)
- "UNISUPER, SOCIEDAD ANONIMA" mentioned multiple times
- Multiple entity contexts mixed together

**Result**: The embedding model finds OTHER paragraphs that mention "arrendador" more prominently (para 5, 8, 17) but don't contain the actual data.

### Why Other Paragraphs Score Higher

| Paragraph | Why It Scores Higher | Does It Contain Data? |
|-----------|---------------------|----------------------|
| Para 5 | Mentions "arrendador" in context of leasing | NO |
| Para 8 | Discusses "arrendamiento" (rental contract) | NO |
| Para 17 | Signature block with "Administrador" | Partial (name only) |

---

## Recommendations

### Option A: Abandon Paragraph Chunking

Pure paragraph chunking cannot solve entity disambiguation. The fundamental problem is that paragraph 3 mixes both parties' data.

### Option B: Hybrid Chunking Strategy

1. **Sentence-level chunking for paragraph 3**
   - Split "NOSOTROS: a) Oscar... b) Alejandro..." into separate sentences
   - Entity data would be isolated

2. **Paragraph-level for other sections**
   - Contract terms, property details work well at paragraph level

### Option C: Entity-Aware Pre-Processing

1. Detect entity sections (parties clause)
2. Split by entity marker ("a)", "b)", etc.)
3. Embed entity sections separately

### Option D: Two-Stage Retrieval

1. First stage: Identify which SECTION contains entity info vs contract terms
2. Second stage: Within section, find specific field

---

## Assumption Validation Summary

| Assumption | Status | Evidence |
|------------|--------|----------|
| `jina-embeddings-v2-base-es` works for Spanish legal text | ✅ VALIDATED | Model loads, encodes, discriminates |
| Paragraph splitting produces coherent chunks | ⚠️ PARTIAL | Works for contract sections, fails for entity paragraph |
| Field descriptions semantically match relevant paragraphs | ❌ INVALIDATED | Entity fields never match correct paragraph |
| Sequential retrieval (top-1 → top-2 → top-3) finds values within 3 attempts | ❌ INVALIDATED | 9/27 fields not found even in top-5 |
| SLM can handle single-step extraction from a paragraph | ✅ VALIDATED | Phase 06 proved this |

---

## Gate 0 Checklist

- [x] LOI document paragraph analysis complete
- [x] Jina embeddings tested locally
- [x] Initial similarity scores computed
- [x] INVESTIGATION-FINDINGS.md drafted
- [x] Key technical decisions have evidence
- [x] **Critical finding documented**: Entity fields fail with paragraph chunking

**Blocker for Gate 0 Approval**: The investigation revealed a fundamental problem with the proposed approach. Need human input on whether to:
1. Proceed with modified design (hybrid chunking)
2. Abandon Phase 7
3. Pivot to alternative approach

---

*Investigation complete. Awaiting human decision before proceeding.*
