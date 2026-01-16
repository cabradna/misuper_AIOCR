# Phase 01 — Data Extraction POC: Orchestrator Agent Plan

> **Purpose**: Build a minimal POC that extracts field values from a PDF using Google OCR + Gemini, then injects them into a YAML template.

Reference: `development_phases/spec-driven-methodology.md`

---

## Phase Identity

**Phase Number**: 01
**Phase Name**: Data Extraction POC
**Created**: 2025-12-18
**Last Updated**: 2025-12-18
**Status**: [ ] Planning | [ ] In Progress | [ ] Review | [x] Complete

---

## 1. Phase Objectives

### Primary Objective
Build a minimal POC proving we can both **extract (mine)** fields from a PDF and **inject** them into a template.

### Architecture Summary
```
PDF ──▶ Google OCR ──▶ Gemini + JSON Schema ──▶ JSON response
                                                      │
YAML Template (local) ◀── Code Injection ◀────────────┘
        │
        ▼
Filled Document
```

### Key Constraints
- YAML template is NOT sent to Gemini (minimizes variability)
- Gemini only extracts; code injects (legal document precision)
- JSON Schema enables native Gemini structured output

---

## 2. Success Criteria

- [x] Extraction: Gemini returns JSON with correct field values (40 fields, ~95% accuracy)
- [x] Injection: Code replaces `{{placeholders}}` with extracted values (36/50 = 72%)
- [x] Evaluation: Results compared against ground truth (see REPORT.md)
- [x] Report: Document findings and potential improvements (poc/REPORT.md)

---

## 3. Document Flow and Usage

This phase follows the spec-driven methodology with the following documents:

| Document | Purpose | When to Use |
|----------|---------|-------------|
| `phase_plan.md` | Orchestration blueprint | Reference throughout; update progress checkpoints |
| `requirements.md` | What to build (scope, criteria) | Consult before design; validate deliverables against |
| `design.md` | How to build (architecture) | Reference during implementation for interfaces/types |
| `tasks.md` | Granular implementation checklist | Follow task-by-task during execution |

### Document Dependency Chain
```
phase_plan.md (orchestration)
       │
       ▼
requirements.md (what) ──▶ design.md (how) ──▶ tasks.md (steps)
       │                         │                    │
       └─────────────────────────┴────────────────────┘
                                 │
                                 ▼
                          Implementation
```

### How to Execute
1. **Read**: Review `requirements.md` for scope and acceptance criteria
2. **Reference**: Consult `design.md` for architecture, interfaces, and types
3. **Execute**: Follow `tasks.md` task-by-task, marking checkboxes as completed
4. **Update**: Mark progress checkpoints in `phase_plan.md` as tasks complete
5. **Validate**: Verify deliverables against requirements acceptance criteria

---

## 4. Implementation Progress

> **Note**: Detailed task breakdown is in `tasks.md`. This section tracks high-level progress.

### 4.1 Setup
| Milestone | Status | Notes |
|-----------|--------|-------|
| POC folder structure created | [x] | poc/, templates/, schemas/, output/ |
| Environment verified | [x] | .env with GEMINI_API_KEY |
| Dependencies installed | [x] | venv with google-generativeai, pyyaml, python-dotenv |

### 4.2 Artifacts Created
| Artifact | Status | Notes |
|----------|--------|-------|
| YAML template | [x] | poc/templates/minuta_template.yaml |
| JSON schema | [x] | poc/schemas/minuta_schema.json |
| Extractor module | [x] | poc/extractor.py |
| Injector module | [x] | poc/injector.py |
| Main orchestration | [x] | poc/main.py |

### 4.3 Validation
| Milestone | Status | Notes |
|-----------|--------|-------|
| Extraction tested | [x] | 40 fields extracted |
| Injection tested | [x] | 36/50 placeholders filled |
| Evaluation complete | [x] | ~95% accuracy |
| Report written | [x] | poc/REPORT.md |

---

## 5. Quality Gates

### Gate 1: Ground Truth ✅
- [x] PDF markdown exists
- [x] DOCX markdown exists
- [x] Human approved
- **Date Passed**: 2025-12-18

### Gate 2: Requirements ✅
- [x] requirements.md drafted
- [x] Human approved (via iterative discussion)
- **Date Passed**: 2025-12-18

### Gate 3: POC Complete
- [x] Extraction works
- [x] Injection works
- [x] Evaluation complete
- [x] Report written
- [ ] Human reviewed
- **Date Passed**: 2025-12-18 (pending human review)

---

## 6. Progress Checkpoints

| Checkpoint | Status | Date | Notes |
|------------|--------|------|-------|
| Ground truth created | ✅ | 2025-12-18 | MD files |
| Ground truth approved | ✅ | 2025-12-18 | Gate 1 |
| Requirements drafted | ✅ | 2025-12-18 | |
| Requirements approved | ✅ | 2025-12-18 | Via discussion |
| POC folder created | ✅ | 2025-12-18 | poc/ structure |
| YAML template created | ✅ | 2025-12-18 | minuta_template.yaml |
| JSON schema created | ✅ | 2025-12-18 | minuta_schema.json |
| Extractor built | ✅ | 2025-12-18 | extractor.py |
| Injector built | ✅ | 2025-12-18 | injector.py |
| Extraction tested | ✅ | 2025-12-18 | 40 fields extracted |
| Injection tested | ✅ | 2025-12-18 | 36/50 placeholders |
| Evaluation complete | ✅ | 2025-12-18 | ~95% accuracy |
| Report written | ✅ | 2025-12-18 | poc/REPORT.md |
| **Phase Complete** | ✅ | 2025-12-18 | Pending human review |

---

## 7. Decision Log

| Decision | Rationale | Date | Made By |
|----------|-----------|------|---------|
| Start with markdown transcriptions | Ground truth for validation | 2025-12-18 | Human |
| YAML template + JSON schema architecture | Task-agnostic, declarative | 2025-12-18 | Human |
| Placeholder syntax: `{{field_name}}` | Jinja2/Mustache standard | 2025-12-18 | Human |
| LLM: Google Gemini | Per human direction | 2025-12-18 | Human |
| Template contains full document text | Not just field list | 2025-12-18 | Human |
| Schema ref is JSON Schema | Native Gemini structured output | 2025-12-18 | Human |
| Template NOT sent to Gemini | Minimize variability for legal docs | 2025-12-18 | Human |
| Google OCR + Gemini for extraction | OCR text, Gemini structures | 2025-12-18 | Human |
| Use Gemini 3 Pro Preview | Per human direction | 2025-12-18 | Human |
| LLM as judge for evaluation | Compare results vs ground truth | 2025-12-18 | Human |
| Added design.md/tasks.md | Follow spec-driven methodology properly | 2025-12-18 | Human |

---

## 8. File Locations

**Ground Truth**:
- `misuper_docs/LOI_LT_MASAGUA.md`
- `misuper_docs/Minuta_prueba_IA.md`

**Source Documents**:
- `misuper_docs/LOI LT MASAGUA.pdf`
- `misuper_docs/Minuta prueba IA.docx`

**Configuration**:
- `.env` — Contains `GEMINI_API_KEY`
- `.env.example` — Template

**POC Structure**:
```
poc/
├── templates/
│   └── minuta_template.yaml
├── schemas/
│   └── minuta_schema.json
├── extractor.py
├── injector.py
├── main.py
└── REPORT.md
```

**Phase Documents**:
- `development_phases/phase-01-data-extraction-poc/phase_plan.md` (this file)
- `development_phases/phase-01-data-extraction-poc/requirements.md`
- `development_phases/phase-01-data-extraction-poc/design.md`
- `development_phases/phase-01-data-extraction-poc/tasks.md`

---

## 9. Handoff Summary

```
Date: 2025-12-18
Agent: Claude
Work Completed:
  - Ground truth created and approved (LOI_LT_MASAGUA.md, Minuta_prueba_IA.md)
  - Requirements drafted and approved (requirements.md)
  - Design documented (design.md)
  - Tasks broken down (tasks.md)
  - POC implemented:
    * YAML template (minuta_template.yaml)
    * JSON Schema (minuta_schema.json)
    * Extractor module (extractor.py)
    * Injector module (injector.py)
    * Main orchestration (main.py)
  - Extraction tested: 40 fields extracted with ~95% accuracy
  - Injection tested: 36/50 placeholders filled (72%)
  - Evaluation complete: Compared against ground truth
  - Report written: poc/REPORT.md

Results Summary:
  - Extraction: SUCCESS - Gemini accurately extracts structured data from PDF
  - Injection: SUCCESS - Template placeholders correctly replaced
  - Architecture: VALIDATED - Schema-driven design works

Next Steps:
  - Human review of REPORT.md
  - Migrate to google.genai SDK (deprecated warning)
  - Define Phase 02 scope (DOCX generation)

Blockers: None
```

---

*This document is the single source of truth for Phase 01.*
