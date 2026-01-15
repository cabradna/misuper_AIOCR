# Conflict Detection & Self-Correction Strategies for SLM Extraction

## Research Status: COMPLETE

**Created**: 2026-01-06
**Purpose**: Investigate approaches to conflict detection and self-correction in LLM/SLM-based document extraction pipelines.

---

## Executive Summary

This research investigates how to detect and resolve extraction conflicts in a multi-pass LLM extraction system, specifically targeting small language models (SLMs, ≤13B parameters). The key findings are:

1. **Self-consistency via multiple samples is proven effective** but requires careful implementation for structured extraction
2. **Small models need strong verifiers** — self-verification alone is insufficient for SLMs
3. **Validation is cheaper than re-extraction** — NLI-based fact-checkers can verify extractions at 400x lower cost than LLM re-extraction
4. **Two dominant patterns exist**: retry-with-feedback loops and sample-then-vote consensus mechanisms

---

## 1. Self-Consistency & Voting Methods

### 1.1 Core Concept: Self-Consistency Prompting

Self-consistency, introduced by [Wang et al., 2022](https://arxiv.org/abs/2203.11171), replaces greedy decoding with a sample-and-vote approach:

> "It first samples a diverse set of reasoning paths instead of only taking the greedy one, and then selects the most consistent answer by marginalizing out the sampled reasoning paths."

The method works by:
1. Sampling multiple outputs at higher temperature
2. Extracting answers from each sample
3. Taking majority vote across samples

**Limitation for Extraction**: Traditional self-consistency relies on exact answer matching, which fails for free-form structured extraction where `{"name": "Juan García"}` and `{"name": "Juan Garcia López"}` are semantically close but string-different ([Learn Prompting](https://learnprompting.org/docs/intermediate/self_consistency)).

### 1.2 Universal Self-Consistency (USC)

[Universal Self-Consistency](https://arxiv.org/abs/2311.17311) (2024) addresses free-form outputs:

> "USC leverages LLMs themselves to select the most consistent answer among multiple candidates... Where previous methods required the extraction of identical answers, USC leverages LLMs to find internal consistency."

**Key Insight**: Instead of exact string matching, use an LLM to judge which candidate is most consistent with the others.

### 1.3 Ranked Voting Methods

[Ranked Voting Self-Consistency](https://arxiv.org/html/2505.10772v1) (2025) improves on majority voting:

> "Both majority voting and ranked voting may result in ties among multiple candidates. The ranked voting methods leverage ranking information, which effectively reduces the occurrence of ties."

Methods evaluated:
- Instant-runoff voting
- Borda count voting
- Mean reciprocal rank voting

### 1.4 Implementation: Extrai Library

[Extrai](https://github.com/Telsho/Extrai) implements consensus-based extraction:

> "We make the same request multiple times, using the same or different providers, and then select the values that meet a certain threshold."

**Architecture**:
1. Generate multiple extractions from same/different LLM providers
2. Hydrate JSON responses into SQLAlchemy objects
3. Apply consensus threshold — only values with sufficient frequency are accepted
4. Save consensus results to database

**Relevance to MiSuper**: This is the closest existing implementation to what we need. It proves the multi-sample consensus approach works for structured extraction.

---

## 2. LangGraph/LangChain Extraction Patterns

### 2.1 Official LangGraph Extraction with Retries

The [LangGraph extraction tutorial](https://langchain-ai.github.io/langgraph/tutorials/extraction/retries/) provides the canonical retry pattern:

> "The examples invoke a simple looping graph that: 1) Prompts the LLM to respond, 2) If it responds with tool calls, validate those, 3) If calls are correct, returns. Otherwise, formats the validation error as a new ToolMessage and prompts the LLM to fix the errors."

**Graph Structure**:
```
START → count_messages → llm → validator → [fallback or finalizer] → END
                          ↑__________________________|
```

**Two Approaches**:

| Approach | Description | Best For |
|----------|-------------|----------|
| **Complete Regeneration** | LLM regenerates entire output when validation fails | Simple schemas |
| **JSONPatch-Based** | LLM generates surgical patches to fix specific fields | Complex nested schemas |

**JSONPatch Advantage**:
> "Since the pydantic validation errors include the path in their errors, the LLM should be more reliable."

### 2.2 Reflection Agent Pattern

[LangGraph Reflection](https://github.com/langchain-ai/langgraph-reflection) implements a two-agent architecture:

> "The reflection agent uses two subagents: a 'main' agent attempting to solve the user's task, and a 'critique' agent that checks the main agent's work and offers critiques."

**Flow**:
1. Main agent generates output
2. Critique agent evaluates output
3. If critique found → main agent revises
4. If no critique → finish
5. Repeat until max iterations

**Performance** (from [LangChain Blog](https://blog.langchain.com/reflection-agents/)):
> "The system that verifies the code and makes efforts to correct it demonstrated a significant improvement... The iterative approach achieved an 81% success rate, compared to the 55% of the baseline."

### 2.3 Self-RAG and Corrective RAG

Related patterns from LangGraph tutorials:

- [Self-RAG](https://langchain-ai.github.io/langgraph/tutorials/rag/langgraph_self_rag/): Self-reflection on retrieved documents and generations
- [Corrective RAG (CRAG)](https://langchain-ai.github.io/langgraph/tutorials/rag/langgraph_crag/): Self-grading on retrieved documents with web search fallback
- [Adaptive RAG](https://langchain-ai.github.io/langgraph/tutorials/rag/langgraph_adaptive_rag/): Query analysis combined with self-corrective RAG

---

## 3. Academic Research on SLM Self-Correction

### 3.1 Critical Finding: SLMs Need Strong Verifiers

[Small Language Models Need Strong Verifiers to Self-Correct Reasoning](https://arxiv.org/abs/2404.17140) (2024) is the most relevant academic work:

> "This work explores whether small (≤ 13B) language models have the ability of self-correction on reasoning tasks with minimal inputs from stronger LMs."

**Key Results**:
- With weak self-verifier: "minor improvements" only
- With GPT-4 verifier: "+8.3 average accuracy across five datasets for Gemma-7b-it"
- **Conclusion**: "Small language models require strong external verifiers to effectively self-correct"

**Implication for MiSuper**: We cannot rely on the SLM to verify its own extractions. We need either:
1. An external verifier (could be a specialized small model)
2. Multiple samples + consensus (reduces need for explicit verification)
3. NLI-based fact-checking (see Section 5)

### 3.2 CRITIC Framework

[CRITIC](https://arxiv.org/abs/2305.11738) (ICLR 2024) enables tool-interactive self-correction:

> "CRITIC is a framework that allows LLMs... to validate and progressively amend their own outputs in a manner similar to human interaction with tools."

**Pattern**:
1. Generate initial output
2. Interact with external tools to verify
3. Generate critiques from verification
4. Use critiques as feedback to correct output

**Relevance**: For extraction, the "tool" could be an NLI model checking if extracted values are grounded in the source document.

### 3.3 Self-Taught Self-Correction (2025)

[Self-Taught Self-Correction for Small Language Models](https://arxiv.org/html/2503.08681v1) attempts intrinsic self-correction:

> "An alternative approach is intrinsic self-correction, where the model refines its own outputs without relying on external critics."

This uses self-generated training data to teach models to self-correct. However, results suggest this remains challenging for truly small models.

### 3.4 Survey: When Can LLMs Actually Correct Mistakes?

[When Can LLMs Actually Correct Their Own Mistakes?](https://arxiv.org/html/2406.01297v3) (2024) surveys the field:

> "Self-correction has been studied using additional information for improving feedback, including external tools such as code interpreters, external knowledge retrieved via web search, or fine-tuning."

**Taxonomy of Self-Correction**:
| Type | Description | External Info? |
|------|-------------|----------------|
| Intrinsic | Model critiques itself | No |
| Tool-augmented | Uses code execution, search, etc. | Yes |
| Fine-tuned | Trained on correction examples | Yes (training) |

---

## 4. Validation & Verification Approaches

### 4.1 MiniCheck: Efficient Fact-Checking

[MiniCheck](https://github.com/Liyan06/MiniCheck) (EMNLP 2024) is highly relevant for our use case:

> "The researchers show how to build small fact-checking models that have GPT-4-level performance but for 400x lower cost."

**How It Works**:
- Input: (document, claim) pair
- Output: Is the claim supported by the document? (binary)
- Model: Fine-tuned Flan-T5-Large (770M params) or Bespoke-7B

**For Extraction Validation**:
```
Document: "Oscar Leonidas Cabrera Escalante, de cuarenta y siete años..."
Claim: "arrendador_edad = 47"
MiniCheck: SUPPORTED ✓
```

**Performance**:
> "MiniCheck-FT5 (770M parameters) outperforms all systems of comparable size and reaches GPT-4 accuracy."

**Inference Speed**: 30 mins for 29K examples on single A6000 GPU

### 4.2 NLI-Based Verification

From [SafePassage](https://arxiv.org/html/2510.00276) and related work:

> "DeBERTaV3 finetuned for NLI as a cross-encoder can be used for verification... The DeBERTaV3 NLI model finetuned on a mix of LLM- and human-annotated data performs best for predicting if an extracted entity is a hallucination."

**Approach**:
1. Extract value with LLM
2. Formulate as NLI premise-hypothesis pair:
   - Premise: source document
   - Hypothesis: "The [field] is [extracted_value]"
3. Run through NLI model
4. If ENTAILMENT → accept; if CONTRADICTION → reject

**Cost**: ~250 predictions/second, ~2000x cheaper than LLM verification

### 4.3 Three-Stage Validation Pipeline

From [Verified Extraction Research](https://www.preprints.org/manuscript/202511.2140):

> "A three-stage validation pipeline—syntactic, semantic, and textual-fidelity checks—helps mitigate 'structured hallucination,' where outputs appear confident and schema-valid but are factually incorrect."

**Stages**:
1. **Syntactic**: JSON schema conformance, type checking
2. **Semantic**: Business rule validation, cross-field consistency
3. **Textual-fidelity**: NLI grounding check against source

### 4.4 Cross-Field Validation

From [Pydantic LLM Validation](https://machinelearningmastery.com/the-complete-guide-to-using-pydantic-for-validating-llm-outputs/):

> "Cross-field dependency validation involves relationships between multiple fields within the same record... such as ensuring that start dates precede end dates."

**Examples for LOI Extraction**:
- `plazo_contrato` years should align with `fecha_inicio` + `fecha_fin`
- `arrendador_nombre` should appear in signature section
- `monto_renta` currency should match contract currency

From [Instructor Library](https://python.useinstructor.com/concepts/semantic_validation/):
> "Semantic validation expands what's possible with validation beyond traditional rule-based approaches. By using LLMs to validate content against natural language criteria."

---

## 5. Production Document Extraction Systems

### 5.1 Google LangExtract

[Google's LangExtract](https://github.com/google/langextract) implements production-grade extraction:

**Key Features**:
- **Multiple Passes**: `extraction_passes=3` "Improves recall through multiple passes"
- **Source Grounding**: "Maps every extraction to its exact location in the source text"
- **Parallel Processing**: `max_workers=20` for concurrent chunk processing

**Relevance**: Proves multi-pass extraction improves recall. The source grounding feature enables verification.

### 5.2 Commercial Systems (Azure, AWS, Google)

Commercial document AI services share common patterns:

| System | Confidence Approach |
|--------|---------------------|
| AWS Textract | 0-100% per element |
| Azure Document Intelligence | 0-1 per field |
| Google Document AI | Confidence + bounding box |

**Common Pattern**: Threshold-based routing to human review for low-confidence extractions.

---

## 6. Synthesis: Approaches for MiSuper

Based on this research, here are the viable approaches for our conflict detection problem:

### Approach A: Multi-Sample Consensus (Extrai-style)

```
┌─────────────────────────────────────────────────────────┐
│                    CONSENSUS EXTRACTION                  │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  Document ──┬──► Sample 1 ──┐                           │
│             ├──► Sample 2 ──┼──► Consensus ──► Output   │
│             └──► Sample 3 ──┘     (≥2/3)                │
│                                                          │
│  Same field extracted 3x, majority wins                  │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

**Pros**:
- Simple, proven pattern
- No external verifier needed
- Works with any LLM

**Cons**:
- 3x LLM calls
- Exact match issues (need fuzzy comparison)

### Approach B: Extract + Verify (MiniCheck-style)

```
┌─────────────────────────────────────────────────────────┐
│                  VERIFY-THEN-CORRECT                     │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  Document ──► Extract ──► Verify ──┬──► Accept          │
│                  ↑          │      │                     │
│                  └──────────┘      └──► Re-extract      │
│                  (if failed)           (failed fields)  │
│                                                          │
│  NLI model verifies each extraction against document    │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

**Pros**:
- Cheap verification (400x cheaper than LLM)
- Only re-extract failures
- Explicit grounding check

**Cons**:
- Need to deploy/call NLI model
- Verification may miss semantic errors

### Approach C: Reflection Agent (LangGraph-style)

```
┌─────────────────────────────────────────────────────────┐
│                   REFLECTION AGENT                       │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  Document ──► Extract ──► Critique ──┬──► Accept        │
│                  ↑           │       │                   │
│                  └───────────┘       └──► Revise        │
│                  (with critique)                         │
│                                                          │
│  Separate "critic" prompt evaluates extraction          │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

**Pros**:
- Battle-tested pattern
- Flexible critique criteria
- Can catch semantic issues

**Cons**:
- SLMs struggle as self-critics
- 2x LLM calls minimum

### Approach D: Hybrid Multi-Pass + Verification

```
┌─────────────────────────────────────────────────────────┐
│                   HYBRID APPROACH                        │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  Pass 1 (Bulk) ────────────────────┐                    │
│  Pass 2 (Context, missing only) ───┼──► Merge histories │
│  Pass 3 (Targeted, missing only) ──┘         │          │
│                                              ▼          │
│                                    ┌─────────────────┐  │
│                                    │ NLI Verification │  │
│                                    │ (all extractions)│  │
│                                    └────────┬────────┘  │
│                                             │           │
│                              ┌──────────────┴───────┐   │
│                              ▼                      ▼   │
│                         Verified              Failed    │
│                         (accept)           (re-extract) │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

**Pros**:
- Keeps current multi-pass structure
- Adds verification without consensus overhead
- Only re-extracts verified failures

**Cons**:
- Adds NLI dependency
- More complex architecture

---

## 7. Recommendations

### Primary Recommendation: Approach D (Hybrid)

Given our constraints (SLMs, Spanish documents, 54 fields), the hybrid approach offers the best balance:

1. **Keep multi-pass extraction** — proven to improve recall
2. **Add NLI verification** — cheap, effective, catches hallucinations
3. **Re-extract only failures** — efficient use of LLM calls
4. **Fact-check disambiguation** — already in design, validate it works

### Implementation Priorities

| Priority | Component | Rationale |
|----------|-----------|-----------|
| 1 | MiniCheck integration | Enables verification at scale |
| 2 | Fuzzy value comparison | Required for consensus to work |
| 3 | Cross-field validation | Catches semantic inconsistencies |
| 4 | Confidence scoring from verification | More meaningful than pass-count |

### Open Questions

1. **Does MiniCheck work for Spanish?** May need fine-tuning or alternative
2. **What verification threshold triggers re-extraction?** Needs empirical testing
3. **Can we batch verification calls?** Critical for latency
4. **Should we verify ALL extractions or sample?** Cost/accuracy tradeoff

---

## 8. Selected Approach: Reading Comprehension Consensus

Based on our analysis, we selected a hybrid approach that combines programmatic frequency counting with LLM-based reading comprehension for disambiguation.

### 8.1 Core Principle

**Programmatic work stays programmatic. LLM work stays semantic.**

| Task | Handler | Why |
|------|---------|-----|
| Counting frequencies | Code | Trivial, free, deterministic |
| Grouping exact matches | Code | String comparison is instant |
| Semantic equivalence | LLM | Requires understanding context |

### 8.2 The Pattern

```
┌─────────────────────────────────────────────────────────────────┐
│              READING COMPREHENSION CONSENSUS                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  INPUT: N samples for field "arrendador_nombre"                 │
│    ["Juan García", "Juan García López", "Juan García",          │
│     "Juan García", "Juan García López"]                         │
│                                                                  │
│  STEP 1: Programmatic Frequency Count (no LLM)                  │
│  ─────────────────────────────────────────────                  │
│    "Juan García"       → 3/5 → 0.60                             │
│    "Juan García López" → 2/5 → 0.40                             │
│                                                                  │
│  STEP 2: Check for Unanimous Consensus                          │
│  ─────────────────────────────────────                          │
│    If only 1 unique value → return immediately, skip LLM        │
│                                                                  │
│  STEP 3: LLM Reading Comprehension (only if needed)             │
│  ─────────────────────────────────────────────────              │
│    Present as SAT-style question with:                          │
│    - Full source document                                       │
│    - Context from unanimous fields                              │
│    - Candidate answers with initial confidence                  │
│    - Field type from schema                                     │
│                                                                  │
│  STEP 4: LLM Returns Selection                                  │
│  ─────────────────────────────                                  │
│    {"respuesta": "Juan García López", "confianza": 0.95}        │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 8.3 Prompt Structure

```
CONTEXTO ESTABLECIDO:
Los siguientes campos ya fueron extraídos con alta confianza:
- arrendatario_nombre: "UNISUPER, SOCIEDAD ANÓNIMA"
- proyecto_nombre: "LA TORRE MASAGUA"
- fecha_firma: "10 de septiembre de 2025"

TEXTO FUENTE:
"""
{full_document_text}
"""

CAMPO A DETERMINAR:
- Nombre: arrendador_nombre
- Tipo: string
- Descripción: Nombre completo del arrendador (quien alquila el inmueble)

RESULTADOS INICIALES:
Extrajimos este campo múltiples veces con los siguientes resultados:
1. "Juan García" — confianza inicial: 0.60 (3 de 5 extracciones)
2. "Juan García López" — confianza inicial: 0.40 (2 de 5 extracciones)

INSTRUCCIÓN:
Revisa el texto fuente. ¿Cuál es el valor correcto para este campo?

Responde SOLO en formato JSON:
{"respuesta": "...", "confianza": 0.0-1.0}

Ejemplo de respuesta:
{"respuesta": "Juan García López", "confianza": 0.95}

Si ninguna opción es correcta, propón la correcta.
Si no se puede determinar, responde:
{"respuesta": null, "confianza": 0.0}
```

### 8.4 Key Design Decisions

#### Full Document as Source
The LLM receives the complete document text, not excerpts. This ensures:
- No relevant context is accidentally omitted
- LLM can cross-reference information across sections
- Consistent with how the original extraction was performed

#### Unanimous Fields as Context
Include all fields where N/N samples agreed (100% consensus). This:
- Helps LLM understand document structure (who are the parties, what's the deal)
- Provides reference points ("we know the tenant is UNISUPER, so who is the landlord?")
- Reduces ambiguity without biasing the answer

#### Schema Type Included
The field's type from the schema (string, integer, date, etc.) is shown because:
- Clarifies expected format
- Helps LLM understand if values like "47" vs "cuarenta y siete" are equivalent
- Matches the structured output constraint

#### Response Format: ONLY respuesta + confianza

**Critical**: We deliberately exclude `razonamiento` (reasoning) from the response.

| With Reasoning | Without Reasoning |
|----------------|-------------------|
| `{"respuesta": "...", "confianza": 0.9, "razonamiento": "..."}` | `{"respuesta": "...", "confianza": 0.9}` |
| LLM spends tokens explaining | LLM focuses entirely on answer |
| May introduce hallucination in explanation | Cleaner, more reliable output |
| Harder to parse, more failure modes | Simple, predictable JSON |

**Why this matters for SLMs**:

Small language models have limited per-call token budgets. Every token spent on explanation is a token not spent on reasoning about the answer. Research shows that forcing models to explain can actually reduce accuracy on the primary task, especially for smaller models.

> "SLMs should conserve per-call tokens to fully dedicate their limited reasoning capacity to producing the correct answer, not justifying it."

The confidence score (0.0-1.0) provides sufficient signal for downstream decisions without requiring explanation.

### 8.5 Configuration Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `n_samples` | 3 | Number of extraction attempts per field |
| `threshold` | 0.5 | Minimum confidence to accept (majority) |

These are tunable based on:
- **Model capability**: Better models may need fewer samples
- **Document complexity**: Complex documents may need more samples
- **Cost tolerance**: More samples = more LLM calls

### 8.6 Implementation Flow

```python
from collections import Counter
from dataclasses import dataclass

@dataclass
class ConsensusResult:
    value: any
    confidence: float
    status: str  # "unanimous", "consensus", "weak", "no_consensus"


def resolve_field(
    field_name: str,
    field_type: str,
    field_description: str,
    samples: list,
    document_text: str,
    unanimous_fields: dict,
    llm,
    threshold: float = 0.5
) -> ConsensusResult:
    """
    Resolve a field using reading comprehension consensus.

    Args:
        field_name: Name of field to resolve
        field_type: Schema type (string, integer, etc.)
        field_description: Human description of field
        samples: List of N extracted values
        document_text: Full source document
        unanimous_fields: Dict of fields with 100% agreement
        llm: LLM client
        threshold: Minimum confidence to accept
    """
    n = len(samples)
    non_null = [s for s in samples if s is not None]

    # All null
    if not non_null:
        return ConsensusResult(None, 1.0, "unanimous")

    # Count frequencies
    frequencies = Counter(str(s) for s in non_null)

    # Single unique value = unanimous
    if len(frequencies) == 1:
        value = non_null[0]
        conf = len(non_null) / n
        return ConsensusResult(value, conf, "unanimous")

    # Multiple values — build candidates with confidence
    candidates = [
        {"valor": val, "confianza": count / n}
        for val, count in frequencies.most_common()
    ]

    # Ask LLM to resolve via reading comprehension
    prompt = build_reading_comprehension_prompt(
        field_name=field_name,
        field_type=field_type,
        field_description=field_description,
        candidates=candidates,
        document_text=document_text,
        unanimous_fields=unanimous_fields
    )

    # Call LLM with structured output
    response = llm.complete(
        prompt,
        response_format={
            "type": "json_object",
            "schema": {
                "type": "object",
                "properties": {
                    "respuesta": {"type": ["string", "number", "null"]},
                    "confianza": {"type": "number", "minimum": 0, "maximum": 1}
                },
                "required": ["respuesta", "confianza"]
            }
        },
        temperature=0
    )

    result = parse_json(response)

    # Determine status based on confidence
    conf = result["confianza"]
    if conf >= 0.9:
        status = "consensus"
    elif conf >= threshold:
        status = "weak"
    else:
        status = "no_consensus"

    return ConsensusResult(
        value=result["respuesta"] if conf >= threshold else None,
        confidence=conf,
        status=status
    )
```

### 8.7 Why Reading Comprehension Works for SLMs

1. **Familiar task format**: LLMs are extensively trained on reading comprehension, SAT-style questions, and QA datasets

2. **Grounded in source**: The answer must come from the document, reducing hallucination

3. **Context-aware**: Unanimous fields provide scaffolding without biasing

4. **Simple output**: Binary-ish decision (pick from candidates or propose alternative) is easier than open generation

5. **Token-efficient**: No wasted tokens on explanation, all capacity goes to the answer

---

## Sources

### Academic Papers
- [Self-Consistency Improves Chain of Thought Reasoning](https://arxiv.org/abs/2203.11171) — Wang et al., 2022
- [Universal Self-Consistency](https://arxiv.org/abs/2311.17311) — 2024
- [Ranked Voting Self-Consistency](https://arxiv.org/html/2505.10772v1) — 2025
- [CRITIC: Tool-Interactive Critiquing](https://arxiv.org/abs/2305.11738) — ICLR 2024
- [Small LMs Need Strong Verifiers](https://arxiv.org/abs/2404.17140) — 2024
- [Self-Taught Self-Correction](https://arxiv.org/html/2503.08681v1) — 2025
- [When Can LLMs Correct Mistakes?](https://arxiv.org/html/2406.01297v3) — Survey, 2024
- [MiniCheck: Efficient Fact-Checking](https://arxiv.org/abs/2404.10774) — EMNLP 2024
- [SafePassage: High-Fidelity Extraction](https://arxiv.org/html/2510.00276) — 2024

### Tutorials & Documentation
- [LangGraph Extraction with Retries](https://langchain-ai.github.io/langgraph/tutorials/extraction/retries/)
- [LangGraph Reflection Agents](https://blog.langchain.com/reflection-agents/)
- [Self-RAG Tutorial](https://langchain-ai.github.io/langgraph/tutorials/rag/langgraph_self_rag/)
- [Corrective RAG Tutorial](https://langchain-ai.github.io/langgraph/tutorials/rag/langgraph_crag/)
- [Instructor Semantic Validation](https://python.useinstructor.com/concepts/semantic_validation/)
- [Pydantic LLM Validation Guide](https://machinelearningmastery.com/the-complete-guide-to-using-pydantic-for-validating-llm-outputs/)

### GitHub Repositories
- [LangGraph Extraction Retries](https://github.com/langchain-ai/langgraph/blob/main/docs/docs/tutorials/extraction/retries.ipynb)
- [LangGraph Reflection](https://github.com/langchain-ai/langgraph-reflection)
- [Extrai: Consensus Extraction](https://github.com/Telsho/Extrai)
- [MiniCheck](https://github.com/Liyan06/MiniCheck)
- [Google LangExtract](https://github.com/google/langextract)
- [Awesome LLM Self-Consistency](https://github.com/SuperBruceJia/Awesome-LLM-Self-Consistency)
- [LLM Self-Correction Papers](https://github.com/ryokamoi/llm-self-correction-papers)

### Other Resources
- [Learn Prompting: Self-Consistency](https://learnprompting.org/docs/intermediate/self_consistency)
- [Prompt Engineering Guide: Consistency](https://www.promptingguide.ai/techniques/consistency)
- [Emergent Mind: Self-Consistency](https://www.emergentmind.com/topics/self-consistency-prompting)
