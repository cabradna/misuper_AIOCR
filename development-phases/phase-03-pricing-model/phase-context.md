# Phase 03 — Pricing Model & Dashboard: Context

## Why This Phase Exists

MiSuper has a working POC (Phases 01-02). The next barrier to commercialization is **pricing clarity**:

1. **We** need to understand our cost structure to price sustainably
2. **Clients** (Guatemala/LatAm) need transparency to trust cloud solutions
3. **Sales** needs tools to demonstrate value vs manual processes

## Target Market Considerations

### Guatemala / Latin America Context

- **Cloud skepticism**: Many enterprises prefer on-premise due to perceived control
- **Cost sensitivity**: Must justify every dollar with clear ROI
- **Comparison shopping**: Clients will compare against manual labor costs
- **Regulatory concerns**: Some industries have data residency requirements

### What Clients Will Ask

1. "How much per document?"
2. "What if we process 500 documents a month?"
3. "Is cloud cheaper than doing this ourselves?"
4. "Where is our data stored?"
5. "What happens if Google raises prices?"

This phase equips us to answer all of these confidently.

---

## Key Decisions

### Model Strategy
- **Extraction** (complex) → Gemini 3 Pro (best quality)
- **Injection** (simple) → Gemini 2.5 Flash (cost-efficient)
- Architecture must support swappable models per operation

### Deployment Options (Three Modes)

| Mode | Compute | LLM | Recurring Costs | Target Client |
|------|---------|-----|-----------------|---------------|
| **Cloud** | GCP (managed) | Gemini API | Per-document | Quick start, SMB |
| **Hybrid** | Client server | Gemini API (proxied) | LLM calls only | Data sovereignty |
| **Full On-Prem** | Client server | Local (Qwen/Gemma) | Electricity | Zero recurring |

### LLM Provider Strategy
- **Proxy/Resell**: We proxy Gemini API, clients don't need Google accounts
- **Local LLM option**: Full on-prem uses Qwen 3, Gemma 3, or similar
- **Value-add**: We manage complexity; clients depend on us for expertise

### Hardware Model
- We specify requirements; client purchases hardware
- We provide installation services (one-time fee)
- Focus on software/orchestration, not hardware reselling

### Pricing Tiers
- Starter / Professional / Enterprise structure planned
- Tiers affect both pricing and feature access

### Document Retention
- **Default:** Stateless — source PDFs not retained, only templates
- **Modular:** Retention and recoverability are add-on modules
- **Compliance:** Always document policies; assume audit requirements

### Modular Pricing Philosophy
Base offering is lean. Clients pay for what they need:
- Base: Extract + Inject (stateless)
- Add-on: Document retention
- Add-on: Recoverability/backups
- Add-on: Priority support
- Add-on: On-prem deployment

---

## Constraints

### Technical Constraints
- Cloud/Hybrid modes use Gemini API (proxied through us)
- Full on-prem mode uses local LLMs (Qwen 3, Gemma 3, etc.)
- PDF processing: Gemini multimodal OR Gemma 3 4B (multimodal)
- Must work with existing POC architecture
- Must support model swapping per operation type
- Must support LLM provider swapping (Gemini ↔ local)

### Business Constraints
- Pricing must be competitive with manual processing costs
- Must support multiple pricing presentations (per-doc, monthly, annual)
- Should allow for margin/markup configuration

### Market Constraints
- Guatemala electricity: ~$0.15-0.20 USD/kWh (commercial rates)
- Minimum wage context: ~$400 USD/month (affects "manual alternative" calculation)
- Internet reliability varies (affects cloud vs on-prem discussion)

---

## Scope

### In Scope
- Gemini API cost modeling
- Local LLM cost modeling (hardware + electricity)
- GCP hosting cost modeling
- Three-way deployment comparison (cloud/hybrid/full on-prem)
- Dashboard for cost visualization
- Internal cost tracking instrumentation
- Hardware requirement specifications
- Spanish language quality research for local LLMs

### Out of Scope (This Phase)
- Actual pricing page for website
- Billing/invoicing system
- Usage metering in production
- Client-specific custom pricing deals

---

## Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Gemini pricing changes | Cost model becomes inaccurate | Externalize prices in config, monitor for changes |
| Underestimating costs | Unsustainable pricing | Add margin buffer, validate with real usage |
| Overcomplicating dashboard | Delays delivery | Start with Streamlit MVP, iterate |
| Local LLM Spanish quality | Poor extraction for LatAm clients | Benchmark before committing; keep Gemini as fallback |
| Hardware spec misalignment | Client frustration | Clear specs, validate on reference hardware |
| Three deployment modes = 3x complexity | Maintenance burden | Modular architecture, shared core |

---

## Success Criteria

1. **Internal confidence**: Team can quote costs without hesitation
2. **Client tool**: Dashboard exists for sales conversations
3. **Documentation**: Cost breakdown is documented and version-controlled
4. **Validation**: Estimates validated against actual API bills

---

## Dependencies

- **Phase 01-02**: POC must be working to instrument and measure
- **Gemini API access**: Need active API key for token measurement
- **GCP project**: Need access to view actual billing data (if available)

---

## Stakeholders

| Stakeholder | Interest | Needs |
|-------------|----------|-------|
| Sales | Close deals | Simple, compelling cost story |
| Technical | Accurate estimates | Granular, validated numbers |
| Finance | Sustainable margins | True cost + markup visibility |
| Clients | Trust & transparency | Clear, honest comparison |
