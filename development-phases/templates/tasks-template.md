# Phase XX — <Feature/Initiative Name>: Milestone-Driven Tasks

Reference: Follow `development-phases/spec-driven-methodology.md` for sequence and quality bars.

## Owner and Scope
- Owner: <team/individual>
- Services/Areas: <frontend/react-app | services/<name> | shared>
- Scope: <UI-only | backend-only | full-stack>

## Implementation Approach
Use milestones with clear demo points. Each milestone ends with an integration task that activates the user-visible path or API.
- Milestone 1: <title>
- Milestone 2: <title>
- Milestone 3: <title>

---

## Core Development Values

These values are enforced at every milestone boundary. Implementation cannot proceed without passing the Pre-Implementation Gate; milestones cannot be marked complete without passing the Post-Implementation Gate.

| Value | Enforcement Point |
|-------|------------------|
| **Synergy** | Pre-Implementation Gate — What can we reuse? |
| **No Duplication** | Pre-Implementation Gate — Codebase search required |
| **Precision** | Pre-Implementation Gate — Scope matches design exactly |
| **No Overengineering** | Pre-Implementation Gate — Minimal viable approach |
| **Reliability** | Post-Implementation Gate — Tests pass, errors handled |
| **Accuracy** | Post-Implementation Gate — Matches requirements |
| **No Bloat** | Post-Implementation Gate — No dead/speculative code |

---

## PHASE 0: Foundation

### 0.1 Create Directory Structure
- [ ] Create required dirs: `<app-or-service>/src/components/<scope>/`, `<app-or-service>/src/data/` (if needed)

Success Criteria
- Dirs exist and ready for files

---

### 0.2 Prepare Mock/Fixture Data (if UI or contract-first)
- [ ] Create `src/data/<mock>.ts` or `tests/fixtures/<fixture>.json`
- [ ] Document temporary nature with JSDoc comments

Success Criteria
- Exports typed constants/fixtures
- Realistic data enabling demos/tests

---

## PHASE 1: Core Components/Services

### 1.1 Build <Core UI Component or Service Module>
- [ ] Implement component/service with interfaces/types
- [ ] Accessibility/observability hooks in place

Success Criteria
- Compiles, unit tests pass
- Can render or run in isolation

---

### 1.2 Build <Supporting Components/Utilities>
- [ ] Implement helpers/hooks/utils

Success Criteria
- Reused by pages/APIs; lint clean

---

## 🎯 MILESTONE 1: <Milestone Title> Goes Live

### 🔬 Pre-Implementation Research (Delegate to Explorer/Code Analysis Agent)

**Purpose**: Ground this milestone in current codebase state before implementation begins.

#### Research Questions
1. **Current State**: What exists now relevant to this milestone?
   - <findings>
2. **Reuse Opportunities**: What can we leverage from prior work?
   - <utilities, patterns, components to reuse>
3. **Pattern Compliance**: What conventions must we follow?
   - <established patterns from codebase or prior milestones>
4. **Duplication Check**: Does similar functionality already exist?
   - Searched for: `<search terms>`
   - Found: <existing implementations or "none">
   - Decision: <reuse | build new with justification>
5. **Assumption Drift**: Any invalidated assumptions from INVESTIGATION-FINDINGS.md?
   - <list or "none">

---

### ✅ Pre-Implementation Gate

> **Implementation CANNOT begin until all items are checked.**

- [ ] **Synergy**: Identified what to reuse from prior milestones/existing code
- [ ] **No Duplication**: Codebase search completed; no redundant implementation planned
- [ ] **Precision**: Scope matches design.md exactly; no extras planned
- [ ] **No Overengineering**: Approach is minimal viable solution
- [ ] Research findings reviewed by orchestrator
- [ ] No blocking assumption invalidations (or Document Sync triggered)

**Gate Passed**: [ ] Yes — Date: __________ | Approved by: __________

---

### Prerequisites Checklist
- [ ] <list of components/services ready>

### 🚀 Integration Task
- [ ] Wire into routing/API gateway/config so feature is reachable/usable

### Verification Steps
1) <run/start>
2) <navigate/curl>
3) Expected results: <visible state/response>

---

### ✅ Post-Implementation Gate

> **Milestone CANNOT be marked complete until all items are checked.**

- [ ] **Reliability**: All tests pass (unit, integration); error cases handled
- [ ] **Accuracy**: Implementation matches design.md and requirements.md
- [ ] **No Bloat**: No dead code, no speculative features, no "just in case" additions
- [ ] Code review completed (if applicable)
- [ ] Demo/verification steps executed successfully

**Gate Passed**: [ ] Yes — Date: __________ | Verified by: __________

### Success Criteria
- <user-visible behavior/API availability>

---

## PHASE 2: Feature Pages/Endpoints

### 2.x Build Feature Page/Endpoint
- [ ] Implement <Page/Endpoint>
- [ ] Validation, error states, retries
- [ ] Unit tests

Success Criteria
- Works per requirements, tests passing

---

## PHASE 3: Hooks/Business Logic (UI) or Domain Services (Backend)
- [ ] Implement core state management or domain services
- [ ] Persist drafts/state (if needed)
- [ ] Tests for logic branches

---

## 🎯 MILESTONE 2: <Next Milestone> Goes Live

### 🔬 Pre-Implementation Research (Delegate to Explorer/Code Analysis Agent)

**Purpose**: Ground this milestone in current codebase state — including changes from Milestone 1.

#### Research Questions
1. **Current State**: What exists now relevant to this milestone?
   - <findings — include M1 outputs>
2. **Reuse Opportunities**: What can we leverage from M1 or existing code?
   - <utilities, patterns, components to reuse>
3. **Pattern Compliance**: What conventions were established in M1 that we must follow?
   - <patterns from M1 implementation>
4. **Duplication Check**: Does similar functionality already exist (including M1 code)?
   - Searched for: `<search terms>`
   - Found: <existing implementations or "none">
   - Decision: <reuse | build new with justification>
5. **Assumption Drift**: Any invalidated assumptions since phase start?
   - <list or "none">

---

### ✅ Pre-Implementation Gate

> **Implementation CANNOT begin until all items are checked.**

- [ ] **Synergy**: Identified what to reuse from M1/existing code
- [ ] **No Duplication**: Codebase search completed; no redundant implementation planned
- [ ] **Precision**: Scope matches design.md exactly; no extras planned
- [ ] **No Overengineering**: Approach is minimal viable solution
- [ ] Research findings reviewed by orchestrator
- [ ] No blocking assumption invalidations (or Document Sync triggered)

**Gate Passed**: [ ] Yes — Date: __________ | Approved by: __________

---

### Prerequisites Checklist
- [ ] Milestone 1 complete
- [ ] <additional prerequisites>

### 🚀 Integration Task
- [ ] <integration task for this milestone>

### Verification Steps
1) <run/start>
2) <navigate/curl>
3) Expected results: <visible state/response>

---

### ✅ Post-Implementation Gate

> **Milestone CANNOT be marked complete until all items are checked.**

- [ ] **Reliability**: All tests pass (unit, integration); error cases handled
- [ ] **Accuracy**: Implementation matches design.md and requirements.md
- [ ] **No Bloat**: No dead code, no speculative features, no "just in case" additions
- [ ] Code review completed (if applicable)
- [ ] Demo/verification steps executed successfully

**Gate Passed**: [ ] Yes — Date: __________ | Verified by: __________

### Success Criteria
- <user-visible behavior/API availability>

---

## PHASE 4: Polish and Placeholder/Compatibility
- [ ] PlaceholderPage or feature flags
- [ ] Redirect/fallback rules

---

## PHASE 5: Testing and Documentation

### 5.1 Integration and E2E Tests
- [ ] Navigation/API flow tests
- [ ] Route protection / auth checks

### 5.2 Cross-Environment/Browser
- [ ] <Chrome/Firefox/Safari/Edge or staging/prod parity>

### 5.3 Documentation
- [ ] DEMO-SCRIPT.md (milestones and expected outcomes)
- [ ] MOCK-DATA-REMOVAL.md (if used)
- [ ] Update design.md to match implementation

---

## Phase Completion

> Final tasks after all milestones are complete and tested.

- [ ] All milestone Post-Implementation Gates passed
- [ ] All bugs in `bugs.md` resolved or documented as WONT FIX
- [ ] Code review completed for all changes
- [ ] Update `phases-status.md` — change this phase status to `done`
- [ ] Write final Handoff Summary in `phase_plan.md`
- [ ] Archive any temporary files or mock data

**Phase Complete**: [ ] Yes — Date: __________ | Approved by: __________

---

## Task Dependencies Summary

### Critical Path
1) <Foundation> → 2) <Core> → 3) <Milestone 1> → …

### Parallel Opportunities
- <components/services> that can be built independently

### Estimated Timeline
- Phase 0: <>
- Phase 1: <>
- Milestone 1: <>
- …
Total: <>

---

## Notes
- Known trade-offs, risks, follow-ups

