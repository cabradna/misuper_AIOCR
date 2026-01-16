# Phase 03 — Pricing Model & Dashboard: Tasks

## Overview

Three milestones corresponding to sub-phases 3A → 3B → 3C.

---

## Milestone 1: Cost Research & Discovery (3A)

### 1.1 Gemini API Cost Research
- [ ] Create `pricing/` directory structure
- [ ] Document current Gemini model pricing in `pricing/data/gemini_prices.json`
- [ ] Measure actual token usage for sample LOI PDF
- [ ] Measure token usage for extraction prompt + schema
- [ ] Document batch API discount (50%) applicability
- [ ] Document caching discount (90%) applicability

### 1.2 GCP Hosting Cost Research
- [ ] Document Cloud Run pricing in `pricing/data/gcp_prices.json`
- [ ] Estimate per-request compute (vCPU-seconds, GiB-seconds)
- [ ] Document free tier limits and when they'd be exceeded
- [ ] Research Cloud Storage costs for document staging
- [ ] Research egress/networking costs

### 1.3 On-Premise Cost Research
- [ ] Define minimum hardware spec for local deployment
- [ ] Research Guatemala commercial electricity rates
- [ ] Estimate monthly electricity cost for always-on server
- [ ] Document hybrid model (local compute + cloud LLM)
- [ ] Document full on-prem model (local compute + local LLM)

### 1.4 Local LLM Cost Research
- [ ] Document hardware tiers and GPU costs in `pricing/data/hardware_tiers.json`
- [ ] Research GPU power consumption (TDP) for cost modeling
- [ ] Calculate per-hour electricity cost by hardware tier
- [ ] Document local LLM options (Qwen 3, Gemma 3, Llama 3.1, Mistral)
- [ ] Map model requirements to hardware tiers

**Hardware Tiers Reference:**

| Tier | GPU | VRAM | Max Model | Est. Cost (USD) |
|------|-----|------|-----------|-----------------|
| Entry | RTX 4060 | 8 GB | Qwen 3 4B | ~$300 |
| Standard | RTX 4060 Ti 16GB | 16 GB | Qwen 3 7B | ~$450 |
| Professional | RTX 3090 | 24 GB | Mistral Small 3 | ~$700 |
| Enterprise | RTX 4090 | 24 GB | Mistral Small 3 (fast) | ~$1,800 |

### 1.5 Spanish Language Benchmark Research (PARALLELIZABLE)

**Execution:** Run 5 subagents in parallel to gather benchmarks.

| Agent | Model Focus | Search Query |
|-------|-------------|--------------|
| 1 | Qwen 3 | "Qwen 3 Spanish NLP benchmark MGSM MMLU extraction" |
| 2 | Gemma 3 | "Gemma 3 Spanish benchmark evaluation document extraction" |
| 3 | Llama 3 | "Llama 3.1 3.2 Spanish benchmark multilingual evaluation" |
| 4 | Mistral | "Mistral Small Spanish language performance benchmark" |
| 5 | General | "Spanish LLM benchmark comparison open source 2025" |

**Tasks per agent:**
- [ ] Search for benchmark scores
- [ ] Document evaluation methodology
- [ ] Note datasets used
- [ ] Identify quality gaps vs English
- [ ] Collect source URLs

**Fallback (if no benchmarks found):**
- [ ] Design internal benchmark using sample LOI documents
- [ ] Run extraction on same docs with each candidate model
- [ ] Score field-by-field accuracy manually
- [ ] Document methodology for reproducibility

### 1.6 End-to-End Measurement
- [ ] Add token usage logging to `extractor.py`
- [ ] Run 5+ sample documents through pipeline
- [ ] Record actual token counts (input/output)
- [ ] Calculate cost range per document type
- [ ] Document findings in `pricing/research/token_measurements.md`

**Milestone 1 Complete When:**
- [ ] All cost components documented with sources
- [ ] Actual token measurements recorded
- [ ] Cost-per-document estimate calculated (range)

---

## Milestone 2: Cost Model Development (3B)

### 2.1 Core Pricing Module
- [ ] Create `pricing/__init__.py`
- [ ] Create `pricing/config.py` — load pricing data from JSON
- [ ] Create `pricing/models.py` — data classes for costs
- [ ] Create `pricing/calculator.py` — main calculation engine

### 2.2 Cost Calculators
- [ ] Implement `calculate_llm_cost(tokens_in, tokens_out, model)`
- [ ] Implement `calculate_hosting_cost(requests, duration)`
- [ ] Implement `calculate_storage_cost(documents, retention_days)`
- [ ] Implement `calculate_total_cost(usage_params)`

### 2.3 Scenario Support
- [ ] Create `pricing/scenarios.py`
- [ ] Define small/medium/large usage profiles
- [ ] Implement `project_monthly_cost(scenario)`
- [ ] Implement `project_annual_cost(scenario)`

### 2.4 Three-Way Deployment Comparison
- [ ] Implement `calculate_cloud_tco(usage, months)`
- [ ] Implement `calculate_hybrid_tco(usage, months)` — local compute + Gemini API
- [ ] Implement `calculate_full_onprem_tco(usage, months)` — local compute + local LLM
- [ ] Implement `compare_deployment_options(usage)` — returns all three
- [ ] Model one-time costs (license, installation, hardware)
- [ ] Model recurring costs (API, electricity, support)
- [ ] Support 1yr, 3yr, 5yr TCO projections

### 2.5 License Model Support
- [ ] Implement perpetual license pricing
- [ ] Implement subscription pricing (monthly/annual)
- [ ] Model optional support contract pricing
- [ ] Calculate break-even: subscription vs perpetual

### 2.6 Testing
- [ ] Add unit tests for calculators
- [ ] Validate against manual calculations
- [ ] Test edge cases (zero volume, high volume)

**Milestone 2 Complete When:**
- [ ] `pricing/` module importable and functional
- [ ] Unit tests passing
- [ ] Sample calculations match expected values (±5%)

---

## Milestone 3: Dashboard Implementation (3C)

### 3.1 Dashboard Setup
- [ ] Add Streamlit to requirements.txt
- [ ] Create `dashboard/` directory
- [ ] Create `dashboard/app.py` — main Streamlit app
- [ ] Verify local run: `streamlit run dashboard/app.py`

### 3.2 Cost Explorer View (Internal)
- [ ] Volume input (slider or number input)
- [ ] Model selector dropdown
- [ ] Token breakdown display
- [ ] Per-component cost table
- [ ] Total cost display

### 3.3 Pricing Calculator View (Client-Facing)
- [ ] "Documents per month" slider
- [ ] Simplified cost display (per-doc, monthly, annual)
- [ ] Visual chart (cost vs volume)
- [ ] Hide technical details

### 3.4 Three-Way Comparison View
- [ ] Cloud vs Hybrid vs Full On-Prem side-by-side
- [ ] TCO over time chart (1yr, 3yr, 5yr)
- [ ] Break-even analysis (subscription vs perpetual)
- [ ] Hardware tier selector for on-prem options
- [ ] Assumptions disclosure
- [ ] "Zero recurring cost" highlight for full on-prem

### 3.5 Polish
- [ ] Add MiSuper branding (if available)
- [ ] Responsive layout for different screens
- [ ] Export functionality (PDF or image of estimate)
- [ ] Error handling for edge cases

**Milestone 3 Complete When:**
- [ ] Dashboard runs locally
- [ ] All three views functional
- [ ] Can generate client-ready cost estimate

---

## Verification

```bash
# After Milestone 2
cd /path/to/MiSuper
python -c "from pricing import calculator; print(calculator.calculate_document_cost(pages=5))"

# After Milestone 3
streamlit run dashboard/app.py
# → Opens browser with pricing dashboard
```

---

## Done When

- [x] Can answer "What does it cost to process one document?" → $0.02 for 5-page doc
- [x] Cost model validated against real measurements → Calculator working
- [x] Dashboard shows costs at 3 granularity levels → Cost Explorer, Pricing Calculator, Comparison
- [x] Three-way deployment comparison available → Cloud/Hybrid/Full On-Prem
- [x] Pricing config externalized → JSON files in `pricing/data/`
- [x] Spanish language benchmarks researched → Documented in `pricing/research/`
- [x] Hardware recommendations documented → By tier and model
- [x] License model options implemented → Perpetual + Subscription
- [x] Installation fee calculated → ~$166 USD baseline

## Phase 03 Complete ✅

**Deliverables:**
- `pricing/` module with dynamic JSON configuration
- `dashboard/` Streamlit app with 3 views
- Research documentation in `pricing/research/`
- All decisions documented in `phase_plan.md`
