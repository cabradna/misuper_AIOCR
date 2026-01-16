# Phase XX — <Feature/Initiative Name>: Orchestrator Agent Plan

> **Purpose**: This document serves as the execution blueprint for orchestrator agents managing this phase. It survives context compaction and session boundaries, providing persistent alignment for long-horizon autonomous development.

Reference: `development-phases/spec-driven-methodology.md` — Phase 0: Orchestration Planning

---

## Core Principle: Do Not Guess. Investigate.

**The cost of being wrong scales exponentially with how late you discover it.** A wrong assumption found during investigation costs minutes; found during implementation, hours or days; found in production, weeks.

This phase plan exists to make space for investigation before code is written. When you find yourself writing "probably," "should work," or "I assume" — **stop**. That's a signal to add an investigation task, not to proceed.

Break investigation into **specific questions** that produce specific answers with evidence:

| Instead of... | Ask... |
|---------------|--------|
| "Investigate the codebase" | "Can service X do Y? Check path Z for evidence." |
| "Research options" | "Compare A vs B: cost, quality, integration complexity" |
| "Understand the architecture" | "How does component X authenticate to Y? Trace the flow." |

---

## Core Development Values

These values govern all implementation work in this phase. They are enforced at pre-implementation and post-implementation gates for each milestone.

| Value | Definition | Pre-Implementation Check | Post-Implementation Check |
|-------|------------|-------------------------|--------------------------|
| **Reliability** | Code works correctly, handles edge cases, doesn't break existing functionality | N/A | Tests pass, error handling present |
| **Synergy** | Builds on what exists; uses established patterns | "What can we reuse from prior milestones?" | Leverages existing utilities/patterns |
| **Precision** | Does exactly what's needed — no more, no less | Scope matches design spec exactly | No scope creep observed |
| **Accuracy** | Implements the design correctly | N/A | Behavior matches requirements |
| **No Duplication** | Never build what already exists | Codebase search completed | No redundant implementations |
| **No Overengineering** | Simplest solution that satisfies requirements | Plan is minimal viable approach | No unnecessary abstraction |
| **No Bloat** | Every line serves a purpose | N/A | No dead code, no "just in case" code |

**Value Violation Protocol**: If a value is violated, the violation must be:
1. Documented in the Decision Log with justification (if intentional) or remediation plan (if accidental)
2. Reviewed by orchestrator before proceeding
3. Corrected before milestone completion (for accidental violations)

---

## Phase Identity

**Phase Number**: XX
**Phase Name**: <Feature/Initiative Name>
**Created**: <YYYY-MM-DD>
**Last Updated**: <YYYY-MM-DD>
**Status**: [ ] Planning | [ ] In Progress | [ ] Review | [ ] Complete

### Relationship to Other Phases
- **Preceding Phase(s)**: <What phases this builds on, what they delivered>
- **Dependent Phase(s)**: <Future phases that depend on this one>
- **Parallel Phase(s)**: <Phases being developed concurrently, coordination needed>
- **Context**: <How this phase fits into the broader product/platform evolution>

---

## 1. Phase Objectives

### Primary Objective
<One sentence describing the core goal of this phase>

### Secondary Objectives
- <Supporting goal 1>
- <Supporting goal 2>
- <Supporting goal 3>

### Business Value
<Why this phase matters to stakeholders — the "so what?">

---

## 2. Success Criteria

> These criteria must ALL be met for the phase to be considered complete. They serve as verification hooks that can be checked even after context loss.

### Functional Success Criteria
- [ ] <Specific, measurable outcome 1>
- [ ] <Specific, measurable outcome 2>
- [ ] <Specific, measurable outcome 3>

### Quality Success Criteria
- [ ] All tests pass (unit, integration, e2e as applicable)
- [ ] Code review approved
- [ ] Documentation complete
- [ ] No critical security vulnerabilities introduced

### Deliverable Success Criteria
- [ ] `phase-context.md` — Approved by stakeholder
- [ ] `requirements.md` — Complete with EARS-formatted acceptance criteria
- [ ] `design.md` — Architectural blueprint approved
- [ ] `tasks.md` — All tasks completed and verified

---

## 3. Scope Boundaries

### In Scope
- <Specific capability/feature 1>
- <Specific capability/feature 2>
- <Files/services/modules to be modified>

### Out of Scope
- <Explicitly excluded item 1>
- <Explicitly excluded item 2>
- <Deferred to future phase>

### Assumptions
- <Assumption about existing infrastructure/code>
- <Assumption about available resources/APIs>
- <Assumption about stakeholder availability>

---

## 4. Decision Points (Requires Human Input)

> **STOP** when you encounter these decisions. Present options with tradeoffs. Wait for human input before proceeding.

| ID | Decision | Options | Status | Human Choice | Rationale |
|----|----------|---------|--------|--------------|-----------|
| D1 | <Architecture choice> | <Option A / Option B / ...> | `PENDING` | | |
| D2 | <Technology choice> | <Option A / Option B / ...> | `PENDING` | | |
| D3 | <Scope question> | <Include / Exclude / Defer> | `PENDING` | | |
| D4 | <UX decision> | <Approach A / Approach B> | `PENDING` | | |

**Status values**: `PENDING` (awaiting human input) | `DECIDED` (choice made) | `DEFERRED` (pushed to future phase)

**When to add to this table:**
- Architecture choices (how components connect)
- UX decisions (what user sees/experiences)
- Scope changes (adding/removing features)
- Technology choices (which library/approach)
- Anything with multiple valid approaches where the "right" answer depends on human judgment

---

## 5. Delegation Plan

> This section defines which agent types are responsible for creating each phase document and their specific activities.
>
> **CRITICAL**: Each document exists to **validate assumptions** from earlier stages. The goal is to surface incorrect assumptions early — before they become expensive implementation mistakes. Every document should explicitly track which assumptions it validates and which remain unvalidated.

### 5.0 Pre-Document: INVESTIGATION-FINDINGS.md

**Lead Agent**: Explorer/Code Analysis Agent
**Status**: [ ] Not Started | [ ] In Progress | [ ] Draft Complete | [ ] Reviewed | [ ] Approved
**Purpose**: Ground subsequent documents in codebase reality by validating assumptions about what exists

#### Assumptions to Validate
| Assumption | Source | Status | Evidence |
|------------|--------|--------|----------|
| <"Service X can do Y"> | <phase_plan.md / input doc> | [ ] Validated / [ ] Invalidated | <File path, code snippet> |
| <"Pattern Z is already established"> | <stakeholder claim> | [ ] Validated / [ ] Invalidated | <Evidence> |

#### Investigation Tasks
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| <Service/Component 1> Analysis | Code Analysis Agent | [ ] | <What to analyze> |
| <Service/Component 2> Analysis | Code Analysis Agent | [ ] | <What to analyze> |
| Database/Schema Analysis | Code Analysis Agent | [ ] | Current structures, migration patterns |
| Shared Packages Analysis | Code Analysis Agent | [ ] | What's reusable, what needs extension |
| Config/Settings Pattern Analysis | Code Analysis Agent | [ ] | Environment variables, secrets |
| Test Infrastructure Analysis | Code Analysis Agent | [ ] | Existing test patterns, fixtures |
| <External Research 1> | Web Research Agent | [ ] | <Best practices, alternatives> |
| <External Research 2> | Web Research Agent | [ ] | <Technology comparison> |

#### Output Structure
The INVESTIGATION-FINDINGS.md should contain:
1. **Service-by-Service Analysis**: What exists, what can be reused, what needs modification
2. **Reuse Opportunities**: Specific code paths, functions, patterns to leverage
3. **Gap Analysis**: What's missing that must be built new
4. **Integration Points**: How new components connect to existing services
5. **Tech Decision Inputs**: Evidence for key technology choices
6. **Risk Discoveries**: Technical debt, constraints, potential blockers

**Parallelizable**: Yes — All investigation tasks can run concurrently

---

### 5.1 Document: phase-context.md

**Lead Agent**: Research/Exploration Agent
**Status**: [ ] Not Started | [ ] In Progress | [ ] Draft Complete | [ ] Reviewed | [ ] Approved
**Purpose**: Validate assumptions about business context, constraints, and stakeholder alignment

#### Assumptions to Validate
| Assumption | Source | Status | Evidence |
|------------|--------|--------|----------|
| <"This is the right problem to solve"> | <stakeholder> | [ ] Validated / [ ] Invalidated | <Stakeholder confirmation> |
| <"Constraint X applies"> | <phase_plan.md> | [ ] Validated / [ ] Invalidated | <Evidence> |

#### Investigation Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Codebase structure analysis | Explorer Agent | [ ] | Map relevant directories and files |
| Existing pattern identification | Code Analysis Agent | [ ] | Identify conventions to follow |
| Stakeholder context gathering | Research Agent | [ ] | Business domain and constraints |
| External documentation review | Web/Research Agent | [ ] | Relevant APIs, libraries, standards |

#### Drafting Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Outline creation | Planning Agent | [ ] | Section structure |
| Initial draft | Writing Agent | [ ] | Populate all sections |
| Technical accuracy check | Verification Agent | [ ] | Cross-reference with codebase |

#### Review Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Completeness review | Critique Agent | [ ] | All sections addressed |
| Stakeholder review | Human | [ ] | Business alignment |

**Parallelizable**: Yes — Investigation tasks can run concurrently

---

### 5.2 Document: requirements.md

**Lead Agent**: Requirements Agent
**Status**: [ ] Not Started | [ ] In Progress | [ ] Draft Complete | [ ] Reviewed | [ ] Approved
**Dependencies**: phase-context.md (blocking — must be approved first)
**Purpose**: Validate assumptions about user needs and what "done" looks like

#### Assumptions to Validate
| Assumption | Source | Status | Evidence |
|------------|--------|--------|----------|
| <"Users need feature X"> | <phase-context.md> | [ ] Validated / [ ] Invalidated | <User research, stakeholder input> |
| <"Acceptance criteria Y is achievable"> | <investigation findings> | [ ] Validated / [ ] Invalidated | <Technical feasibility check> |

#### Investigation Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| User story gathering | Research Agent | [ ] | From stakeholders/existing docs |
| Acceptance criteria research | Analysis Agent | [ ] | Define EARS-format criteria |
| Non-functional requirements | Research Agent | [ ] | Performance, security, compliance |
| Constraint identification | Code Analysis Agent | [ ] | Technical limitations |

#### Drafting Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| User stories drafting | Writing Agent | [ ] | "As a... I want... So that..." |
| EARS criteria formatting | Writing Agent | [ ] | WHEN/IF/SHALL/WHERE format |
| Requirements prioritization | Planning Agent | [ ] | MoSCoW or similar |

#### Review Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Feasibility check | Code Analysis Agent | [ ] | Can codebase support this? |
| Completeness review | Critique Agent | [ ] | No gaps in requirements |
| Stakeholder approval | Human | [ ] | Business sign-off |

**Parallelizable**: Partially — User story research can begin during context finalization

---

### 5.3 Document: design.md

**Lead Agent**: Architecture Agent
**Status**: [ ] Not Started | [ ] In Progress | [ ] Draft Complete | [ ] Reviewed | [ ] Approved
**Dependencies**: requirements.md (blocking — must be approved first)
**Purpose**: Validate assumptions about technical feasibility and integration with existing systems

#### Assumptions to Validate
| Assumption | Source | Status | Evidence |
|------------|--------|--------|----------|
| <"Architecture approach A will work"> | <requirements.md> | [ ] Validated / [ ] Invalidated | <Prototype, POC, analysis> |
| <"API contract fits existing patterns"> | <investigation findings> | [ ] Validated / [ ] Invalidated | <Pattern comparison> |
| <"Integration point X is compatible"> | <codebase analysis> | [ ] Validated / [ ] Invalidated | <Interface analysis> |

#### Investigation Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Existing architecture analysis | Code Analysis Agent | [ ] | Current patterns and structures |
| Interface inventory | Explorer Agent | [ ] | Existing APIs and contracts |
| Integration point mapping | Code Analysis Agent | [ ] | Service boundaries |
| Technology assessment | Research Agent | [ ] | Libraries, frameworks to use |

#### Drafting Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Architecture diagrams | Design Agent | [ ] | Component relationships |
| Interface definitions | Writing Agent | [ ] | Types, schemas, contracts |
| API specifications | Writing Agent | [ ] | Endpoints, payloads |
| Data model design | Design Agent | [ ] | Schema changes |

#### Review Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Pattern consistency | Code Review Agent | [ ] | Follows existing conventions |
| Security review | Security Agent | [ ] | No vulnerabilities introduced |
| Critique and feedback | Critique Agent | [ ] | Constructive improvements |
| Technical approval | Human/Lead Agent | [ ] | Architecture sign-off |

**Parallelizable**: No — Requires finalized requirements

---

### 5.4 Document: tasks.md

**Lead Agent**: Planning Agent
**Status**: [ ] Not Started | [ ] In Progress | [ ] Draft Complete | [ ] Reviewed | [ ] Approved
**Dependencies**: design.md (blocking — must be approved first)
**Purpose**: Validate assumptions about implementation path, task ordering, and effort

#### Assumptions to Validate
| Assumption | Source | Status | Evidence |
|------------|--------|--------|----------|
| <"Task order X→Y→Z is correct"> | <design.md> | [ ] Validated / [ ] Invalidated | <Dependency analysis> |
| <"Task A is appropriately sized"> | <design complexity> | [ ] Validated / [ ] Invalidated | <Decomposition check> |
| <"No hidden dependencies"> | <design.md> | [ ] Validated / [ ] Invalidated | <Cross-reference with codebase> |

#### Drafting Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Task decomposition | Planning Agent | [ ] | Break design into work items |
| Dependency mapping | Planning Agent | [ ] | Critical path identification |
| Test task creation | Planning Agent | [ ] | Unit, integration, e2e tests |
| Milestone definition | Planning Agent | [ ] | Demo/integration points |

#### Review Phase
| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Feasibility assessment | Implementation Agent | [ ] | Tasks are achievable |
| Completeness check | Critique Agent | [ ] | Nothing missed from design |
| Effort validation | Human/Lead Agent | [ ] | Reasonable scope |

**Parallelizable**: No — Requires finalized design

---

### 5.5 Critical Pre-Work: Analyze Input Documents (If Applicable)

> **When to Use**: If there are existing architecture proposals, RFCs, vision documents, or stakeholder specifications that should inform this phase, analyze them BEFORE writing phase documents. This prevents blind adoption of proposals that may not fit your actual codebase or constraints.

**Lead Agent**: Architecture Analysis Agent
**Status**: [ ] Not Started | [ ] In Progress | [ ] Analysis Complete | [ ] Decisions Made
**Purpose**: Extract value from input documents while identifying what applies to your context

#### Evaluation Tasks

| Task | Agent Type | Status | Output |
|------|------------|--------|--------|
| Read & Summarize input document(s) | Research Agent | [ ] | Executive summary of proposals |
| Validate "leverage existing" claims | Code Analysis Agent | [ ] | Which claims are accurate vs aspirational? |
| Evaluate proposed approaches | Architecture Agent | [ ] | Do proposals fit our patterns? |
| Compare to existing implementation | Analysis Agent | [ ] | Do proposals match frontend/API expectations? |
| Identify Phase 1 vs Future scope | Planning Agent | [ ] | What's MVP vs deferred? |

#### Decision Points to Document

After analysis, record these decisions:

| Decision Point | Options Considered | Input Doc Recommendation | Our Decision | Rationale |
|----------------|-------------------|--------------------------|--------------|-----------|
| <Decision 1> | <Options> | <What input doc says> | TBD | |
| <Decision 2> | <Options> | <What input doc says> | TBD | |

#### Output: Architecture Decision Record (ADR)

Produce a section in `INVESTIGATION-FINDINGS.md` titled "Input Document Analysis" containing:

1. **Executive Summary**: What the input document proposes
2. **Validated Assumptions**: Which claims match our codebase
3. **Invalidated Assumptions**: Which claims don't match reality
4. **Adopted Proposals**: What we're taking as-is
5. **Modified Proposals**: What we're adapting
6. **Rejected Proposals**: What we're not doing (with rationale)
7. **Deferred Proposals**: What's out of this phase's scope
8. **Open Questions**: Unresolved issues needing stakeholder input

---

### 5.6 Document Synchronization Protocol

> **CRITICAL**: This section defines when and how to synchronize decisions across all phase documents. Document drift causes implementation errors and wasted effort.

#### When to Synchronize

Document synchronization is **MANDATORY** at these points:

| Trigger | Description | Example |
|---------|-------------|---------|
| **Post-Clarification** | After resolving ambiguities or contradictions | Stakeholder clarifies API design |
| **Post-Review** | After stakeholder feedback changes scope/approach | Human rejects design, new direction chosen |
| **Pre-Gate** | Before passing a quality gate | Ensure all docs consistent before approval |
| **Post-Milestone** | After completing implementation milestone | Lessons learned may require doc updates |
| **Architecture Change** | When fundamental decisions change | New service added, package restructured |

#### Synchronization Scope

When synchronizing, check each document for alignment:

| Document | Check For |
|----------|-----------|
| **phase_plan.md** | Decision Log updated, Scope Boundaries accurate, Progress Checkpoints current |
| **requirements.md** | User stories reflect current scope, acceptance criteria match design decisions |
| **design.md** | Architecture diagrams accurate, API specs match requirements, schemas consistent |
| **tasks.md** | Tasks reflect current design, no orphaned tasks, new tasks added for new scope |
| **INVESTIGATION-FINDINGS.md** | Still accurate or needs addendum for new findings |

#### Synchronization Checklist Template

Use this checklist after any major decision or change:

```markdown
## Document Sync: [Trigger Description]
Date: YYYY-MM-DD
Trigger: [What caused this sync]

### Changes to Propagate
- [ ] Change 1: [description]
- [ ] Change 2: [description]

### Documents Updated
- [ ] phase_plan.md — Decision Log, Scope, Checkpoints
- [ ] requirements.md — User stories, acceptance criteria
- [ ] design.md — Architecture, APIs, schemas
- [ ] tasks.md — Task list, dependencies

### Verification
- [ ] All documents internally consistent
- [ ] No contradictions between documents
- [ ] Decision Log captures rationale
```

---

### 5.7 Milestone-Level Research Protocol

> **Investigation is not a one-time event.** The codebase evolves during implementation. Each milestone deserves focused research before implementation begins.

**Purpose**: Ensure each milestone builds on current codebase state, not stale investigation findings.

#### Per-Milestone Research Delegation

For each milestone in `tasks.md`, delegate research before implementation:

| Milestone | Research Agent | Research Questions | Gate |
|-----------|---------------|-------------------|------|
| Milestone 1 | Explorer/Code Analysis | Initial investigation findings still valid? | Pre-M1 Gate |
| Milestone 2 | Explorer/Code Analysis | What did M1 create that M2 can reuse? New patterns? | Pre-M2 Gate |
| Milestone 3 | Explorer/Code Analysis | What did M1+M2 create? Any refactoring opportunities? | Pre-M3 Gate |
| ... | ... | ... | ... |

#### Milestone Research Questions Template

Before each milestone, the research agent must answer:

1. **Current State**: What exists now in the codebase relevant to this milestone?
2. **Prior Milestone Output**: What was created in previous milestones that we can leverage?
3. **Pattern Compliance**: What patterns were established that we must follow?
4. **Duplication Risk**: Does similar functionality already exist? (Explicit codebase search required)
5. **Assumption Drift**: Have any assumptions from `INVESTIGATION-FINDINGS.md` been invalidated?

#### Milestone Research Output

Each milestone research produces a brief addendum (can be inline in `tasks.md` or separate):

```markdown
## Milestone N Pre-Implementation Research

**Date**: YYYY-MM-DD
**Agent**: <identifier>

### Reuse Opportunities
- <utility/pattern from prior milestone to leverage>

### New Patterns to Follow
- <convention established in prior milestones>

### Duplication Check
- Searched for: <search terms>
- Found: <existing implementations, if any>
- Decision: <reuse existing | build new with justification>

### Assumption Status
- [ ] All relevant assumptions from INVESTIGATION-FINDINGS.md still valid
- Invalidated: <list any, with evidence>
```

#### Orchestrator Responsibility

The orchestrator **gates implementation on milestone research completion**:

1. Before Milestone N implementation begins, verify Pre-MN Research is complete
2. Review research findings for any scope/design impacts
3. Trigger Document Synchronization if assumptions invalidated
4. Only then delegate implementation tasks to Implementation Agent

---

## 6. Parallelization Strategy

> Visual representation of concurrent work streams and dependencies.

```
Timeline: ─────────────────────────────────────────────────────────────────────►

Stream A: [Codebase Investigation]──┬──[Context Drafting]──[Context Review]
                                    │
Stream B: [External Research]───────┘
                                              │
                                              ▼
Stream C:                           [Req Investigation]──[Req Drafting]──[Req Review]
                                                                              │
                                                                              ▼
Stream D:                                                    [Design Investigation]──[Design Draft]──[Review]
                                                                                                        │
                                                                                                        ▼
Stream E:                                                                                    [Tasks Draft]──[Review]
```

### Parallel Opportunities
- <Investigation tasks that can run concurrently>
- <Independent research streams>
- <Review tasks that don't block each other>

### Sequential Dependencies (Critical Path)
1. `phase-context.md` approval → unlocks requirements work
2. `requirements.md` approval → unlocks design work
3. `design.md` approval → unlocks task breakdown
4. `tasks.md` approval → unlocks implementation

---

## 7. Quality Gates

> Checkpoints that must be passed before proceeding. Each gate requires explicit sign-off.

### Gate 0: Investigation Complete
- [ ] All codebase analysis tasks complete
- [ ] All external research tasks complete
- [ ] Input documents analyzed (if applicable) with ADR section
- [ ] INVESTIGATION-FINDINGS.md drafted and reviewed
- [ ] Key technical decisions have evidence
- [ ] **All codebase assumptions validated** (no unvalidated assumptions remain)
- **Approver**: Orchestrator Agent / Human
- **Date Passed**: ___________
- **Invalidated Assumptions**: <List any assumptions that were proven false>

### Gate 1: Context Approved
- [ ] All investigation complete
- [ ] phase-context.md reviewed and approved
- [ ] Stakeholder alignment confirmed
- [ ] **All business/constraint assumptions validated**
- **Approver**: <Human/Lead Agent>
- **Date Passed**: ___________
- **Invalidated Assumptions**: <List any assumptions that were proven false>

### Gate 2: Requirements Approved
- [ ] All user stories complete
- [ ] Acceptance criteria in EARS format
- [ ] requirements.md reviewed and approved
- [ ] **All user need assumptions validated** (stakeholder confirmed)
- [ ] **Technical feasibility of requirements confirmed** against investigation findings
- **Approver**: <Human/Lead Agent>
- **Date Passed**: ___________
- **Invalidated Assumptions**: <List any assumptions that were proven false>

### Gate 3: Design Approved
- [ ] Architecture documented
- [ ] Interfaces defined
- [ ] design.md reviewed and approved
- [ ] **All technical feasibility assumptions validated**
- [ ] **Integration compatibility confirmed** against codebase
- [ ] No contradictions with investigation findings or requirements
- **Approver**: <Human/Lead Agent>
- **Date Passed**: ___________
- **Invalidated Assumptions**: <List any assumptions that were proven false>

### Gate 4: Tasks Approved
- [ ] All tasks broken down
- [ ] Dependencies mapped
- [ ] tasks.md reviewed and approved
- [ ] **Task ordering assumptions validated** (no circular or missing dependencies)
- [ ] **All tasks traceable** to design.md components
- **Approver**: <Human/Lead Agent>
- **Date Passed**: ___________
- **Invalidated Assumptions**: <List any assumptions that were proven false>

---

## 8. Context Persistence Strategy

> Mechanisms to maintain alignment across context compactions and session boundaries.

### Goal Anchors
Every sub-document and agent output must reference:
- **Primary Objective**: <Copy from Section 1>
- **Success Criteria**: <Link to Section 2>
- **Scope Boundaries**: <Link to Section 3>

### Progress Checkpoints
Update this section as work progresses:

| Checkpoint | Status | Date | Agent/Human | Notes |
|------------|--------|------|-------------|-------|
| Phase plan created | ✅ | <date> | <who> | Initial plan |
| Context investigation started | ⬜ | | | |
| Context draft complete | ⬜ | | | |
| Context approved (Gate 1) | ⬜ | | | |
| Requirements investigation started | ⬜ | | | |
| Requirements draft complete | ⬜ | | | |
| Requirements approved (Gate 2) | ⬜ | | | |
| Design investigation started | ⬜ | | | |
| Design draft complete | ⬜ | | | |
| Design approved (Gate 3) | ⬜ | | | |
| Tasks draft complete | ⬜ | | | |
| Tasks approved (Gate 4) | ⬜ | | | |
| **Phase Complete** | ⬜ | | | |

### Decision Log
Record key decisions for future reference:

| Decision | Rationale | Date | Made By |
|----------|-----------|------|---------|
| <decision 1> | <why> | <date> | <who> |
| <decision 2> | <why> | <date> | <who> |

### Handoff Summaries
When transitioning between agents or sessions, update this section:

**Last Session Summary** (update after each session):
```
Date: <YYYY-MM-DD>
Agent/Human: <identifier>
Work Completed:
  - <Completed task 1>
  - <Completed task 2>
  - <Document drafted/updated>

Key Decisions Made:
  - <Decision 1 with brief rationale>
  - <Decision 2 with brief rationale>

Next Steps:
  - <What the next agent should do first>
  - <What needs human review>
  - <Upcoming quality gate>

Blockers: <Any issues requiring resolution, or "None">
```

**Previous Session Summaries** (keep the last 2-3 for context):
```
Date: <previous date>
Agent/Human: <identifier>
Work Completed: <summary>
Next Steps: <what was handed off>
```

---

## 9. Risk Mitigation

### Identified Risks

| Risk | Likelihood | Impact | Mitigation Strategy |
|------|------------|--------|---------------------|
| Context loss mid-phase | Medium | High | Use this document as recovery anchor; checkpoints updated frequently |
| Agent produces incorrect output | Medium | Medium | Quality gates require review; fact-checking against codebase |
| Blocking dependency not met | Low | High | Identify blockers early; escalate to human |
| Scope creep | Medium | Medium | Strict scope boundaries in Section 3; reject out-of-scope work |
| <Custom risk> | <L/M/H> | <L/M/H> | <strategy> |

### Recovery Procedures

**If context is lost**:
1. Read this `phase_plan.md` document first
2. Check Progress Checkpoints (Section 8) for current state
3. Read the Handoff Summary for last session context
4. Resume from the last incomplete checkpoint

**If an agent fails**:
1. Note the failure in Decision Log
2. Retry with same agent or escalate to human
3. Do not proceed past quality gate until resolved

**If requirements change**:
1. Update Scope Boundaries (Section 3) with changes
2. Re-evaluate affected documents
3. Mark impacted quality gates as needing re-review

---

## 10. Agent Instructions

> Specific guidance for agents executing this plan.

### Orchestrator Agent: You Own This Plan

**This document is your persistent brain.** You don't just follow it — you own it.

**Ownership means:**

1. **Always Start Here**: At every session start, context recovery, or resumption — read this document first. It is your north star. If you don't know what to do, the answer is here.

2. **Keep It Current**: Update immediately when:
   - A decision is made → add to Decision Log
   - Work is completed → update Progress Checkpoints
   - An assumption is invalidated → record it, trigger sync
   - Scope changes → update Scope Boundaries
   - A session ends → write Handoff Summary

3. **Think in Ramifications**: Every change ripples. Ask: "What else does this affect?"
   - Scope change? → requirements, design, tasks need review
   - Assumption invalidated? → trace downstream documents
   - Architecture decision? → full document sync may be needed

4. **Maintain Coherence**: You are responsible for ensuring all phase documents stay consistent. If you notice drift between documents, stop and synchronize before proceeding.

5. **Proactive Stewardship**: Don't wait to be told. If checkpoints are stale, update them. If the Decision Log is incomplete, complete it. If documents are drifting, sync them.

6. **Maintain `phases-status.md`**: You are responsible for the project-level phase tracker at `development-phases/phases-status.md`. Update it when:
   - Creating this phase → add entry with status `planned`
   - Starting implementation → change status to `in_progress`
   - Completing the phase → change status to `done`
   - Discovering unfinished work → add to Unfinished Indicators section

**A stale plan is a dangerous plan. A neglected plan leads to wasted work.**

---

### For All Agents
- Always reference this `phase_plan.md` at session start
- Update Progress Checkpoints after completing significant work
- Add entries to Decision Log for any non-trivial choices
- Write a Handoff Summary before ending a session
- Do not proceed past a quality gate without explicit approval
- **Actively validate assumptions** — don't just document, verify against evidence
- **Surface invalidated assumptions immediately** — they may require document sync

### For Investigation Agents
- Focus on facts and evidence from the codebase
- Document file paths and line numbers for key findings
- Flag any discoveries that affect scope
- **Primary job is assumption validation** — check claims in phase_plan.md and input docs against reality
- When an assumption is invalidated, record: what was assumed, what was found, evidence location
- Don't assume "it probably works" — verify with code inspection or tests

### For Drafting Agents
- Follow existing templates in `development-phases/templates/`
- Reference codebase patterns and conventions
- Include links/references to source material

### For Review Agents
- Check against Success Criteria (Section 2)
- Verify alignment with Scope Boundaries (Section 3)
- Provide specific, actionable feedback

---

## 11. Appendix

### Related Documents

**Ground Truth Documents** (Authoritative sources that define requirements):
- <Actual API contracts, data samples, existing implementations>
- <Frontend designs that backend must support>
- <Database schemas, deployed infrastructure>

**Input/Reference Documents** (Proposals needing critical analysis before adoption):
- <Architecture proposals, RFCs, vision documents>
- <Stakeholder specifications that may not reflect reality>
- <External documentation, best practice guides>

**Output Documents** (Created by this phase):
- `INVESTIGATION-FINDINGS.md` — Codebase analysis results
- `phase-context.md` — Phase rationale and constraints
- `requirements.md` — User stories and acceptance criteria
- `design.md` — Technical architecture blueprint
- `tasks.md` — Implementation checklist

### Existing Codebase Entry Points
| Component | Path | Purpose |
|-----------|------|---------|
| <Service 1> | `services/<name>/` | <What it does> |
| <Service 2> | `services/<name>/` | <What it does> |
| <Shared Packages> | `packages/` | <Reusable libraries> |

### External References
- <Link to relevant documentation>
- <Link to design assets>
- <Link to stakeholder communications>

### Glossary
| Term | Definition |
|------|------------|
| <term> | <definition> |
| ADR | Architecture Decision Record — documents a significant architectural decision with context and rationale |

---

*This document is the single source of truth for orchestrating Phase XX. All agents and humans working on this phase should consult this document first. When context is lost, start here.*
