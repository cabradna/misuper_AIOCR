# Phase 05 — LangGraph Reasoning Engine: Context and Rationale

## Purpose

Design and prototype a **LangGraph-based reasoning graph** that enables small language models (SLMs) to achieve extraction accuracy comparable to large cloud LLMs. This phase addresses the core challenge discovered in Phase 4: **naive prompt engineering is insufficient for SLMs**.

**Business Outcome**: Enable on-premise deployment with acceptable quality, eliminating cloud API dependency and per-document costs.

## Summary of the Problem

Phase 4 benchmarking reveals that **think-act prompting (naive prompt engineering) does not help small models achieve performance comparable to LLMs** on Spanish document extraction. The gap is not just model size—it's reasoning capability.

### Current Limitations

| Limitation | Impact |
|------------|--------|
| **Single-pass extraction fails** | SLMs hallucinate, miss fields, or produce malformed JSON |
| **54 fields overwhelm context** | Small context windows can't hold schema + document + instructions |
| **No self-correction** | Errors propagate without detection or recovery |
| **Token inefficiency** | Entire document processed even when extracting one field |

### User Pain Points

- **Quality gap**: SLMs at 60-70% accuracy vs Gemini at 95%+ is unacceptable for production
- **All-or-nothing**: Either pay cloud API costs or accept poor quality
- **No graceful degradation**: When extraction fails, entire document fails

## How We Got Here

| Phase | Contribution | Gap Identified |
|-------|--------------|----------------|
| Phase 1 | Gemini POC — 95%+ accuracy baseline | Cloud dependency, $0.50-1.50/doc |
| Phase 2 | API wrapper — production structure | No local alternative |
| Phase 3 | Pricing model — on-prem economics | Quality assumptions unvalidated |
| Phase 4 | Benchmark — measured SLM quality | **SLMs fail with naive prompting** |
| **Phase 5** | **LangGraph engine — reasoning-enhanced extraction** | — |

### Phase 4 Benchmark Results: Target Models

The following models were validated on Spanish LOI extraction (Phase 4, January 2026). These are the **primary targets** for the reasoning engine:

| Rank | Model | Accuracy | Correct/Total | Latency | Notes |
|------|-------|----------|---------------|---------|-------|
| 1 | **qwen3-1.7b** | 91.7% | 33/36 | 12900ms | Best overall - requires NO max_tokens |
| 2 | **qwen3-4b-awq** | 88.9% | 32/36 | 10864ms | AWQ quantized (4-bit) |
| 3 | **smollm3-3b** | 86.1% | 31/36 | 16347ms | Third best |
| 4 | llama32-3b | 52.8% | 19/36 | 18172ms | Needed max_model_len=6144 |
| 5 | llama32-1b | 47.2% | 17/36 | 9813ms | High hallucination rate |

**Key findings:**
- **Best performer**: qwen3-1.7b at 91.7% — **primary target for Phase 5**
- **Critical config**: Qwen3 models need NO max_tokens limit (uses internal thinking tokens)
- **Hardware constraint**: RTX 4070 Ti has ~9.5GB usable VRAM with desktop running
- **gpu-memory-utilization**: 0.7 worked for Phase 4 testing

**Primary recommendation**: Use **qwen3-1.7b** for Phase 5 development and benchmarking.

### Key Insight from Research

Academic research (SLM-MATRIX, SMART SLM) demonstrates that **process-level improvements can compensate for parameter-level limitations**:

> "SLM-MATRIX achieves 92.85% accuracy on extraction tasks using only open-source small language models, without any fine-tuning or expensive GPU resources."
> — [Nature npj Computational Materials, July 2025](https://www.nature.com/articles/s41524-025-01719-x)

## Why Now

1. **Phase 4 data available** — Benchmark results identify which models are closest to production-ready
2. **LangGraph matured** — v1.0.5 supports parallel agents, Send API, checkpointing
3. **vLLM structured output** — JSON schema constrained generation reduces hallucination
4. **Research validates approach** — Multi-agent + iterative extraction proven effective

## Why LangGraph (Not Custom Pipeline)

| Feature | LangGraph | Custom Pipeline |
|---------|-----------|-----------------|
| Parallel execution | Native (fan-out/fan-in) | Manual threading |
| State persistence | Built-in checkpointing | Custom implementation |
| Self-correction loops | First-class support | Complex conditionals |
| Visualization | LangGraph Studio | None |
| Error recovery | Transactional supersteps | Manual rollback |
| Ecosystem | LangChain tools, MCP | Build from scratch |

---

## Proposed Solution: Multi-Sample Extraction with SAT-Style Voting

### Core Hypothesis

**If we run bulk extraction multiple times and resolve conflicts via SAT-style reading comprehension questions, SLMs can achieve acceptable accuracy through consensus.**

### Design Principles

1. **Document-agnostic**: Works with any document type given a schema
2. **User-friendly schemas**: No entity definitions or chunking hints required
3. **Reuse proven prompts**: Bulk extraction uses POC's `build_extraction_prompt()`
4. **SAT-style disambiguation**: Multiple choice questions leverage LLM training on reading comprehension
5. **LLM-reported confidence**: Model returns confidence score, not calculated from frequency
6. **YAML prompt templates**: Use `$placeholder` syntax matching POC patterns

### Strategy: Multi-Sample Bulk + Voting

```
Phase 1: Multi-Sample Bulk Extraction
├── Run bulk extraction N times (N configurable, default 3)
├── Same prompt each time (POC's build_extraction_prompt)
├── Accumulate all results per field
└── Collapse identical values (normalize)

Phase 2: Per-Field Resolution
├── Unanimous (1 unique value) → Accept immediately
└── Conflict (multiple unique values) → SAT disambiguation

Phase 3: SAT-Style Disambiguation (only for conflicts)
├── Present full document text
├── Show unique extracted values as options (a, b, c...)
├── Add pairwise combinations ("a y b", "b y c", "a y c")
├── Add "Todas las anteriores" option
├── Add "Ninguna de las anteriores" option
└── LLM returns: {"respuesta": "c", "confianza": 0.95}

Output
├── Per field: final value + confidence (from LLM)
└── "Ninguna" → null (field not present in document)
```

### Example: SAT-Style Question

Given 5 samples for `arrendador_nombre`:
- `["Juan Perez Zaid", "Juan P. Z.", "Juan Perez Zaid", "Juan Perez", "Juan Perez"]`

Collapsed unique values:
- a) Juan Perez Zaid
- b) Juan P. Z.
- c) Juan Perez

SAT question:
> ¿Cuál de las siguientes opciones representa de manera **más precisa y completa** el valor del campo "arrendador_nombre"?

Options:
- A) Juan Perez Zaid
- B) Juan P. Z.
- C) Juan Perez
- D) Ninguna de las anteriores

**Note**: No combinations or "Todas" — the wording "más precisa y completa" guides the LLM to prefer the most complete answer (A in this case).

### Why SAT-Style Works for SLMs

| Advantage | Explanation |
|-----------|-------------|
| **Familiar format** | LLMs extensively trained on reading comprehension, SAT, QA datasets |
| **Grounded in source** | Answer must come from document, reducing hallucination |
| **Bounded choices** | Easier than open generation — pick from candidates |
| **"Más precisa y completa"** | Wording guides LLM to prefer most informative answer |

### Key Design Patterns (from Research)

| Pattern | Source | Application |
|---------|--------|-------------|
| **Multi-sample consensus** | Extrai, Self-Consistency | Run extraction N times, vote |
| **Reading comprehension** | SAT/QA datasets | Disambiguation via multiple choice |
| **Structured output** | vLLM guided_json | Constrained JSON generation |
| **YAML prompts** | POC convention | `$placeholder` templating |

---

## Current Codebase Context

### Extraction Pipeline (poc/extractor.py)

```python
# Current: Single-pass Gemini call
response = client.models.generate_content(
    model="gemini-3-pro-preview",
    contents=[uploaded_file, prompt],  # Full PDF + full schema
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=gemini_schema,
    ),
)
```

**Problems for SLMs**:
1. Full 54-field schema in single call overwhelms context
2. No retry on validation failure
3. No field-level confidence
4. No self-correction loop

### Schema Structure (poc/schemas/minuta_schema.json)

- **54 fields** with descriptions
- **x-extraction config**: locale, entity filtering
- **Field types**: strings, integers (paired with text representations)

### Benchmark Infrastructure (benchmark/)

- **vLLM integration** via OpenAI-compatible API
- **RapidFuzz** for accuracy scoring
- **Ground truth** for 5 LOI documents

---

## Constraints and Risks

### Technical Constraints

| Constraint | Impact |
|------------|--------|
| **vLLM/Ollama required** | Must integrate with existing benchmark infra |
| **8GB VRAM limit** | Graph orchestration must be lightweight |
| **Python 3.10+** | LangGraph compatibility |
| **Spanish extraction** | Prompts must remain in Spanish |

### Infrastructure Constraints

| Constraint | Impact |
|------------|--------|
| **Local inference** | No cloud API calls in production path |
| **Single GPU** | Parallel execution is logical, not hardware |
| **Limited documents** | 5 ground truth docs for validation |

### Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Orchestration overhead negates SLM speed | Medium | High | Profile early; batch calls where possible |
| Parallel extraction causes race conditions | Low | Medium | Use LangGraph reducers for state merge |
| Iterative extraction still insufficient | Medium | High | Design hybrid fallback to Gemini |
| LangGraph learning curve delays delivery | Low | Medium | Start with minimal viable graph |

---

## What This Phase Will Change (High Level)

### New Components

```
poc/
├── reasoning_engine/
│   ├── __init__.py
│   ├── graph.py           # LangGraph StateGraph definition
│   ├── state.py           # State types (ExtractionState, FieldSamples, etc.)
│   ├── config.py          # Graph configuration (n_samples, etc.)
│   ├── nodes/
│   │   ├── __init__.py
│   │   ├── bulk_sampler.py        # Run bulk extraction N times
│   │   ├── conflict_resolver.py   # Detect conflicts, build SAT options
│   │   ├── sat_disambiguator.py   # SAT-style multiple choice resolution
│   │   └── finalizer.py           # Aggregate results, output
│   └── prompts/
│       ├── __init__.py
│       ├── bulk_extraction.yaml   # Reused from POC pattern
│       └── sat_disambiguation.yaml # SAT-style question template
```

**Note**: Text extraction (PDF/OCR → markdown) is **out of scope** for this phase. The graph assumes pre-extracted document text as input (e.g., `misuper_docs/LOI_LT_MASAGUA.md`).

### Modified Components

| File | Change |
|------|--------|
| `poc/extractor.py` | Add `extract_with_graph()` alternative |
| `poc/api.py` | Add `/extract-graph` endpoint |
| `benchmark/extraction.py` | Add graph-based extraction benchmark |

### Dependencies Added

```
langgraph>=1.0.5
langgraph-checkpoint>=3.0.1
```

**Deferred**: `pymupdf4llm`, `pymupdf` — PDF/OCR text extraction deferred to future phase.

---

## Success Criteria

### MVP (Minimum Viable Prototype)

1. **Working graph** that extracts at least 10 fields iteratively from pre-extracted text
2. **Measurable improvement** over single-pass extraction (any % gain)
3. **Self-correction loop** that fixes at least one validation error
4. **Benchmarkable** via existing infrastructure
5. **Tested** with `misuper_docs/LOI_LT_MASAGUA.md` as input

### Full Success

1. **Measurable accuracy improvement** over Phase 4 baselines with qwen3-4b and llama32-3b
2. **All 54 fields** extracted via graph
3. **Parallel extraction** demonstrably faster than sequential
4. **Integrated** with benchmark runner for comparison
5. **Documented** architecture and configuration
6. **Baseline comparison**: Clear delta vs Phase 4 single-pass results (66.7% for top models)

### Stretch Goals

- Confidence scoring per field
- Automatic fallback to Gemini for low-confidence fields
- Visual graph debugging via LangGraph Studio

---

## Open Questions

### Resolved Questions

| Question | Answer |
|----------|--------|
| Which LangGraph version? | v1.0.5 (latest stable) |
| Can use with vLLM? | Yes, via OpenAI-compatible interface |
| Chunking approach? | **Not required** — document-agnostic design |
| Token usage concerns? | **Not a concern** — local inference, optimize for accuracy |
| Schema complexity? | **Keep simple** — user-friendly, no entity definitions required |
| **Extraction strategy?** | ✅ Multi-sample bulk (N times) + SAT voting — NOT 3-pass approach |
| **N samples default?** | ✅ 3 (configurable) |
| **Bulk extraction prompt?** | ✅ Reuse `poc/extractor.py:build_extraction_prompt()` |
| **Disambiguation approach?** | ✅ SAT-style multiple choice (reading comprehension) |
| **Confidence scoring?** | ✅ LLM returns confidence in JSON response — NOT calculated from frequency |
| **Prompt format?** | ✅ YAML files with `$placeholder` syntax |
| **Conflict detection?** | ✅ Programmatic — collapse identical values, count unique |
| **SAT prompt wording?** | ✅ "¿Cuál...representa de manera más precisa y completa...?" |
| **SAT options?** | ✅ Unique values + "Ninguna" only (no combinations, no "Todas") |
| **All-null samples?** | ✅ Skip disambiguation — field is absent from document |

### Remaining Questions

| Question | Decision Needed |
|----------|-----------------|
| **State/checkpoint format** | What structure for intermediate extraction state? |
| **Memory backend** | In-memory vs SQLite checkpoint for persistence? |
| **UI integration** | How to surface confidence flags for human review? (future phase) |

---

## Research Sources

### LangGraph

- [LangGraph 1.0.5 PyPI](https://pypi.org/project/langgraph/)
- [LangGraph Multi-Agent Orchestration Guide](https://latenode.com/blog/ai-frameworks-technical-infrastructure/langgraph-multi-agent-orchestration/langgraph-multi-agent-orchestration-complete-framework-guide-architecture-analysis-2025)
- [Complex Data Extraction with Retries](https://langchain-ai.github.io/langgraph/tutorials/extraction/retries/)
- [Send API for Map-Reduce](https://medium.com/ai-engineering-bootcamp/map-reduce-with-the-send-api-in-langgraph-29b92078b47d)
- [Parallel Nodes in LangGraph](https://medium.com/@gmurro/parallel-nodes-in-langgraph-managing-concurrent-branches-with-the-deferred-execution-d7e94d03ef78)

### SLM Optimization

- [SLM-MATRIX: Nature npj Computational Materials](https://www.nature.com/articles/s41524-025-01719-x)
- [SLM-MATRIX GitHub](https://github.com/AmberGTP5/SLM-MATRIX)
- [SMART SLM: arXiv](https://arxiv.org/abs/2512.21280v1)
- [Small LLMs for Document Extraction (Microsoft)](https://techcommunity.microsoft.com/blog/azureforisvandstartupstechnicalblog/evaluating-the-quality-of-ai-document-data-extraction-with-small-and-large-langu/4157719)
- [SLM-MUX: Orchestrating SLMs for Reasoning](https://arxiv.org/html/2510.05077)

### Structured Extraction

- [Google LangExtract](https://github.com/google/langextract)
- [vLLM Structured Outputs](https://docs.vllm.ai/en/latest/features/structured_outputs/)
- [Self-Improving Document Extraction Agent](https://dev.to/oliver_s_516239543d897f1d/build-an-self-improving-ai-agent-that-turns-documents-into-structured-data-with-langgraph-3gcb)

### PDF Processing (Deferred)

PDF/OCR text extraction is out of scope for this phase. For future reference:
- [PyMuPDF4LLM](https://medium.com/@danushidk507/using-pymupdf4llm-a-practical-guide-for-pdf-extraction-in-llm-rag-environments-63649915abbf)
- [LlamaIndex PDF Parsing](https://www.llamaindex.ai/blog/mastering-pdfs-extracting-sections-headings-paragraphs-and-tables-with-cutting-edge-parser-faea18870125)

### Local Inference

- [LangGraph + Ollama Guide (DigitalOcean)](https://www.digitalocean.com/community/tutorials/local-ai-agents-with-langgraph-and-ollama)
- [Deep Research Agent with Qwen3 + Ollama](https://composio.dev/blog/deep-research-agent-qwen3-using-langgraph-and-ollama)
