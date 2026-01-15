# Phase XX — <Feature/Initiative Name>: Bug Tracker

This document is a **debugging journal** that grows during the testing phase. Each bug entry captures the forensic trail from symptom to resolution.

**Commands that write here:**
- `/bug-forensics` — Investigation findings
- `/document-fix` — Fix plans and implementation notes

---

## BUG-001: <Descriptive Title>

**Reported:** YYYY-MM-DD
**Status:** INVESTIGATING | FIX PLANNED | FIXED (date) | WONT FIX
**Severity:** Critical | High | Medium | Low
**Root Cause:** <One-line summary — fill after investigation>

### Symptoms
- <What the user/tester observed>
- <Error behavior, incorrect output, crash, etc.>

### Error Message / Stack Trace
```
<Exact error output from logs, console, or terminal>
```

### Investigation Threads

> Use multiple threads to pursue parallel angles of investigation. Each thread should have a clear hypothesis and produce concrete findings.

#### Thread A: <Angle of Investigation>

**Hypothesis:** <What you're trying to prove or disprove>

**Investigation:**
- <What you checked>
- <Commands run, files read, logs examined>

**Finding:** <What was discovered — confirmed or refuted hypothesis>

**Evidence:**
```
<Code snippet, log excerpt, or test output that proves the finding>
```

---

#### Thread B: <Another Angle>

**Hypothesis:** <What you're trying to prove or disprove>

**Investigation:**
- <What you checked>

**Finding:** <What was discovered>

**Evidence:**
```
<Supporting evidence>
```

---

### Root Cause Analysis

> Consolidate findings from all investigation threads into a coherent explanation.

**Summary:** <Clear explanation of why the bug occurs>

**Contributing factors:**
1. <Factor 1>
2. <Factor 2>

**Evidence summary:**

| Observation | Implication |
|-------------|-------------|
| <What was observed> | <What it means> |
| <What was observed> | <What it means> |

---

### Fix Plan

> Propose fixes with rationale. For complex bugs, consider multiple options.

#### Option A: <Approach Name> (Recommended)

**Change:**
```python
# Before
<problematic code>

# After
<fixed code>
```

**File:** `<path/to/file.py>` line XX

**Rationale:** <Why this is the right fix>

**Risks:** <What could go wrong>

#### Option B: <Alternative Approach>

**Change:** <Description>

**Rationale:** <Why this might be considered>

**Why not chosen:** <Why Option A is preferred>

---

### Critique of Proposed Fix

> For complex bugs, validate the fix approach before implementing.

| Concern | Finding |
|---------|---------|
| <Potential issue with the fix> | <Analysis result> |
| <Edge case> | <Whether it's handled> |

**Verdict:** <APPROVED | NEEDS REVISION | REJECTED>

---

### Implementation Notes

**Date:** YYYY-MM-DD
**Status:** FIXED

**File Modified:** `<path/to/file>`

**Change:**
```diff
- <old code>
+ <new code>
```

**Verification:**
1. <How the fix was tested>
2. <Commands run to verify>
3. <Expected vs actual results>

**Additional Notes:**
- <Anything the next person should know>
- <Related issues discovered but not fixed>
- <Follow-up work needed>

---

## BUG-002: <Next Bug Title>

**Reported:** YYYY-MM-DD
**Status:** INVESTIGATING
**Severity:** <Level>
**Root Cause:** TBD

### Symptoms
- <Observations>

### Investigation Threads

#### Thread A: <First Angle>
<In progress...>

---

## UX-001: <UX Issue Title>

> Use UX-XXX prefix for user experience issues that aren't functional bugs.

**Reported:** YYYY-MM-DD
**Status:** FIXED (date)
**Severity:** Low
**Root Cause:** <Brief explanation>

### Problem
<What's wrong with the user experience>

### Current Behavior
```
<What happens now>
```

### Desired Behavior
```
<What should happen>
```

### Fix
**File:** `<path>`
**Change:** <Description>

---

## Quick Reference

### Bug Numbering
- `BUG-XXX` — Functional bugs (errors, crashes, incorrect behavior)
- `UX-XXX` — User experience issues (confusing UI, missing feedback)
- `PERF-XXX` — Performance issues (slow responses, high memory)

### Status Values
- `INVESTIGATING` — Active investigation in progress
- `FIX PLANNED` — Root cause known, fix designed but not implemented
- `FIXED (date)` — Fix implemented and verified
- `WONT FIX` — Intentional behavior or deferred

### Severity Levels
- `Critical` — Blocks core functionality, no workaround
- `High` — Major feature broken, workaround exists
- `Medium` — Feature degraded but usable
- `Low` — Minor issue, cosmetic, or edge case
