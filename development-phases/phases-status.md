# Development Phases – Status Tracker

This file tracks recent phases and whether they've been worked (i.e., have active docs/tasks). It also highlights phases with explicit unfinished markers.

Status Legend
- [ ] planned — phase folder/docs exist, work not yet started
- [ ] in_progress — work underway, not complete
- [x] done — work completed

---

## MiSuper Project Phases

- [ ] Phase 07 — Semantic Field Mapping (`development_phases/phase-07-semantic-field-mapping`) — Status: planned (embedding-based extraction prototype using Jina AI + sequential retrieval)
- [ ] Phase 06 — Extraction Engine Overhaul (`development_phases/phase-06-extraction-engine-overhaul`) — Status: in_progress (Layer 2 investigation, entity disambiguation, x-extraction removal)
- [ ] Phase 05 — LangGraph Reasoning Engine (`development_phases/phase-05-langgraph-reasoning-engine`) — Status: in_progress (multi-sample extraction + SAT voting implemented, awaiting production testing)
- [ ] Phase 04 — Small Model Benchmark (`development_phases/phase-04-small-model-benchmark`) — Status: in_progress (vLLM benchmarking framework, ground truth creation, quality/performance evaluation of 20 local LLMs)
- [x] Phase 03 — Pricing Model & Dashboard (`development_phases/phase-03-pricing-model`) — Status: done (pricing module in `pricing/`, Streamlit dashboard in `dashboard/`, research docs complete)
- [x] Phase 02 — Demo API (`development_phases/phase-02-demo-api`) — Status: done (FastAPI wrapper in poc/api.py, 3 endpoints: /health, /extract, /inject)
- [x] Phase 01 — Data Extraction POC (`development_phases/phase-01-data-extraction-poc`) — Status: done (PDF extraction via Gemini, template injection, CLI working)

---

## Legacy Phases (from template)

- [x] Phase 56 — CV Screens Integration (development-phases/phase-56-cv-screens) — Status: done (milestone-driven UI implementation: HomePage, Candidate Matching, Upload pages with mock data)
- [ ] Phase 55 — OIDC Local Testing and Auth Centralization (development-phases/phase-55-oidc-local-testing-and-auth-centralization) — Status: planned (completes Phase 49 refactoring, adds local OIDC provider, enables on-premise deployment)
- [ ] Phase 54 — Test Hardening: OIDC and LangGraph (development-phases/phase-54-test-hardening) — Status: in_progress
- [ ] Phase 53 — WebSocket Behind BFF (development-phases/phase-53-websocket-bff-bridge) — Status: planned
- [x] Phase 52 — LangGraph Fix (development-phases/phase-52-langgraph-fix) — Status: done
- [x] Phase 51 — Documentation Overhaul and Folder Cleanup (development-phases/phase-51-documentation-and-folder-cleanup) — Status: done (docs IA established, consolidation complete, deprecated materials removed)
- [x] Phase 50 — Serverless Ingestion Queue (development-phases/phase-50-serverless-ingestion-queue) — Status: done (Cloud Tasks for production, Redis/RQ retained for local development; dual-provider architecture)
- [x] Phase 49 — S2S Auth Standardization (development-phases/phase-49-s2s-auth-standardization) — Status: functionally_complete_refactoring_deferred (auth works, but code duplicated across services instead of centralized package)
- [x] Phase 48 — IAM Alignment (development-phases/phase-48-iam-alignment)
- [x] Phase 47 — WebSocket Behind BFF (development-phases/phase-47-websocket-behind-bff)
- [x] Phase 46 — Logging & Observability (development-phases/phase-46-logging-observability)
- [x] Phase 45 — Frontend Architecture Separation (development-phases/phase-45-frontend-architecture-separation)
- [x] Phase 44 — UI Tweaks (development-phases/phase-44-ui-tweaks)
- [x] Phase 43 — Deployment Blockers (development-phases/phase-43-deployment-blockers) — Status: done (production deployed; runbook items completed)
- [x] Phase 42 — Enrichment Sanity Check (development-phases/phase-42-enrichment-sanity-check) — Status: closed (codebase has evolved significantly; enrichment pipeline no longer matches original scope)
- [x] Phase 41 — Deployment Readiness (development-phases/phase-41-deployment-readiness) — Status: done (audit items addressed in later phases; frontend testing suite and CI/CD pipeline deferred to dedicated future phase)
- [x] Phase 40 — LLM Response Hardening (development-phases/phase-40-llm-hardening) — Status: done


Unfinished indicators (explicit markers found)

(none)

Notes

- “Worked” denotes the phase folder contains documentation/tasks; it is not an assertion of full completion.
- Use this file to quickly spot phases with explicit unfinished markers and drive follow‑ups.
