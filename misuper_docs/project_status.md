# MiSuper Project Status

> **Last Updated**: 2025-12-29

---

## RIGHT NOW

**Next Milestone**: Internal team demo (next week)

### Top Priorities

1. ~~**Implement Phase 02 Demo API**~~ DONE - API running at `poc/api.py`

2. **Cost Model Documentation** - Managers specifically requested this. Must distinguish fixed vs usage-based costs clearly. Consider creating a visual flyer/graphic.

3. **Demo Prep** - After API is working, prepare sample inputs/outputs for live demo.

### Key Decisions Needed

- [ ] What's the expected document volume? (affects cost projections)
- [ ] Are there data residency requirements? (on-prem vs cloud)
- [ ] What output formats beyond .txt? (DOCX, PDF, Excel?)

---

## WHAT WORKS TODAY

| Component | Status | Notes |
|-----------|--------|-------|
| PDF Extraction | Working | Gemini reads PDF directly (multimodal) |
| Schema-Driven | Working | JSON Schema defines what to extract |
| Template Injection | Working | Template with `{{placeholders}}` |
| CLI | Working | `python poc/main.py` runs full pipeline |
| **API** | **Working** | FastAPI at `poc/api.py` |

**API Endpoints**:
- `GET /health` - Health check
- `POST /extract` - PDF + schema → JSON
- `POST /inject` - JSON + template → document

**To run API**:
```bash
cd poc
source venv/bin/activate
uvicorn api:app --reload --port 8000
# Docs at http://localhost:8000/docs
```

---

## COST MODEL (TO COMPLETE)

This is the #1 priority before the demo.

### Framework

```
FIXED COSTS (monthly, regardless of usage)
├── Cloud hosting: $___/month
├── Storage: $___/month
└── Subscriptions: $___/month

VARIABLE COSTS (scales with documents processed)
├── LLM API: $___/document
└── Processing: $___/document
```

### Deployment Comparison

| Option | Fixed | Variable | Data Location |
|--------|-------|----------|---------------|
| Cloud (GCP) | Low | Higher per-call | Off-premises |
| On-Premise | High (servers) | Lower per-call | On-premises |
| Hybrid | Medium | Medium | Mixed |

### Token Usage (TODO: Measure)

- Average PDF → ??? input tokens
- Extraction output → ??? output tokens
- Cost per document → $?.??

---

## ROADMAP

### Immediate (This Week)
- [ ] Complete cost model with real numbers
- [ ] Measure actual token usage per document
- [ ] Create cost breakdown visual/flyer
- [ ] Polish demo flow

### Short-Term (Post-Demo)
- [ ] Streamlit UI prototype
  - Schema definition interface
  - PDF upload
  - Extraction review/edit
- [ ] DOCX output (not just .txt)

### Long-Term (Platform Vision)
- User-defined schemas for any document type
- No code changes needed per document type
- Full UI-driven workflow (like "UI Pad" reference)

---

## REFERENCE

### Quick Commands
```bash
cd poc
python main.py                 # Full pipeline
python main.py --extract-only  # Just extraction
python main.py --inject-only   # Just injection
```

### Key Files
- `poc/extractor.py` - PDF → JSON via Gemini
- `poc/injector.py` - Template filling
- `poc/schemas/minuta_schema.json` - 54-field extraction schema
- `poc/templates/minuta_template.yaml` - Output template

### Technical Stack
- **LLM**: Google Gemini (`gemini-3-pro-preview`)
- **SDK**: `google-genai`
- **Input**: PDF (native multimodal, not markdown conversion)
- **Schema**: JSON Schema standard

### Known Gaps
- No tests
- No .docx output (only .txt)
- No API rate limit handling
- Minimal logging

---

## CHANGELOG (Most Recent First)

### 2025-12-29
**Phase 02 Implementation Complete**
- Created `poc/api.py` (~150 lines)
- Added `extract_from_pdf_with_schema()` to extractor.py
- Added `inject_values_from_content()` to injector.py
- Server starts cleanly: `cd poc && uvicorn api:app --reload`
- Endpoints: `GET /health`, `POST /extract`, `POST /inject`
- OpenAPI docs at `/docs`

**Phase 02 Planning Complete (Simplified)**
- Created `development_phases/phase-02-demo-api/`
- Minimal API: 3 endpoints (`/extract`, `/inject`, `/health`)
- One new file: `poc/api.py` (~100 lines)
- No restructuring - wrap existing code
- No defaults - schema and template required in every request (explicit > implicit)
- Removed over-engineering: no SSE, no job manager, no schema store

**Status review and documentation**
- Analyzed codebase to understand current pipeline state
- Confirmed: pipeline works with **PDF directly** (not markdown) - Gemini multimodal reads PDF natively
- Created this project status document
- Identified cost model as top priority per manager feedback
- Noted UI Pad as competitive reference
- Decided Streamlit for UI prototype (not Pygame)

### 2025-12-18 (approx)
**Phase 01 POC Implementation**
- Built extraction pipeline (`poc/extractor.py`)
- Built injection pipeline (`poc/injector.py`)
- Created 54-field JSON Schema for minuta documents
- Created YAML template with placeholders
- CLI orchestration working

### Project Start
- Received sample documents: `LOI LT MASAGUA.pdf`, `Minuta prueba IA.docx`
- Established spec-driven development methodology
- Created development phases structure

---

*Update this document whenever there's progress. Keep priorities at top, history at bottom.*
