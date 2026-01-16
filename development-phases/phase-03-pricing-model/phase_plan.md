# Phase 03 — Pricing Model & Dashboard: Phase Plan

## Strategic Context

MiSuper's target market (Guatemala, broader LatAm) has specific concerns around **cloud vs on-premise cost transparency**. This phase builds the foundation to:

1. **Understand our own costs** at maximum granularity
2. **Model costs** for different usage scenarios
3. **Present costs** to diverse audiences (technical buyers vs executives)

This is an **investigation-heavy phase** that will inform subsequent implementation decisions.

---

## Phase Structure

This phase has three distinct sub-phases:

| Sub-Phase | Focus | Output |
|-----------|-------|--------|
| **3A** | Cost Research & Discovery | Cost component inventory, pricing formulas |
| **3B** | Cost Model Development | Python module for cost calculations |
| **3C** | Dashboard Implementation | Interactive pricing tool |

---

## Sub-Phase 3A: Cost Research & Discovery

### Investigation 1: Gemini API Costs

**What we need to know:**
- Token costs per model (Gemini 3 Pro, 2.5 Pro, Flash variants)
- How PDF pages translate to tokens (multimodal billing)
- Context window pricing tiers (≤200K vs >200K tokens)
- Batch API discounts (50% off for async)
- Caching discounts (90% off for cached prompts)

**Research tasks:**
- [ ] Document exact per-million-token costs for each model we might use
- [ ] Measure actual token consumption for sample PDFs (run experiments)
- [ ] Calculate cost-per-page estimates for typical LOI documents
- [ ] Document prompt token usage for our extraction schema

**Preliminary findings (from research):**
| Model | Input (per 1M) | Output (per 1M) | Notes |
|-------|----------------|-----------------|-------|
| Gemini 3 Pro Preview | $2.00 | $12.00 | Current; ≤200K context |
| Gemini 2.5 Pro | $1.25 | $10.00 | Stable |
| Gemini 2.5 Flash | $0.30 | $2.50 | Cost-optimized |
| Flash-Lite | $0.10 | $0.40 | Minimal quality |

**PDF token estimation:** ~1,290 tokens per 1024×1024 image (1 page ≈ 1 image)

---

### Investigation 2: GCP Hosting Costs

**What we need to know:**
- Cloud Run pricing (vCPU-seconds, GiB-seconds, requests)
- Cloud Storage costs for document staging
- Networking/egress costs
- Artifact Registry (container storage)
- Optional: Cloud SQL if we add persistence

**Research tasks:**
- [ ] Map our API to Cloud Run resource requirements
- [ ] Estimate per-request compute cost (cold start vs warm)
- [ ] Document free tier limits (180K vCPU-sec, 360K GiB-sec, 2M requests/month)
- [ ] Model monthly hosting cost at different volume tiers

**Preliminary findings:**
- Cloud Run charges: ~$0.00002400/vCPU-second, ~$0.00000250/GiB-second
- Request fee: $0.40 per million requests (after free tier)
- Free tier can handle ~50 hours of compute/month

---

### Investigation 3: On-Premise Cost Comparison

**What we need to know:**
- Minimum hardware requirements to run locally
- Electricity costs in Guatemala
- IT staffing overhead
- Software licensing (if any)
- Network infrastructure

**Research tasks:**
- [ ] Define minimum viable on-prem hardware spec
- [ ] Research Guatemala electricity rates (commercial)
- [ ] Estimate total cost of ownership (TCO) over 1-3 years
- [ ] Create cloud vs on-prem comparison framework

**Key insight:** On-prem has TWO options now:
1. **Hybrid**: Local compute + cloud LLM (Gemini API)
2. **Full on-prem**: Local compute + local LLM (Qwen, Gemma, etc.)

---

### Investigation 4: Local LLM Options (NEW)

**Strategic context:** LatAm clients perceive on-prem as "no recurring costs." Full on-prem with local LLMs makes this possible (after hardware investment).

**Candidate models** (from `small_models.md`):

| Model | Params | VRAM (Q4) | Spanish Support | Notes |
|-------|--------|-----------|-----------------|-------|
| Qwen 3 0.6B | 0.6B | ~0.5 GB | 119 languages | Ultra-lightweight |
| Qwen 3 1.7B | 1.7B | ~1.2 GB | 119 languages | Best <2B generalist |
| Gemma 3 4B | 4.0B | ~2.6 GB | 140+ languages | Multimodal, sees images |
| Qwen 3 7B | 7.6B | ~4.9 GB | 119 languages | Best 7B overall |
| Llama 3.1 8B | 8.0B | ~5.1 GB | Multilingual | Widely supported |
| Mistral Small 3 | 24B | ~14.5 GB | Good | Beats Llama 3.3 70B |

**Research tasks:**
- [ ] Benchmark Spanish extraction quality for top 3 candidates
- [ ] Compare Qwen 3 7B vs Gemini 3 Pro on sample LOI documents
- [ ] Document quality/cost trade-off for local vs cloud LLM
- [ ] Test Gemma 3 4B multimodal PDF handling

**Hardware tiers for local LLM:**

| Tier | GPU | VRAM | Max Model | Est. Hardware Cost |
|------|-----|------|-----------|-------------------|
| Entry | RTX 4060 | 8 GB | Qwen 3 4B | ~$300 USD |
| Standard | RTX 4060 Ti | 16 GB | Qwen 3 7B, Llama 8B | ~$450 USD |
| Professional | RTX 3090 (used) | 24 GB | Mistral Small 3 | ~$700 USD |
| Enterprise | RTX 4090 | 24 GB | Mistral Small 3 (fast) | ~$1,800 USD |

**Critical research: Spanish language performance**
- [ ] Find or create Spanish extraction benchmarks
- [ ] Test Qwen 3 (119 lang) vs Gemma 3 (140+ lang) on Spanish docs
- [ ] Document any quality gaps vs Gemini for Spanish

---

### Investigation 4a: Spanish Language Benchmark Research (Parallelizable)

**Context:** LatAm market requires confidence in Spanish language quality. Must research existing benchmarks before committing to local LLM recommendations.

**Preliminary research findings:**
- **Qwen 3:** Supports 119 languages including Spanish. Qwen3-MT translation model was human-evaluated on Spanish with high acceptance rates. No extraction-specific Spanish benchmarks found.
- **Gemma 3:** Supports 140+ languages. Described as "superb at Italian and Spanish" for translation. Official benchmarks used English-only prompts.
- **Gap:** No publicly available Spanish document extraction benchmarks for these models.

**Research approach:** Use parallel subagents to search for benchmarks across models simultaneously.

#### Subagent Tasks (Can Run in Parallel)

| Agent | Search Target | Query Focus |
|-------|---------------|-------------|
| Agent 1 | Qwen 3 Spanish | "Qwen 3 Spanish NLP benchmark MGSM MMLU extraction" |
| Agent 2 | Gemma 3 Spanish | "Gemma 3 Spanish benchmark evaluation document extraction" |
| Agent 3 | Llama 3 Spanish | "Llama 3.1 3.2 Spanish benchmark multilingual evaluation" |
| Agent 4 | Mistral Spanish | "Mistral Small Spanish language performance benchmark" |
| Agent 5 | General Spanish LLM | "Spanish LLM benchmark comparison open source 2025" |

**Expected outputs per agent:**
1. Benchmark scores (if found)
2. Evaluation methodology
3. Datasets used
4. Any noted quality gaps
5. Source URLs for verification

**Fallback if no benchmarks found:**
- Create internal benchmark using sample LOI documents
- Run extraction task on same docs with each model
- Score accuracy manually (field-by-field comparison)
- Document methodology for reproducibility

**References from preliminary research:**
- [Qwen 3 Technical Report](https://arxiv.org/abs/2505.09388) — 119 languages, multilingual training
- [Qwen-MT Translation Evaluation](https://qwenlm.github.io/blog/qwen-mt/) — Spanish in top 10 evaluated languages
- [Gemma 3 Translation Performance](https://nuenki.app/blog/is_gemma3_any_good) — "superb at Spanish"
- [Gemma 3 Model Card](https://ai.google.dev/gemma/docs/core/model_card_3) — 140+ language support

---

### Investigation 5: End-to-End Cost Per Document

**Goal:** Calculate the **true cost** of processing one document through the full pipeline.

**Cost components to measure:**
1. **Ingestion** — Uploading PDF to system
2. **Extraction** — Gemini API call (input tokens: PDF + schema + prompt)
3. **Output** — Gemini response (output tokens: structured JSON)
4. **Injection** — Template processing (local compute, negligible)
5. **Storage** — Document retention (if any)
6. **Hosting** — Per-request compute overhead

**Research tasks:**
- [ ] Instrument the POC to log token usage per request
- [ ] Run 10+ sample documents and measure actual costs
- [ ] Calculate cost range (min/avg/max) per document
- [ ] Identify cost optimization opportunities

---

## Sub-Phase 3B: Cost Model Development

**Depends on:** 3A completion

### Deliverables

1. **`pricing/cost_model.py`** — Core calculation engine
   - Functions for each cost component
   - Aggregation by different granularities
   - Support for multiple pricing tiers/scenarios

2. **`pricing/scenarios.py`** — Pre-built usage scenarios
   - Small business: 100 docs/month
   - Medium: 1,000 docs/month
   - Enterprise: 10,000+ docs/month

3. **`pricing/config.py`** — Externalized pricing data
   - Easy to update when Google changes prices
   - Version-controlled pricing history

---

## Sub-Phase 3C: Dashboard Implementation

**Depends on:** 3B completion

### Framework Decision

**Options researched:**

| Framework | Pros | Cons | Best For |
|-----------|------|------|----------|
| **Streamlit** | Fast to build, Python-native, great for prototypes | Scales poorly, limited customization | Quick demos, internal tools |
| **Dash (Plotly)** | Production-ready, flexible, handles scale | Steeper learning curve, more boilerplate | Enterprise dashboards |
| **React** | Maximum flexibility, best UX | Requires JS, separate frontend | Customer-facing products |
| **Gradio** | Dead simple, ML-focused | Very limited styling | ML demos |
| **Reflex** | Python → React compilation | Newer, smaller community | Hybrid approach |

**Recommendation:** Start with **Streamlit** for rapid iteration, plan migration path to **Dash** or **React** if needed for production.

### Dashboard Views (Draft)

**View 1: Cost Explorer (Internal/Technical)**
- Granular token breakdowns
- Per-component cost attribution
- Historical cost tracking

**View 2: Pricing Calculator (Client-Facing)**
- "How many documents per month?" slider
- Cloud vs On-Prem comparison
- Total monthly cost estimate

**View 3: ROI Calculator (Executive)**
- Current manual process cost
- MiSuper cost at volume
- Savings projection

---

## Decisions Made

### Model Strategy: Operation-Based Model Selection
**Decision:** Use different models based on operation complexity:

| Operation | Model | Rationale |
|-----------|-------|-----------|
| **Extraction** (complex) | Gemini 3 Pro | Best quality for nuanced document understanding |
| **Injection** (simple) | Gemini 2.5 Flash | Cost-efficient for template filling |

**Implication:** Architecture must support model swapping per operation. Cost model must calculate blended costs.

### On-Premise Deployment: YES
**Decision:** We will offer on-prem deployment option.

**Three deployment modes:**

| Mode | Compute | LLM | Recurring Costs | Best For |
|------|---------|-----|-----------------|----------|
| **Cloud** | GCP | Gemini API | Per-document | Quick start, low volume |
| **Hybrid** | Client server | Gemini API (proxied) | Per-document (LLM only) | Data sovereignty + quality |
| **Full On-Prem** | Client server | Local (Qwen/Gemma) | Electricity only | No recurring, max control |

**Requires careful planning for:**
- Hardware requirements specification per deployment mode
- Deployment packaging (Docker + Ollama for local LLM)
- Support/maintenance model (paid contracts + self-service docs)
- Licensing structure
- Installation services (one-time fee)

### LLM Provider Strategy: Proxy/Resell
**Decision:** We proxy/resell Gemini API rather than clients getting their own keys.

**Rationale:**
- Clients stay dependent on us (we manage complexity)
- Simpler onboarding (no Google Cloud account needed)
- We control the experience end-to-end
- Enables value-added markup

**Research validation:** This aligns with "Value-Added Reseller" (VAR) model. Key is delivering real value beyond just API passthrough — orchestration, support, domain expertise.

**Architecture implication:**
- Cloud/Hybrid: All LLM calls route through our proxy
- Full On-Prem: Client runs local LLM, no proxy needed
- Model must support both paths

### Support Model: Dual-Track
**Decision:** Offer both self-service docs AND paid contracts.

| Track | What's Included | Best For |
|-------|-----------------|----------|
| **Self-Service** | Docs, community forum, email support | Starter/Professional tiers |
| **Paid Contract** | SLA, priority support, on-site if needed | Enterprise, on-prem |

**Rationale:** Self-service docs reduce support burden. Paid contracts are profit center for enterprise.

### Tiered Pricing: YES
**Decision:** We should build tiered pricing into the model.

**Likely tiers:**
- Starter (low volume, cloud-only)
- Professional (medium volume, cloud or hybrid)
- Enterprise (high volume, on-prem option, SLA)

### On-Prem Pricing Psychology (LatAm)
**Key insight:** Latin American clients prefer on-prem for two reasons:
1. **Security** — Data stays on their network
2. **No recurring costs** — Perception of "buy once, own forever"

**Pricing strategy to match psychology:**

| Component | Pricing Model | LatAm Appeal |
|-----------|---------------|--------------|
| Software license | One-time fee | "I own it" |
| Installation | One-time fee | Clear scope |
| Hardware | Client purchases | Their asset |
| Support contract | Annual (optional) | They choose |
| LLM costs (if hybrid) | Per-document | Transparent |

**Simpler = more likely to buy.** Present as:
> "One-time license: $X. Installation: $Y. You own it. Optional support available."

**For full on-prem (local LLM):**
> "After setup, your only cost is electricity."

### Hardware Responsibility: Client-Owned
**Decision:** We focus on software/installation. Client owns hardware.

**What we provide:**
- Hardware specifications (GPU, RAM, storage requirements)
- Recommended configurations by volume tier
- Installation services (one-time fee)

**What client provides:**
- Server hardware (per our specs)
- Network infrastructure
- Physical hosting (rack, power, cooling)

**Rationale:** Keep our scope focused. We sell orchestration layer + installation expertise, not hardware reselling.

### Installation Fee
**Calculation basis:** 16 hours labor × 2 technicians × 1.5× Guatemala minimum wage

| Component | Value |
|-----------|-------|
| Guatemala min wage 2026 | Q4,252/month (~$552 USD) |
| Hourly rate | $3.45/hour |
| At 1.5× multiplier | $5.18/hour |
| Total labor (16h × 2 people) | **~$166 USD** |

**Note:** This covers basic installation. Complex deployments or training may warrant additional fees.

---

### License Model Decision Framework

**Research summary:** Three main models, each suited to different scenarios.

#### Option A: Perpetual License (One-Time Fee)

| Pros | Cons |
|------|------|
| Client "owns" it — matches LatAm psychology | Higher upfront cost |
| No recurring fees after purchase | Updates require separate maintenance fee (~25%/year) |
| CapEx budgeting (easier for enterprises) | Less predictable revenue for us |
| Works for air-gapped/security environments | |

**Best for:**
- Large enterprises with CapEx budgets
- Security-sensitive clients (no internet dependency)
- Clients who distrust recurring obligations
- **Full on-prem deployments** (local LLM, no cloud dependency)

#### Option B: Subscription License (Annual/Monthly)

| Pros | Cons |
|------|------|
| Lower barrier to entry | Recurring cost — LatAm may resist |
| Includes updates automatically | Client loses access if they stop paying |
| Predictable recurring revenue for us | Perceived as "renting" |
| OpEx budgeting (easier for SMBs) | |

**Best for:**
- SMBs and startups with limited upfront capital
- Clients who want latest features automatically
- **Cloud and Hybrid deployments** (already have recurring API costs)
- Clients in fast-evolving industries

#### Option C: Per-Seat License (Named Users)

| Pros | Cons |
|------|------|
| Scales with team size | Doesn't fit if few users process many docs |
| Simple to understand | May feel expensive for large teams |
| Fair for collaboration tools | Our tool is more "per-document" than "per-user" |

**Best for:**
- Collaboration-heavy tools (not our primary use case)
- When value scales with number of users

---

### Recommended License Strategy for MiSuper

**Given LatAm market psychology and our product nature:**

| Deployment | Recommended Model | Rationale |
|------------|-------------------|-----------|
| **Cloud** | Subscription (pay-as-you-go) | Already paying per-document for API; subscription fits |
| **Hybrid** | Subscription OR Perpetual | Client choice; both work |
| **Full On-Prem** | **Perpetual License** | Matches "buy once, own forever" expectation |

**Hybrid approach:**
- Offer perpetual for on-prem with optional annual support contract
- Offer subscription for cloud with volume discounts
- Let client choose based on their budget style (CapEx vs OpEx)

**Pricing structure example:**

| Component | Cloud | Hybrid | Full On-Prem |
|-----------|-------|--------|--------------|
| License | Included in subscription | Subscription OR perpetual | Perpetual (one-time) |
| Per-document fee | Yes (API costs passed through) | Yes (API costs) | No |
| Installation | N/A | ~$166 | ~$166 |
| Support contract | Included | Optional annual | Optional annual |

---

### Document Retention Policy
**Decision:** Modular, client-configurable retention.

**Defaults:**
- Source PDFs: **Not retained** (stateless processing)
- Templates: **Retained** (reusable for injection)
- Extracted JSON: **Not retained** by default
- Processing metadata: **Retained** (logs, token counts, timestamps)

**Retention as add-on:**
- Retention is optional, sold as module
- Clients who need audit trails can enable
- Recoverability (backup/restore) is separate add-on

**Compliance stance:** Always document retention policies. Assume audit requirements for all deployments.

**Rationale:** This extract→inject pattern will serve multiple clients with different needs. Keep base offering lean, let clients pay for what they need.

### Multi-Tenant vs Single-Tenant Strategy
**Decision:** Multi-tenant as default for cloud; single-tenant as premium/on-prem option.

**Cost analysis (10 clients):**

| Metric | Multi-Tenant | Single-Tenant | Savings |
|--------|--------------|---------------|---------|
| Monthly infrastructure | $55-100 | $470-950 | **80-88%** |
| Per-client cost | $5.50-10 | $47-95 | **80-88%** |
| DevOps hours/month | 2 | 20+ | **90%** |

**Architecture decision:**

| Deployment | Tenancy | Rationale |
|------------|---------|-----------|
| Cloud (Starter) | Multi-tenant | Cost-efficient, scales |
| Cloud (Professional) | Multi-tenant | Same infra, better support |
| Cloud (Enterprise) | Single-tenant | Premium, isolated |
| Hybrid | Single-tenant | Client hardware = inherently isolated |
| Full On-Prem | Single-tenant | Client owns everything |

**Security approach for multi-tenant:**
- Row-level security (tenant_id on every row)
- Encryption at rest and in transit
- Audit logging per tenant
- Rate limiting per tenant
- SOC 2 / ISO 27001 certification target

**Reference:** See `pricing/research/multi_vs_single_tenant.md` for full analysis.

---

### Competitor Analysis Summary
**Finding:** No dedicated IDP solution exists in Guatemala or broader LatAm. Market served by global players.

**LatAm IDP market:**
- Market share: 2% of global (~$160M)
- Growth rate: **23% YoY** (fastest region)
- Drivers: Digital banking, fintech, public sector modernization

**Competitor pricing benchmarks:**

| Vendor | Per-Page | Monthly | Target |
|--------|----------|---------|--------|
| Docsumo | $0.00015 | $500+ | Mid-market |
| Nanonets | $0.30 | Free tier | SMB |
| ABBYY | $0.02-0.05 | $169+ | Enterprise |
| Rossum | Bundled | $1,500+ | Financial |

**MiSuper positioning:**
- Undercut mid-market at $0.10-0.15/doc
- Unique perpetual on-prem offering (no competitor)
- Spanish-first optimization
- Guatemala-appropriate pricing

**Reference:** See `pricing/research/competitor_analysis.md` for full analysis.

---

### Spanish Language Research Summary
**Finding:** All candidate models support Spanish, but no extraction-specific benchmarks exist.

| Model | Spanish Support | Quality Assessment |
|-------|-----------------|-------------------|
| Qwen 3 7B | 119 languages | Very Good |
| Gemma 3 4B | 140+ languages | Very Good + Multimodal |
| Llama 3.1 8B | 8 languages (incl. Spanish) | Good |
| Mistral Small 3 | 40+ languages | Excellent |

**Recommended defaults by tier:**

| Tier | Model | Rationale |
|------|-------|-----------|
| Entry | Gemma 3 4B | Multimodal, can read PDFs directly |
| Standard | Qwen 3 7B | Best 7B overall |
| Professional | Mistral Small 3 | Highest quality |

**Next step:** Create internal benchmark with sample LOI documents.

**Reference:** See `pricing/research/spanish_benchmarks.md` for full analysis.

---

### Concrete Pricing Decision

**Cloud Tiers (Multi-Tenant):**

| Tier | Monthly | Per-Doc | Includes |
|------|---------|---------|----------|
| Starter | $29 | $0.15 | 200 docs, email support |
| Professional | $99 | $0.10 | 1000 docs, priority support |
| Enterprise | $499+ | $0.05 | Dedicated instance, SLA |

**On-Prem (Perpetual License):**

| Component | Price | Notes |
|-----------|-------|-------|
| Software License | $2,500-5,000 | One-time; includes 1yr updates |
| Installation | ~$166 | 16h × 2 × 1.5× Guatemala min wage |
| Annual Support | 20% of license | Optional; updates + priority |

---

## Open Questions

Resolved:
- ✅ Multi-tenant vs single-tenant → Multi-tenant default, single-tenant premium
- ✅ License model → Subscription for cloud, perpetual for on-prem
- ✅ Competitor landscape → No local LatAm competitors; global players only

Still need resolution:
1. **Exact perpetual license price point?** ($2,500 vs $3,500 vs $5,000)
2. **Enterprise single-tenant cloud pricing?** (Premium multiplier)
3. **Annual support contract specifics?** (SLA terms, response times)

---

## Success Criteria

Phase 03 is complete when:

- [ ] We can answer "What does it cost to process one document?" with confidence
- [ ] We have a working cost model with ≤5% estimation error
- [ ] We have a dashboard prototype showing costs at multiple granularities
- [ ] We can generate a client-ready cost comparison (cloud vs on-prem)

---

## Timeline Dependencies

```
3A (Research)     ████████░░░░░░░░  ← Can start immediately
3B (Cost Model)   ░░░░░░░░████████  ← Needs 3A findings
3C (Dashboard)    ░░░░░░░░░░░░████  ← Needs 3B module
```

**Parallelizable:** Some 3B work can start once Investigation 1 (Gemini costs) is complete.

---

## References

- [Gemini API Pricing (Official)](https://ai.google.dev/gemini-api/docs/pricing)
- [Cloud Run Pricing](https://cloud.google.com/run/pricing)
- [GCP Pricing Calculator](https://cloud.google.com/products/calculator)
- [Streamlit vs Dash Comparison](https://docs.kanaries.net/topics/Streamlit/streamlit-vs-dash)
- [Gemini 3 API Cost Guide](https://apidog.com/blog/gemini-3-0-api-cost/)
