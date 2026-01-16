# Phase 03 — Pricing Model & Dashboard: Requirements

## Functional Requirements

### FR-01: Cost Component Tracking

**WHEN** a document is processed through the pipeline
**THE SYSTEM SHALL** log the following cost components:
- Input token count (PDF + prompt + schema)
- Output token count (extracted JSON)
- Model used (e.g., gemini-3-pro-preview)
- Request duration (for compute cost estimation)
- Timestamp (for cost versioning)

### FR-02: Cost Calculation Engine

**WHEN** given usage parameters (documents, model, volume)
**THE SYSTEM SHALL** calculate:
- Per-document cost breakdown
- Monthly projected cost
- Annual projected cost
- Cost by component (LLM, hosting, storage)
- **Blended model costs** (extraction via 3 Pro + injection via 2.5 Flash)

### FR-02a: Operation-Based Model Selection

**WHEN** calculating LLM costs
**THE SYSTEM SHALL** apply different model pricing based on operation:

| Operation | Default Model | Rationale |
|-----------|---------------|-----------|
| Extraction | Gemini 3 Pro | Complex document understanding |
| Injection | Gemini 2.5 Flash | Simple template operations |

**WHERE** the model assignment is configurable per operation

### FR-03: Multi-Audience Cost Views

**WHEN** presenting costs
**THE SYSTEM SHALL** support at least three granularity levels:

| Level | Audience | Shows |
|-------|----------|-------|
| Detailed | Technical/Internal | Token counts, per-component costs, API breakdown |
| Summary | Business/Sales | Cost per document, monthly totals, comparison |
| Executive | C-Level | ROI, savings vs manual, annual projections |

### FR-04: Three-Way Deployment Comparison

**WHEN** a user requests comparison
**THE SYSTEM SHALL** display side-by-side for all three deployment modes:

| Mode | Components Priced |
|------|-------------------|
| **Cloud** | GCP hosting + Gemini API (proxied) |
| **Hybrid** | Client hardware + Gemini API (proxied) |
| **Full On-Prem** | Client hardware + local LLM + electricity |

**WHERE** TCO includes:
- One-time costs: License, installation, hardware
- Recurring costs: API usage, electricity, support contracts
- Comparison timeframes: 1-year, 3-year, 5-year

### FR-04a: Local LLM Cost Modeling

**WHEN** calculating full on-prem costs
**THE SYSTEM SHALL** model:
- Hardware cost (GPU tier based on model requirements)
- Electricity cost (based on TDP and usage hours)
- Zero API costs (no per-document LLM fees)

**WHERE** supported local LLM options include:

| Model | VRAM Required | Quality Tier |
|-------|---------------|--------------|
| Qwen 3 4B | ~2.6 GB | Entry |
| Qwen 3 7B | ~4.9 GB | Standard |
| Gemma 3 4B | ~2.6 GB | Standard (multimodal) |
| Mistral Small 3 | ~14.5 GB | Professional |

### FR-04b: Hardware Requirement Calculator

**WHEN** a client selects full on-prem deployment
**THE SYSTEM SHALL** recommend hardware based on:
- Expected document volume
- Quality requirements (model size)
- Response time expectations

**WHERE** hardware tiers are:

| Tier | GPU | VRAM | Max Model | Est. Cost (USD) |
|------|-----|------|-----------|-----------------|
| Entry | RTX 4060 | 8 GB | Qwen 3 4B | ~$300 |
| Standard | RTX 4060 Ti 16GB | 16 GB | Qwen 3 7B | ~$450 |
| Professional | RTX 3090 | 24 GB | Mistral Small 3 | ~$700 |
| Enterprise | RTX 4090 | 24 GB | Mistral Small 3 (fast) | ~$1,800 |

### FR-05: Scenario Modeling

**WHEN** a user adjusts volume parameters
**THE SYSTEM SHALL** dynamically recalculate costs for:
- Small: 100 documents/month
- Medium: 1,000 documents/month
- Large: 10,000 documents/month
- Custom: User-defined volume

### FR-06: Price Configuration

**WHEN** API pricing changes
**THE SYSTEM SHALL** allow updates via configuration file without code changes

**WHERE** configuration includes:
- Per-token costs by model
- Hosting costs (CPU, memory, requests)
- Storage costs
- Effective date for each price version

---

## Non-Functional Requirements

### NFR-01: Accuracy

Cost estimates SHALL be within **±10%** of actual API bills for measured workloads.

### NFR-02: Maintainability

Pricing data SHALL be externalized in a structured format (JSON/YAML) that can be:
- Version-controlled
- Updated without deployment
- Audited for changes over time

### NFR-03: Performance

Dashboard SHALL render cost calculations in **<2 seconds** for typical scenarios.

### NFR-04: Accessibility

Dashboard SHALL be accessible via web browser without special software installation.

### NFR-05: Localization (Future)

Cost displays SHOULD support:
- USD as primary currency
- GTQ (Guatemalan Quetzal) as secondary (future)

---

## User Stories

### US-01: Internal Cost Understanding
**As a** MiSuper team member
**I want to** see exactly what each document costs to process
**So that** I can price our service sustainably

### US-02: Sales Tool
**As a** sales representative
**I want to** show a client their projected monthly cost
**So that** they can compare against their current process

### US-03: Cloud vs On-Prem Discussion
**As a** technical consultant
**I want to** compare cloud and on-premise options side-by-side
**So that** clients can make informed infrastructure decisions

### US-04: Volume Discount Planning
**As a** business owner
**I want to** understand how costs change at different volumes
**So that** I can plan tiered pricing offerings

### US-05: Price Change Resilience
**As a** operations manager
**I want to** quickly update the system when API prices change
**So that** our estimates remain accurate

### US-06: Full On-Prem Pitch
**As a** sales representative
**I want to** show a client the "zero recurring cost" option
**So that** security-conscious LatAm clients see a path to ownership

### US-07: Hardware Recommendation
**As a** technical consultant
**I want to** generate hardware specs based on client volume
**So that** clients can purchase appropriate equipment

### US-08: Local LLM Quality Comparison
**As a** technical lead
**I want to** compare local LLM quality vs Gemini for Spanish documents
**So that** we can honestly advise clients on trade-offs

---

## Acceptance Criteria Summary

| ID | Requirement | Acceptance Criteria |
|----|-------------|---------------------|
| FR-01 | Cost tracking | Logs captured for 100% of processed documents |
| FR-02 | Calculation engine | Matches manual calculation within ±5% |
| FR-03 | Multi-audience views | 3 distinct views implemented and tested |
| FR-04 | Three-way comparison | Cloud/Hybrid/Full On-Prem displayed side-by-side |
| FR-04a | Local LLM costs | Hardware + electricity modeled accurately |
| FR-04b | Hardware calculator | Recommendations match documented tiers |
| FR-05 | Scenario modeling | Volume slider updates costs in real-time |
| FR-06 | Price config | Prices updatable via config file only |
| NFR-01 | Accuracy | Validated against actual API invoice |
| NFR-02 | Maintainability | Config file is valid JSON/YAML with schema |
| NFR-03 | Performance | Load test confirms <2s render |
| NFR-04 | Accessibility | Works in Chrome, Firefox, Safari |

---

## Research Requirements

### RR-01: Spanish Language Quality Benchmarks

**BEFORE** recommending local LLMs for production
**THE TEAM SHALL** benchmark Spanish extraction quality:
- Test Qwen 3 7B, Gemma 3 4B, Llama 3.1 8B on sample LOI documents
- Compare extraction accuracy vs Gemini 3 Pro baseline
- Document quality gaps and acceptable use cases
- Determine minimum acceptable quality threshold

### RR-02: Hardware Validation

**BEFORE** publishing hardware recommendations
**THE TEAM SHALL** validate on reference hardware:
- Confirm VRAM requirements at Q4_K_M quantization
- Measure inference speed (tokens/second)
- Test with actual PDF extraction workloads
- Document thermal and power consumption
