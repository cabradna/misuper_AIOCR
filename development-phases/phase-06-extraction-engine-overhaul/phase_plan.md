# Phase 06 — Extraction Engine Overhaul: Orchestrator Agent Plan

> **Purpose**: Rebuild the extraction engine from the ashes of Phase 05's implementation failures. This document is the execution blueprint that ensures we don't repeat past mistakes.

Reference: `development-phases/spec-driven-methodology.md` — Phase 0: Orchestration Planning

---

## Core Principle: Do Not Guess. Investigate.

**Phase 05 failed because these principles were violated:**

1. **Lazy implementation** — Code was written without validating it worked
2. **Skipped methodology gates** — Pre-implementation and post-implementation gates were ignored
3. **No milestone research** — Each milestone didn't verify prior work was correct
4. **Over-engineering** — Unnecessary abstractions (mini-schema, x-extraction wrappers) added complexity
5. **No logging** — Couldn't debug extraction failures because nothing was logged
6. **No output enforcement** — guided_json was implemented but never used

**This phase exists to fix the code properly, with proper gates.**

When you find yourself writing "probably," "should work," or "I assume" — **STOP**. Add an investigation task. Verify with evidence before proceeding.

---

## Core Development Values

These values were **VIOLATED** in Phase 05. They are **NON-NEGOTIABLE** in Phase 06.

| Value | Phase 05 Violation | Phase 06 Enforcement |
|-------|-------------------|---------------------|
| **Reliability** | Layer 2 broken, returns null for all fields | Test EVERY component before marking milestone complete |
| **Precision** | Layer 2 root cause unknown, no logging to diagnose | Add logging BEFORE attempting fix; evidence-based changes only |
| **No Duplication** | 4 different `normalize_value()` implementations | Single module, codebase search before writing |
| **No Overengineering** | mini-schema wrapper, unused x-extraction param | Remove unnecessary wrappers, keep proven patterns |
| **No Bloat** | `extraction_config` passed but never used in Layer 2 | Delete dead code paths |

**Gate Enforcement**: Every milestone has explicit pre-implementation and post-implementation gates. Implementation CANNOT proceed without passing pre-gate. Milestone CANNOT be marked complete without passing post-gate.

---

## Independent Review Requirement

**MANDATORY**: At least 5 independent subagent reviews during implementation.

Phase 05 failed because errors went unchecked. Phase 06 requires independent verification at critical points.

### Required Review Points

| Review Point | Subagent Type | What It Checks |
|--------------|---------------|----------------|
| **Pre-M3 Implementation** | `code-reviewer` | Design matches plan, no pattern violations |
| **After logging added** | `code-reviewer` | Logging is complete, covers all code paths |
| **After root cause identified** | `general-purpose` | Evidence supports conclusion, no assumptions |
| **After Layer 2 fix** | `code-reviewer` | Fix matches evidence, patterns preserved |
| **Pre-Experiment 2.1** | `codebase-cartographer` | All changes mapped, no orphaned code |

### Review Protocol

1. **Spawn independent subagent** — do NOT self-review
2. **Provide full context** — point to design.md, the code, and what to verify
3. **Subagent must cite evidence** — "I checked X and found Y"
4. **STOP if review fails** — do not proceed until issues resolved
5. **Log review results** — record what was checked and outcome

### Non-Negotiable

- Implementation CANNOT proceed without scheduled reviews
- If a review finds issues, they MUST be fixed before continuing
- "I think it's fine" is NOT acceptable — evidence required

---

## Phase Identity

**Phase Number**: 06
**Phase Name**: Extraction Engine Overhaul
**Created**: 2026-01-13
**Last Updated**: 2026-01-13
**Status**: [x] Planning | [ ] In Progress | [ ] Review | [ ] Complete

### Relationship to Other Phases

| Relationship | Phase | What It Delivered / Depends On |
|--------------|-------|-------------------------------|
| **Preceding** | Phase 05 — LangGraph Reasoning Engine | Broken Layer 2, working Layer 1, dual-layer design, SAT disambiguation node |
| **What We Keep** | From Phase 05 | Layer 1 bulk extraction (74.2% baseline), YAML prompt templates, LangGraph StateGraph, SAT node |
| **What We Fix** | From Phase 05 | Layer 2 passage extraction, logging, config, normalization, schema consolidation |
| **What We Test** | In Phase 06 | Repeat Experiment 2.1, then 2.1.1 to isolate Layer 2 |

---

## 1. Phase Objectives

### Primary Objective
Rebuild the extraction engine in `graph_extraction/` with proper structure, logging, and a **working Layer 2 that actually returns values**.

### Secondary Objectives
1. Introduce structured logging infrastructure for all LLM calls and node execution
2. Consolidate to a single source of truth for schemas
3. Unify value normalization into a single module
4. Simplify Layer 2 implementation (remove unnecessary complexity, add guided_json)
5. Investigate and fix Layer 2 based on evidence (not assumptions)

### Business Value
A maintainable extraction engine that can be iterated on without breaking, with visibility into what's happening during extraction.

---

## 2. Success Criteria

### Functional Success Criteria
- [ ] Layer 2 (passage extraction) returns non-null values for at least some fields
- [ ] Experiment 2.1 re-run shows BOTH Layer 1 AND Layer 2 producing values
- [ ] All LLM calls are logged with request/response/timing
- [ ] Single schema source of truth (no duplicate schemas)
- [ ] Single value normalization module (no duplicate implementations)

### Quality Success Criteria
- [ ] All code paths tested before milestone completion
- [ ] No dead code (every function is called, every parameter is used)
- [ ] No "probably works" — every assumption validated with evidence
- [ ] Pre-implementation gates passed for each milestone
- [ ] Post-implementation gates passed for each milestone

### Deliverable Success Criteria
- [ ] `phase-context.md` — Approved by stakeholder
- [ ] `requirements.md` — Complete with EARS-formatted acceptance criteria
- [ ] `design.md` — Code structure and interface contracts
- [ ] `tasks.md` — Milestone-driven checklist with gates
- [ ] Experiment 2.1 repeated successfully

---

## 3. Scope Boundaries

### In Scope
- `graph_extraction/` directory — cleanup and fix
- Logging infrastructure for LLM calls and node execution
- Schema consolidation (single source of truth)
- Value normalization consolidation (single module)
- Layer 2 investigation and simplification (diagnose root cause, remove complexity)
- Add guided_json output enforcement
- Repeat Experiment 2.1 (dual-layer with null handling)
- Experiment 2.1.1 (Layer 2 isolation test)

### Out of Scope — DO NOT TOUCH
- `poc/` directory — it works, leave it alone
- New models or model switching
- VLM experiments (Series 3 — future phase)
- Production deployment
- API endpoint changes

### Assumptions to Validate

| Assumption | Status | Evidence |
|------------|--------|----------|
| Layer 1 bulk extraction works at 74.2% | VALIDATED | Phase 05 Experiment 1.x results |
| Layer 2 returns null for ALL fields | VALIDATED | Experiment 2.1 results |
| Layer 2 root cause | UNKNOWN | Requires investigation with logging |
| Layer 2 has unnecessary complexity | VALIDATED | mini-schema, x-extraction wrappers not needed |
| guided_json not being used | VALIDATED | Code review shows response_format only |
| SAT disambiguation node exists but never triggered | VALIDATED | Layer 2 returning null meant no disagreements |
| qwen3-1.7b is available on vLLM server | VALIDATED | Phase 05 experiments used it successfully |
| 8 fields consistently fail | VALIDATED | Phase 05 experiments documented these |

---

## 4. Decision Points (Requires Human Input)

| ID | Decision | Options | Status | Human Choice | Rationale |
|----|----------|---------|--------|--------------|-----------|
| D1 | Schema location | graph_extraction/schemas (fresh) | `DECIDED` | graph_extraction/ | "Let's cull 'graph_extraction' and put it there. Fresh copy." |
| D2 | Logging framework | stdlib logging vs structlog | `DECIDED` | stdlib logging | Lightweight, R&D appropriate, robust, no dependencies |
| D3 | Config format | .env only / YAML only / both | `DECIDED` | YAML | Faster iteration, more readable |
| D4 | Keep dual-layer? | Yes / No / Defer | `DECIDED` | Yes | Orthogonal failure modes — Layer 1 sees context but attention diluted, Layer 2 focused but retrieval can miss. Agreement provides signal neither alone provides. |
| D5 | Keep SAT disambiguation? | Yes / No / Defer | `DECIDED` | Yes | Already designed and implemented in Phase 05, just never triggered because Layer 2 was broken |

### D3 Context: Config Format Decision

**What needs to be configured:**

| Category | Examples | How Often Changed |
|----------|----------|-------------------|
| LLM settings | base_url, model name, temperature, max_tokens | Per deployment |
| Graph settings | n_samples (extraction passes) | Per experiment |
| Passage retrieval | cluster_threshold (600), passage_window (400) | Per experiment |
| Paths | schema location, test doc location | Rarely |

**Options:**

| Format | Pros | Cons |
|--------|------|------|
| `.env` only | Simple, 12-factor, standard for deployment | Flat, hard to organize nested settings |
| YAML only | Structured, readable, easy to experiment with | Less standard for deployment |
| Both | .env for secrets/deployment, YAML for tunable parameters | Two files to manage |

**Recommendation**: YAML with `.env` fallback for overrides. This matches pydantic-settings pattern already used in `graph_extraction/config.py`. YAML for experiment parameters, .env for deployment overrides.

**Awaiting human decision on D3.**

---

## 5. Delegation Plan

### 5.0 INVESTIGATION-FINDINGS.md

**Status**: [x] Draft Complete | [ ] Reviewed | [ ] Approved

Already drafted with 9 issues identified:

| Issue | Severity | Root Cause |
|-------|----------|------------|
| ISSUE-001 | Critical | No logging infrastructure |
| ISSUE-002 | High | Duplicate divergent schemas (poc/ vs graph_extraction/) |
| ISSUE-003 | Critical | Layer 2 returns null for ALL fields — root cause UNKNOWN |
| ISSUE-004 | Critical | Broken API import (references nonexistent module) |
| ISSUE-005 | Medium | Inconsistent value normalization (4 implementations) |
| ISSUE-006 | Medium | Field descriptions contain LLM instructions (mixed concerns) |
| ISSUE-007 | Medium | No response validation / guided_json not used |
| ISSUE-008 | Low | Hardcoded configuration constants |
| ISSUE-009 | Low | Unnecessary complexity (mini-schema, x-extraction wrappers) |

### 5.1-5.4 Phase Documents

Standard methodology sequence:
1. `phase-context.md` — Why we're rebuilding
2. `requirements.md` — EARS criteria for each fix
3. `design.md` — Code structure and interfaces
4. `tasks.md` — Milestones with pre/post gates

**CRITICAL ADDITION**: Each document MUST include assumption validation tables showing what was verified against codebase evidence.

### 5.5 Milestone-Level Research Protocol

**THIS WAS SKIPPED IN PHASE 05. IT IS MANDATORY IN PHASE 06.**

Before EACH milestone implementation begins:

| Milestone | Pre-Implementation Research Required | Gate |
|-----------|-------------------------------------|------|
| M1: Foundation | Verify existing config.py, llm_client.py patterns; identify what to keep | Pre-M1 |
| M2: Layer 1 Cleanup | Verify bulk_sampler.py works; identify dead code | Pre-M2 |
| M3: Layer 2 Investigation | Add logging, diagnose root cause, simplify implementation | Pre-M3 |
| M4: Experiment Validation | Verify benchmark scripts; understand LOI_ground_truth.json format | Pre-M4 |

**Output**: Each milestone has a "Pre-Implementation Research" section in tasks.md that MUST be completed before coding begins.

### 5.6 Document Synchronization Protocol

**Triggers specific to this phase:**

| Trigger | Action |
|---------|--------|
| D3 decision made | Update design.md config section |
| Any code change | Verify INVESTIGATION-FINDINGS.md still accurate |
| Before each gate | Full document consistency check |
| After Experiment 2.1 | Record results, update success criteria |

---

## 6. Parallelization Strategy

```
Timeline: ─────────────────────────────────────────────────────────────────────►

Stream A: [INVESTIGATION-FINDINGS] ──► Already complete (9 issues identified)

Stream B: [phase-context.md] ──► [requirements.md] ──► [design.md] ──► [tasks.md]
          Sequential — each requires prior approval

Stream C: Implementation only after tasks.md approved
          [M1: Foundation] ──► [M2: Layer 1] ──► [M3: Layer 2] ──► [M4: Experiments]
          Each milestone has pre/post gates
```

**No parallel implementation in this phase.** Each milestone builds on the previous. This is intentional to prevent the sloppy parallel work that broke Phase 05.

---

## 7. Quality Gates

### Gate 0: Investigation Complete
- [x] Codebase analysis complete (INVESTIGATION-FINDINGS.md)
- [x] 9 issues identified with severity ratings
- [x] Root cause of Layer 2 failure identified (ISSUE-003)
- [ ] All assumptions validated with evidence
- **Approver**: Human
- **Date Passed**: ___________

### Gate 1: Context Approved
- [ ] phase-context.md drafted
- [ ] Explains WHY we're rebuilding (Phase 05 failures documented)
- [ ] Stakeholder confirms scope
- **Approver**: Human
- **Date Passed**: ___________

### Gate 2: Requirements Approved
- [ ] EARS-formatted acceptance criteria for each issue fix
- [ ] Clear definition of "Layer 2 works" (non-null values)
- [ ] Experiment 2.1 success criteria defined
- **Approver**: Human
- **Date Passed**: ___________

### Gate 3: Design Approved
- [ ] Code structure documented (what files, what functions)
- [ ] All interfaces defined
- [ ] Layer 2 simplification plan documented (remove mini-schema, add guided_json)
- [ ] Logging format documented
- **Approver**: Human
- **Date Passed**: ___________

### Gate 4: Tasks Approved
- [ ] Milestones defined with pre/post gates
- [ ] Each task has explicit "done" criteria
- [ ] Research tasks precede implementation tasks
- [ ] Test verification for each milestone (not just "code written")
- **Approver**: Human
- **Date Passed**: ___________

---

## 8. Context Persistence Strategy

### Progress Checkpoints

| Checkpoint | Status | Date | Notes |
|------------|--------|------|-------|
| Phase plan created | ✅ | 2026-01-13 | This document |
| INVESTIGATION-FINDINGS.md drafted | ✅ | 2026-01-13 | 9 issues identified |
| D1-D5 decisions | ✅ | 2026-01-13 | All decided |
| phase-context.md drafted | ✅ | 2026-01-13 | Explains why we're rebuilding |
| phase-context.md approved (Gate 1) | ⬜ | | Awaiting approval |
| requirements.md drafted | ✅ | 2026-01-13 | 8 EARS requirements |
| requirements.md approved (Gate 2) | ⬜ | | Awaiting approval |
| design.md drafted | ✅ | 2026-01-13 | Code structure + placeholder comparison |
| design.md approved (Gate 3) | ⬜ | | Awaiting approval |
| tasks.md drafted | ✅ | 2026-01-13 | 4 milestones with pre/post gates |
| tasks.md approved (Gate 4) | ⬜ | | Awaiting approval |
| M1: Foundation complete | ⬜ | | |
| M2: Layer 1 Cleanup complete | ⬜ | | |
| M3: Layer 2 Fix complete | ⬜ | | |
| M4: Experiment 2.1 repeated | ⬜ | | |
| M5: Experiment 2.1.1 (Layer 2 isolation) | ⬜ | | |
| **Phase Complete** | ⬜ | | |

### Decision Log

| Decision | Rationale | Date | Made By |
|----------|-----------|------|---------|
| D1: Schema in graph_extraction/ | Fresh copy, don't touch POC | 2026-01-13 | Human |
| D2: stdlib logging | Lightweight, R&D appropriate, no extra dependencies | 2026-01-13 | Claude (rationale), Human (approved) |
| D4: Keep dual-layer | Orthogonal failure modes provide agreement signal neither layer alone provides | 2026-01-13 | Human |
| D5: Keep SAT disambiguation | Already built in Phase 05, just never triggered because Layer 2 was broken | 2026-01-13 | Human |
| D3: YAML config | Faster iteration, more readable | 2026-01-13 | Human |

### Handoff Summary

**Last Session Summary**:
```
Date: 2026-01-13
Agent: Claude (Opus 4.5)

Work Completed:
  - Read ALL Phase 05 documents to understand traveled road
  - Created phase_plan.md with methodology safeguards baked in
  - D1-D5 decisions made (D3: YAML config)
  - Drafted phase-context.md (explains why we're rebuilding)
  - Drafted requirements.md (8 EARS requirements)
  - Drafted design.md (code structure, placeholder comparison)
  - Drafted tasks.md (4 milestones with pre/post gates)

Key Decisions Made:
  - D1: Schema stays in graph_extraction/, fresh copy
  - D2: stdlib logging for lightweight R&D
  - D3: YAML config for faster iteration, more readable
  - D4: Keep dual-layer (orthogonal failure modes)
  - D5: Keep SAT disambiguation (already built, just needs L2 to work)

Next Steps:
  - Human review and approval of all phase documents
  - Pass Gate 0 (Investigation Complete)
  - Pass Gate 1 (Context Approved)
  - Pass Gate 2 (Requirements Approved)
  - Pass Gate 3 (Design Approved)
  - Pass Gate 4 (Tasks Approved)
  - Begin Milestone 1 implementation

Blockers: Awaiting human approval of phase documents
```

---

## 9. Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Repeat Phase 05 mistakes | HIGH if gates skipped | HIGH | MANDATORY pre/post gates for every milestone; code review checklists |
| Layer 2 still broken after fix | Medium | High | Test with single field before full extraction; add debug logging |
| Break Layer 1 while fixing Layer 2 | Medium | High | Baseline test BEFORE any changes; regression test after |
| Logging adds too much overhead | Low | Low | Use DEBUG level for detailed logs, INFO for production |
| SAT disambiguation still never triggers | Low | Medium | Deliberately create conflicting extractions in test |

### Recovery Procedures

**If Layer 2 still broken after investigation:**
1. Review DEBUG logs to identify exactly where nulls originate
2. Check if passages are being found at all (retrieval may be failing)
3. Check if LLM is being called (call may be failing)
4. Check if JSON parsing is succeeding (response may be malformed)
5. Compare working Layer 1 code path vs broken Layer 2 code path

**If Layer 1 regresses:**
1. Git revert to last working state
2. Investigate what change broke it
3. Add regression test before re-attempting fix

**If SAT disambiguation still never triggers:**
1. Verify Layer 2 is returning values (not null)
2. Manually create test case with conflicting values
3. Trace through conflict_resolver.py to see if conflicts detected

---

## 10. Agent Instructions

### Orchestrator (Me): I Own This Plan

**Before ANY implementation:**
1. Pass pre-implementation gate for that milestone
2. Verify prior milestone actually works (not just "completed")
3. Document evidence of testing, not just code completion

**After ANY change:**
1. Ask: "What else does this affect?"
2. Update affected documents
3. Log decisions in Decision Log

### Methodology Enforcement Checklist

Before marking ANY milestone complete, verify:

- [ ] Pre-implementation research completed
- [ ] Codebase search for existing implementations done
- [ ] All code paths TESTED (not just written)
- [ ] No dead code added
- [ ] All parameters actually USED (no unused extraction_config situation)
- [ ] Logging added for debugging
- [ ] Post-implementation gate checklist completed
- [ ] Evidence of testing documented (not just "it compiles")

---

## 11. Appendix

### What We Keep From Phase 05

| Component | Location | Why Keep |
|-----------|----------|----------|
| LangGraph StateGraph pattern | `graph_extraction/graph.py` | Solid orchestration framework |
| YAML prompt templates | `graph_extraction/prompts/` | Clean separation of prompts from code |
| bulk_extraction.yaml structure | `graph_extraction/prompts/` | Layer 1 works at 74.2% |
| SAT disambiguation node | `graph_extraction/nodes/sat_disambiguator.py` | Already built, just needs Layer 2 to trigger conflicts |
| Ground truth testing | `misuper_docs/LOI_ground_truth.json` | Enables objective scoring |
| Conflict detection research | Phase 05 research/ | Explains why SAT approach was chosen |

### What We Fix From Phase 05

| Issue | Root Cause | Fix |
|-------|------------|-----|
| Layer 2 null for all fields | UNKNOWN — requires investigation | Add logging, diagnose, fix based on evidence |
| Unnecessary complexity | mini-schema, x-extraction wrappers | Simplify Layer 2 implementation |
| No output enforcement | guided_json implemented but not used | Add guided_json to LLM calls |
| No logging | Never implemented | Add stdlib logging to llm_client.py and all nodes |
| Duplicate schemas | Two copies diverged | Single source in graph_extraction/schemas/ |
| 4 normalize_value() functions | Copy-paste proliferation | Single module in graph_extraction/utils/normalize.py |

### Experiments to Run

| Experiment | Purpose | Prerequisites | Success Criteria |
|------------|---------|---------------|------------------|
| 2.1 (repeat) | Validate Layer 2 returns values | Layer 2 fix complete | Layer 2 returns non-null for at least some fields |
| 2.1.1 | Isolate Layer 2 performance | 2.1 passes | Measure Layer 2 accuracy independently |
| 2.2 | Layer fusion with working Layer 2 | 2.1.1 complete | Compare fused vs single-layer accuracy |

### Glossary

| Term | Definition |
|------|------------|
| Layer 1 (Bulk) | Full document extraction — sees all context but attention diluted |
| Layer 2 (Passage) | Targeted passage extraction — focused but may miss retrieval |
| SAT Disambiguation | Multiple-choice reading comprehension when extraction samples disagree |
| Orthogonal failure modes | Layers fail in different ways — agreement provides stronger signal |

---

*This document is the single source of truth for Phase 06. All work starts here. When context is lost, start here. The methodology gates are MANDATORY — skipping them is what broke Phase 05.*
