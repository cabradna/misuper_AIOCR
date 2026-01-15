## Development Methodology

This project follows a structured **4-Phase Development Methodology** that ensures systematic, well-documented, and robust development processes. For non-trivial work—especially in autonomous agentic coding scenarios—**Phase 0: Orchestration Planning** precedes all other phases to enable long-horizon task management, iterative refinement, and cross-session alignment.

### Iterative Planning Philosophy

Software engineering is inherently iterative. The right answer to one part of a problem may not emerge until progress has been made on other parts. This methodology embraces iteration through:

1. **Discovery-Driven Planning**: Investigation informs documentation. Later discoveries may require revising earlier documents.
2. **Document Synchronization**: When decisions change, all affected documents must be updated to maintain consistency.
3. **Progressive Refinement**: The `phase_plan.md` evolves throughout the phase as understanding deepens.
4. **Feedback Loops**: Quality gates create natural reflection points where direction can be adjusted.
5. **Assumption Validation**: Each document exists to check assumptions from earlier stages — surfacing errors early when change is cheap.

The methodology is NOT a waterfall where each document is written once and frozen. Instead, think of it as a **directed graph with feedback edges**:

```
                 ┌────────────────────────────────────────────┐
                 │                                            │
                 ▼                                            │
┌─────────┐   ┌──────────┐   ┌────────────────┐   ┌─────────┐ │  ┌─────────┐   ┌─────────┐
│ phase   │──►│ INVESTI- │──►│ phase-context  │──►│ require │─┼─►│ design  │──►│ tasks   │
│ _plan   │   │ GATION   │   │     .md        │   │ ments   │ │  │  .md    │   │  .md    │
└─────────┘   └──────────┘   └────────────────┘   └─────────┘ │  └─────────┘   └─────────┘
     ▲                                                        │       │             │
     │                                                        │       │             │
     └────────────────────────────────────────────────────────┴───────┴─────────────┘
                              SYNCHRONIZATION PROTOCOL
```

When a clarification, review, or implementation discovery requires a change, the **Document Synchronization Protocol** (Section 4.6 in `phase_plan.md`) ensures all documents are updated consistently.

### Assumption Validation Chain

Each document serves as a checkpoint to validate assumptions from earlier stages. **The purpose of writing these documents is not just to produce artifacts — it's to surface incorrect assumptions before they become expensive implementation mistakes.**

| Document | Validates Assumptions About | Key Questions to Answer |
|----------|----------------------------|------------------------|
| **INVESTIGATION-FINDINGS.md** | Codebase reality | "Does X actually exist? Can we reuse Y? What patterns are already established?" |
| **phase-context.md** | Business context, constraints | "Is this the right problem to solve? What are the real constraints? Who are the stakeholders?" |
| **requirements.md** | User needs, acceptance criteria | "What do users actually need? What does 'done' look like? Are these requirements achievable?" |
| **design.md** | Technical feasibility, integration | "Will this architecture work? Do the APIs fit existing patterns? Are there hidden dependencies?" |
| **tasks.md** | Implementation path, effort | "Is this the right order? Are tasks appropriately sized? Have we missed anything?" |

**When an assumption is invalidated:**
1. Document the invalidation in the Decision Log with evidence
2. Trace which downstream documents are affected
3. Trigger the Document Synchronization Protocol
4. Update affected documents before proceeding
5. Re-validate at the next quality gate

**Assumption Inheritance**: Each document inherits assumptions from its predecessors. If `requirements.md` assumes "the ingestion service can process PDFs" but `INVESTIGATION-FINDINGS.md` never validated this, that assumption is **unvalidated** and risky. The investigation phase exists precisely to ground subsequent documents in codebase reality.

### Why Investigation Must Precede Implementation

**The cost of being wrong scales exponentially with how late you discover it.**

A wrong assumption discovered during investigation costs minutes to correct — you simply update your notes. The same wrong assumption discovered during implementation costs hours or days — you must undo work, refactor code, and potentially redesign. Discovered in production? Days to weeks, plus user impact.

```
Cost of Correction:

Investigation:    █
Requirements:     ██
Design:           ████
Implementation:   ████████████████
Production:       ████████████████████████████████████████████████
```

**You cannot design what you do not understand.** Every codebase has:
- Patterns that aren't documented
- Constraints that aren't obvious
- Capabilities that aren't advertised
- Technical debt that isn't visible

Guessing about these leads to designs that fight the codebase instead of flowing with it. Investigation reveals the grain of the wood before you start carving.

**The phase plan should explicitly plan multiple investigative steps.** A single "investigate the codebase" task is insufficient. Break investigation into specific questions:

| Bad (Vague) | Good (Specific) |
|-------------|-----------------|
| "Investigate the codebase" | "Can ingestion-service process PDFs? Check `services/ingestion-service/src/` for file handlers" |
| "Research options" | "Compare LlamaParse vs Gemini multimodal: cost per 1000 pages, accuracy on tables, integration complexity" |
| "Understand the architecture" | "How does web-bff authenticate requests to langgraph-service? Trace the auth flow." |

Each specific question produces a specific answer with evidence. Vague investigation produces vague understanding and unvalidated assumptions.

**Do not guess. Investigate.**

When you find yourself writing "probably," "should work," or "I assume" — stop. That's a signal to investigate, not to proceed. The phase plan exists to make space for this investigation before any code is written.

### Core Development Values

These values are non-negotiable and must be enforced at every quality gate — both before and after each milestone:

| Value | Definition | Enforcement |
|-------|------------|-------------|
| **Reliability** | Code works correctly, handles edge cases, doesn't break existing functionality | Tests pass, error handling present, no regressions |
| **Synergy** | Builds on what exists; uses established patterns; leverages prior milestone work | Pre-implementation research identifies reuse opportunities |
| **Precision** | Does exactly what's needed — no more, no less | Implementation matches design spec; no scope creep |
| **Accuracy** | Implements the design correctly; behavior matches requirements | Acceptance criteria verified |
| **No Duplication** | Never build what already exists; search before implementing | Codebase search mandatory before new implementations |
| **No Overengineering** | Simplest solution that satisfies requirements; no speculative generality | Code review rejects unnecessary abstraction |
| **No Bloat** | Every line serves a purpose; delete dead code; no "just in case" additions | Post-implementation review removes unused code |

**Enforcement mechanisms:**
- Pre-implementation gates check for synergy and duplication
- Post-implementation gates check for bloat and overengineering
- Code review explicitly validates against these values
- Violations require justification in Decision Log

### Milestone-Level Research Protocol

**Investigation is not a one-time event.** The initial `INVESTIGATION-FINDINGS.md` captures the codebase state at phase start, but the codebase evolves during implementation. Code written in Milestone 1 changes what's possible in Milestone 2. Without milestone-scoped research, you risk:

- **Duplication**: Building something that Milestone 1 just created
- **Missed synergy**: Not leveraging utilities or patterns established in prior milestones
- **Stale assumptions**: Acting on investigation findings that no longer reflect reality

**Each milestone deserves its own focused research before implementation:**

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│ Milestone 1 │───►│ Milestone 2 │───►│ Milestone 3 │
└─────────────┘    └─────────────┘    └─────────────┘
       │                  │                  │
       ▼                  ▼                  ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Research   │    │  Research   │    │  Research   │
│  (initial)  │    │ (M1 aware)  │    │(M1+M2 aware)│
└─────────────┘    └─────────────┘    └─────────────┘
```

**Milestone research must answer:**

1. **What exists now?** — Search the current codebase, including code from previous milestones
2. **What can we reuse?** — Utilities, patterns, components created earlier in this phase
3. **What patterns are established?** — Conventions set by prior milestones that we should follow
4. **Are we about to duplicate?** — Explicit search for similar functionality before implementing
5. **Has anything changed?** — Decisions, constraints, or context that evolved since phase start

**Delegation**: Milestone research should be delegated to Explorer/Code Analysis subagents before implementation agents begin work. The orchestrator gates implementation on research completion.

---

### Phase 0: Orchestration Planning Phase (Recommended for Non-Trivial Work)

**Objective**: Establish a durable execution plan for orchestrator agents managing long-horizon, multi-session development tasks

**When to Use**: Invoke Phase 0 for any non-trivial work. Specific indicators:
- The phase involves substantial complexity requiring multiple sub-agents or parallel work streams
- Work may span multiple sessions, context compactions, or handoffs between agents/humans
- An orchestrator agent needs a persistent "north star" document to maintain alignment
- Delegation of specialized tasks (research, drafting, reviewing) to sub-agents is anticipated
- There are existing architecture documents, proposals, or RFCs that need critical analysis before adoption
- The right approach isn't obvious upfront and will emerge through investigation
- Multiple stakeholders need visibility into progress and decisions

**Purpose and Rationale**:
In highly autonomous agentic coding, orchestrator agents manage complex workflows that may exceed single-session context limits. The `phase_plan.md` document serves as:
1. **Persistent Memory**: Survives context compaction and session termination/resumption
2. **Delegation Blueprint**: Specifies which sub-agents handle which document creation tasks
3. **Alignment Anchor**: High-level goals and success criteria keep all agents aligned even after losing conversational context
4. **Parallelization Strategy**: Identifies independent work streams for concurrent execution

**Agent Ownership of phase_plan.md**:

The orchestrator agent doesn't just *follow* the phase plan — it **owns** it. Ownership means:

1. **Always Start Here**: At every session start or context recovery, read `phase_plan.md` first. It is the north star.

2. **Keep It Current**: The phase plan is a living document. When decisions are made, assumptions invalidated, or scope changes — update the plan immediately. A stale plan is a dangerous plan.

3. **Think in Ramifications**: Every decision has downstream effects. When you update one thing, ask: "What else does this affect?"
   - A scope change affects requirements, design, and tasks
   - An invalidated assumption may require document sync
   - A new decision must be logged with rationale

4. **Maintain Coherence**: You are responsible for ensuring all phase documents remain consistent with each other and with the plan. If you notice drift, trigger the Document Synchronization Protocol.

5. **Proactive Stewardship**: Don't wait to be told. If you see that Progress Checkpoints are stale, update them. If you see that the Decision Log is missing entries, add them. If you see that a Handoff Summary is needed, write it.

The phase plan is not bureaucracy — it is your persistent brain across sessions. Treat it as such.

**Process**:
1. Define high-level phase objectives and measurable success criteria
2. Identify the scope of investigation required (codebase analysis, external research, stakeholder input)
3. Design the delegation strategy for creating Phase 1-3 documents (context, requirements, design, tasks)
4. Map agent capabilities to specific tasks (investigation, drafting, reviewing, etc.)
5. Establish quality gates and handoff protocols between agents
6. Generate a `phase_plan.md` document containing:

   - **Phase Objectives**: Clear, measurable goals that define success
   - **Success Criteria**: Verifiable conditions that must be met for phase completion
   - **Scope Boundaries**: What is explicitly in/out of scope
   - **Delegation Plan**: Assignment of document creation to specific agent types
   - **Agent Task Matrix**: Mapping of activities to agent specializations
   - **Parallelization Strategy**: Independent vs. sequential work streams
   - **Quality Gates**: Review and approval checkpoints
   - **Context Persistence Strategy**: How to maintain alignment across sessions
   - **Risk Mitigation**: Handling agent failures, context loss, or blocking dependencies

**Agent Task Taxonomy**:

The following task categories should be assigned to appropriate agents based on their capabilities:

| Task Category | Description | Typical Agent Profile |
|--------------|-------------|----------------------|
| **Codebase Investigation** | Exploring file structure, dependencies, patterns | Explorer/Research Agent |
| **Code Investigation** | Deep analysis of specific implementations, logic flows | Code Analysis Agent |
| **Context Gathering** | Collecting domain knowledge, stakeholder requirements, external docs | Research/Web Agent |
| **Summarization** | Condensing findings into actionable insights | Synthesis Agent |
| **Outlining** | Creating document structure and section scaffolds | Planning Agent |
| **Drafting** | Writing initial document content | Writing Agent |
| **Proofreading** | Checking grammar, clarity, consistency | Review Agent |
| **Editing** | Refining content, improving structure | Editorial Agent |
| **Fact Checking** | Verifying technical accuracy against codebase/docs | Verification Agent |
| **Code Writing** | Implementing features, fixes, tests | Implementation Agent |
| **Code Reviewing** | Analyzing code for quality, security, patterns | Review Agent |
| **Critiquing** | Providing constructive feedback on documents/code | Critique Agent |

**Delegation Plan Structure**:

```markdown
## Delegation Plan

### Document: phase-context.md
- **Lead Agent**: Research Agent
- **Investigation Phase**:
  - Codebase Investigation Agent → file structure, existing patterns
  - Context Gathering Agent → business domain, stakeholder needs
- **Drafting Phase**: Writing Agent with research context
- **Review Phase**: Critique Agent + Human Stakeholder
- **Parallelizable**: Yes (investigation tasks can run concurrently)

### Document: requirements.md
- **Lead Agent**: Requirements Agent
- **Dependencies**: phase-context.md (blocking)
- **Investigation Phase**: User story gathering, acceptance criteria research
- **Drafting Phase**: Requirements Writing Agent
- **Review Phase**: Fact Checking Agent (verify against codebase capabilities)
- **Parallelizable**: Partially (can start user story research during context finalization)

### Document: design.md
- **Lead Agent**: Architecture Agent
- **Dependencies**: requirements.md (blocking)
- **Investigation Phase**: Code Investigation Agent → existing architecture analysis
- **Drafting Phase**: Design Writing Agent
- **Review Phase**: Code Review Agent + Critique Agent
- **Parallelizable**: No (requires finalized requirements)

### Document: tasks.md
- **Lead Agent**: Planning Agent
- **Dependencies**: design.md (blocking)
- **Drafting Phase**: Task Planning Agent
- **Review Phase**: Implementation Agent (feasibility check)
- **Parallelizable**: No (requires finalized design)
```

**Parallelization Strategy Example**:

```
Timeline: ────────────────────────────────────────────────────────►

Stream A (Context):     [Codebase Investigation]──[Drafting]──[Review]
                              │
Stream B (Research):    [External Context Gathering]────────────┘
                              │
Stream C (Requirements):      └──[User Story Research]──[Drafting]──[Review]
                                                              │
Stream D (Design):                                            └──[Arch Analysis]──[Drafting]
```

**Context Persistence Mechanisms**:

To maintain alignment across context compactions or session boundaries:
1. **Goal Anchors**: Every sub-document references back to phase_plan.md objectives
2. **Progress Checkpoints**: Mark completed milestones in phase_plan.md itself
3. **Decision Log**: Record key decisions with rationale for future reference
4. **Handoff Summaries**: Each agent produces a summary for the next agent in the chain
5. **Verification Hooks**: Success criteria that can be programmatically checked

**Pre-Work Investigation (INVESTIGATION-FINDINGS.md)**:

Before writing any phase documents (context, requirements, design, tasks), conduct a structured investigation phase:

1. **Codebase Analysis**: Explore existing services, patterns, and conventions
2. **Input Document Analysis**: If there are existing architecture proposals, RFCs, or vision documents:
   - Read and summarize the proposals
   - Validate claims against actual codebase ("Does this assumption hold?")
   - Identify which proposals to adopt, modify, reject, or defer
   - Record decisions in an Architecture Decision Record (ADR) section
3. **Research Tasks**: External research on technologies, best practices, alternatives
4. **Gap Analysis**: What exists vs. what must be built

This investigation produces `INVESTIGATION-FINDINGS.md` — a durable artifact that informs all subsequent documents. Without investigation, agents risk making decisions in a vacuum.

**Document Synchronization Protocol**:

Software engineering is iterative. Later discoveries often require updating earlier decisions. The Document Synchronization Protocol defines when and how to synchronize:

| Trigger | Description | Action |
|---------|-------------|--------|
| **Post-Clarification** | After resolving ambiguities or contradictions | Propagate decisions to all affected documents |
| **Post-Review** | After stakeholder feedback changes scope/approach | Update scope boundaries, affected requirements/design |
| **Pre-Gate** | Before passing a quality gate | Verify all documents are internally consistent |
| **Post-Milestone** | After completing implementation milestone | Incorporate lessons learned, update docs if needed |
| **Architecture Change** | When fundamental decisions change | Full document sync across all artifacts |

After any sync trigger, use this checklist:
- [ ] `phase_plan.md` — Decision Log updated, Scope Boundaries accurate, Progress Checkpoints current
- [ ] `requirements.md` — User stories reflect current scope, acceptance criteria match decisions
- [ ] `design.md` — Architecture diagrams accurate, API specs match requirements
- [ ] `tasks.md` — Tasks reflect current design, no orphaned tasks, new tasks added for new scope

**Ground Truth vs. Reference Documents**:

Distinguish between document types in the Appendix:
- **Ground Truth Documents**: Authoritative sources that define requirements (e.g., actual API contracts, data samples)
- **Input/Reference Documents**: Proposals, vision docs, RFCs that need critical analysis before adoption

Never blindly adopt reference documents. Each proposal must be validated against the actual codebase and constraints.

**Deliverable**: `phase_plan.md` — An orchestration blueprint that enables autonomous agents to execute complex, multi-session development phases while maintaining strategic alignment

**Review Criteria**: Phase plan must be approved by human stakeholder or lead agent before spawning sub-agents. Plan should be revisited if significant scope changes occur.

---

### Phase 1: Requirements Phase
**Objective**: Establish clear, shared understanding of what needs to be built

**Process**:
1. Begin with a natural language description of the desired feature or functionality
2. Generate a `requirements.md` document containing:
   - **User Stories**: Written from the end-user perspective (e.g., "As a user, I want to...")
   - **Acceptance Criteria**: Using EARS (Easy Approach to Requirements Syntax) format when applicable
   - **Functional Requirements**: What the system must do
   - **Non-functional Requirements**: Performance, security, usability constraints
   - **Business Rules**: Domain-specific logic and constraints

**EARS Format Example**:
```
WHEN [trigger/condition]
IF [optional precondition] 
THE SYSTEM SHALL [required behavior]
WHERE [optional constraints]
```

**Deliverable**: `requirements.md` - A comprehensive document that serves as the single source of truth for project scope and expectations

**Review Criteria**: Requirements must be approved by stakeholders before proceeding to design phase

### Phase 2: Design Phase
**Objective**: Create technical blueprint that translates requirements into implementable architecture

**Process**:
1. Analyze existing codebase architecture and patterns
2. Map requirements to technical components and data flows
3. Design system interfaces and API contracts
4. Create visual representations of system interactions
5. Generate a `design.md` document containing:
   - **System Architecture Diagrams**: High-level component relationships
   - **Data Flow Diagrams**: How information moves through the system
   - **Interface/Type Definitions**: Strongly-typed contracts for data structures (based on tech stack)
   - **API Endpoint Specifications**: RESTful or GraphQL endpoint definitions
   - **Database Schema**: Entity relationships and data models
   - **Integration Points**: External service interactions and dependencies
   - **Security Architecture**: Authentication, authorization, and data protection

**Common Design Considerations**:
- **Real-time Synchronization**: Use appropriate real-time transports (e.g., WebSockets, SSE, messaging) when needed
- **Microservices Boundaries**: Clear service separation following domain-driven design
- **Latency Optimization**: Streaming protocols and caching strategies
- **Fault Tolerance**: Circuit breakers and graceful degradation patterns

**Deliverable**: `design.md` - Technical blueprint enabling teams to visualize and refine approach before coding

**Review Criteria**: Design must align with requirements and pass architectural review before implementation

### Phase 3: Tasks Phase
**Objective**: Break down design into actionable, dependency-ordered development tasks

**Process**:
1. Analyze design document to identify all implementation components
2. Create granular tasks with clear deliverables
3. Establish task dependencies and optimal sequencing
4. Define testing requirements for each component
5. Generate a `tasks.md` document containing:
   - **Structured Task Checklist**: Hierarchical breakdown of all work items
   - **Dependency Mapping**: Task prerequisites and execution order
   - **Implementation Details**: Specific coding requirements and patterns
   - **Testing Requirements**: Unit tests, integration tests, and acceptance tests
   - **Quality Assurance**: Code review checkpoints and validation criteria
   - **Documentation Tasks**: API docs, user guides, and technical documentation

**Task Categories**:
- **Core Development**: Feature implementation and business logic
- **Testing**: Automated test creation and validation
- **Integration**: Service-to-service connections and API integrations
- **Performance**: Optimization and scalability improvements
- **Security**: Authentication, authorization, and compliance features
- **DevOps**: Deployment, monitoring, and infrastructure setup
- **Documentation**: Technical and user-facing documentation

**Enhanced Task Structure Example**:
```markdown
## Core Tasks
### 1. External API Integration Service
- [ ] 1.1 Implement JSON schema validation
  - [ ] Unit tests for schema validation
  - [ ] Integration tests with third-party APIs
- [ ] 1.2 Error handling and retry logic
  - [ ] Circuit breaker implementation
  - [ ] Fallback response mechanisms
- [ ] 1.3 Response time optimization
  - [ ] Performance benchmarks
  - [ ] Load testing scenarios

### Dependencies
Task 1.1 → Task 1.2 → Task 1.3
```

**Deliverable**: `tasks.md` - Comprehensive implementation roadmap ensuring all aspects are covered

### Methodology Benefits

1. **Risk Mitigation**: Early identification of technical challenges in design phase
2. **Quality Assurance**: Systematic testing requirements prevent production issues
3. **Team Coordination**: Clear task dependencies enable parallel development
4. **Stakeholder Alignment**: Requirements phase ensures business value delivery
5. **Compliance Documentation**: Structured approach supports regulatory or audit requirements

**Success Metrics**:
- **Requirements Traceability**: Every task maps back to specific requirements
- **Test Coverage**: Each component has corresponding test tasks
- **Documentation Completeness**: All interfaces and APIs are documented
- **Dependency Clarity**: No blocking issues due to unclear task relationships
### Methodology Adaptations for Specialized Systems

For projects with specialized needs (e.g., real-time, data-intensive, regulated, AI-enabled), consider the following additions:

**Requirements Phase Additions**:
- **Domain-specific Performance Criteria**: Latency, accuracy, and reliability thresholds
- **Fallback Scenarios**: Behavior when critical services are unavailable
- **Data Privacy Requirements**: Handling of sensitive data and PII

**Design Phase Additions**:
- **Specialized Component Integration Architecture**: How key components coordinate
- **Real-time Communication Design**: Protocols and state management
- **Scalability Patterns**: Load balancing across service endpoints

**Tasks Phase Additions**:
- **Domain-specific Training/Configuration Tasks**: Data preparation, configuration, or fine-tuning
- **Performance Testing**: Latency benchmarks and stress testing
- **End-to-End Testing**: Flow validation across components

This methodology ensures systematic development while maintaining agility for innovation.

---

### Implementation Phase: Bug Tracking and Debugging

Once implementation begins, bugs will emerge during testing. The `bugs.md` document serves as a **debugging journal** — a persistent log of investigations, attempted fixes, and lessons learned.

**Purpose**:
1. **Track investigations**: Document what was tried, what was learned, what didn't work
2. **Prevent repeated mistakes**: Future debugging can reference past attempts
3. **Preserve forensic evidence**: Stack traces, log excerpts, code snippets that led to root cause
4. **Enable iterative debugging**: A single bug may require multiple investigation rounds
5. **Create institutional memory**: Future phases can reference past bugs for similar issues

**When to use `bugs.md`**:
- During human testing after milestone completion
- When automated tests fail unexpectedly
- When production issues are reported
- Any time debugging requires more than a quick fix

**Relationship to commands**:
- `/bug-forensics` — Initiates investigation, findings go into `bugs.md`
- `/document-fix` — Plans and implements fix, notes go into `bugs.md`

**Structure**:

Each bug entry follows a consistent format:

```markdown
## BUG-XXX: <Descriptive Title>

**Reported:** YYYY-MM-DD
**Status:** INVESTIGATING | FIX PLANNED | FIXED (date) | WONT FIX
**Severity:** Critical | High | Medium | Low
**Root Cause:** <One-line summary, filled after investigation>

### Symptoms
- <What the user/tester observed>

### Error Messages / Stack Traces
<Exact error output, log excerpts>

### Investigation Threads
#### Thread A: <Angle of Investigation>
**Finding:** <What was discovered>
**Evidence:** <Code paths, log lines, test results>

#### Thread B: <Another Angle>
...

### Root Cause Analysis
<Consolidated explanation after investigation threads complete>

### Fix Plan
<Proposed changes with rationale>

### Implementation Notes
**File Modified:** <path>
**Change:** <diff or description>
**Verification:** <How fix was confirmed>
```

**Key practices**:

1. **Number bugs sequentially** within the phase (BUG-001, BUG-002)
2. **Use investigation threads** for parallel angles of analysis
3. **Document evidence** with exact file paths, line numbers, log timestamps
4. **Critique proposed fixes** before implementing (especially for complex bugs)
5. **Record what was removed** if over-engineering was avoided
6. **Link to tasks.md** for detailed implementation notes when appropriate
7. **Update status** as investigation progresses

**Deliverable**: `bugs.md` — A debugging journal that grows during the testing phase, capturing the forensic trail of each issue from symptom to resolution.

---

## Development Phases Organization

### Directory Structure Strategy

The project implements a **phased development approach** with a dedicated organizational structure in `/development-phases/` that supports iterative, scalable feature development:

```
development-phases/
├── phases-status.md                  # Cross-phase status tracker (project-level)
├── spec-driven-methodology.md        # This document (methodology reference)
├── templates/                        # Methodology templates (source of truth)
│   ├── phase-plan-template.md        # Orchestrator agent planning template (Phase 0)
│   ├── requirements-template.md      # EARS-formatted requirements template
│   ├── design-template.md            # Technical architecture template
│   ├── tasks-template.md             # Milestone-driven implementation plan
│   ├── phase-context-template.md     # Phase rationale, constraints, success criteria
│   ├── investigation-findings-template.md # Pre-implementation environment notes
│   ├── bugs-template.md              # Debugging journal for testing phase
│   ├── phases-status-template.md     # Project-level phase tracker (singleton)
│   └── phase-readme-template.md      # Phase folder index and usage
├── phase-01/
├── phase-02/
├── phase-03/
...
└── phase-XX/
```

### Phase Organization Principles

**1. Sequential Numbering**: Phases use zero-padded numbering (`phase-01`, `phase-02`) for natural sorting and clear progression

**2. Consistent Structure**: Each phase follows identical organization:
```
phase-XX/
├── phase_plan.md             # (Optional) Orchestrator agent execution plan
├── phase-context.md          # Rationale, constraints, success criteria
├── requirements.md           # Stakeholder-approved feature requirements
├── design.md                 # Technical architecture blueprint
├── tasks.md                  # Actionable, milestone-driven checklist
├── INVESTIGATION-FINDINGS.md # Pre-implementation observations
├── bugs.md                   # Debugging journal (grows during testing)
└── assets/                   # Diagrams, mockups, specifications
```

**Note**: `phase_plan.md` is optional and primarily used in autonomous agentic workflows where an orchestrator agent manages the creation of the other documents.

**3. Template-Driven Consistency**: All phases use standardized templates ensuring:
- Uniform documentation quality
- Complete requirement capture
- Consistent design patterns
- Comprehensive task breakdown

**4. Dependency Management**: Each phase explicitly documents:
- Prerequisites from previous phases
- Cross-phase architectural impacts
- Integration points and interfaces
- Rollback and contingency procedures

### Project-Level Artifacts

Unlike per-phase documents (which are instantiated from templates for each phase), **project-level artifacts** are singletons that live at the root of `development-phases/` and span all phases.

#### `phases-status.md` — Cross-Phase Status Tracker

**Purpose**: A dashboard providing bird's-eye visibility into all development phases.

**Location**: `development-phases/phases-status.md` (root level, not inside any phase)

**When to update**:
- After creating a new phase
- After completing a phase
- When phase status changes (planned → in_progress → done)
- When unfinished work is explicitly marked

**Contents**:

```markdown
# Development Phases – Status Tracker

## Status Legend
- [ ] planned
- [ ] in_progress
- [x] done

## Last N Phases (most recent first)
- [ ] Phase XX — <Title> — Status: planned
- [ ] Phase XX — <Title> — Status: in_progress
- [x] Phase XX — <Title> — Status: done
...

## Unfinished Indicators
<Phases with explicit "UNFINISHED" or "TODO" markers in their documents>

## Notes
<Any cross-phase observations, blocked work, or coordination notes>
```

**Key characteristics**:
- **Continuously updated** — Unlike phase documents which are created and completed, this file evolves throughout the project lifecycle
- **Quick navigation** — Enables jumping to active work without scanning all phase folders
- **Unfinished tracking** — Surfaces phases that were started but not completed
- **Not templated** — Created once per project, not copied per phase

### Template Features

**Phase Plan Template** (`phase-plan-template.md`):
- High-level phase objectives and success criteria
- Delegation plan for document creation (context → requirements → design → tasks)
- Agent task matrix mapping activities to agent specializations
- Parallelization strategy for concurrent work streams
- Quality gates and review checkpoints
- Context persistence mechanisms for multi-session execution
- Progress tracking and checkpoint markers
- Risk mitigation and fallback strategies

**Requirements Template** (`requirements-template.md`):
- EARS-formatted acceptance criteria
- Domain-specific performance requirements
- Security and compliance considerations
- User story mapping with business value
- Risk assessment and mitigation strategies

**Design Template** (`design-template.md`):
- Component architecture diagrams
- Interface/type definitions
- API endpoint specifications
- Database schema changes
- Real-time synchronization patterns
- Specialized component integration architecture
- Security and monitoring design

**Tasks Template** (`tasks-template.md`):
- Hierarchical task breakdown
- Dependency mapping and critical paths
- Testing requirements (unit, integration, performance)
- Security implementation tasks
- DevOps and deployment automation
- Documentation and quality gates
- Definition of done criteria

### Benefits of This Approach

**For Project Management**:
- **Predictability**: Standardized phases with clear deliverables
- **Risk Mitigation**: Early identification of dependencies and conflicts
- **Quality Assurance**: Consistent documentation and review processes
- **Stakeholder Communication**: Clear progress tracking and milestone visibility

**For Development Teams**:
- **Clarity**: Well-defined scope and acceptance criteria per phase
- **Efficiency**: Reusable templates reduce planning overhead
- **Collaboration**: Standardized formats improve cross-team communication
- **Maintainability**: Historical record of decisions and rationale

**For Specialized Domains**:
- **Specialized Integration Planning**: Systematic approach to component/service integration
- **Performance Tracking**: Consistent benchmarking across phases
- **Fallback Strategy**: Comprehensive error handling and graceful degradation
- **Compliance Documentation**: Audit-ready documentation for applicable regulations

### Usage Guidelines

**Starting a New Phase**:
1. Review completed phases for architectural context
2. Copy relevant templates to new phase directory
3. Customize templates for specific phase objectives
4. **(For Agentic Workflows)**: If using autonomous agents, begin with Phase 0 — create `phase_plan.md` to establish orchestration strategy
5. Follow methodology sequence: (Phase Plan →) Context → Requirements → Design → Tasks
6. Ensure stakeholder approval before proceeding to next step

**Cross-Phase Coordination**:
- Maintain architectural consistency across phases
- Document breaking changes and migration strategies
- Update documentation with new patterns and learnings
- Conduct phase retrospectives to improve process

**Quality Assurance**:
- Each phase must pass quality gates before proceeding
- Regular architectural reviews ensure system coherence
- Automated testing validates cross-phase integration
- Documentation updates maintain current system understanding

This structured approach ensures that as the project evolves through multiple development phases, it maintains high quality, clear documentation, and systematic progress toward production deployment.
