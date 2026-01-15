## Core Methodology (Strict Adherence Required)

> **Golden Rule:** Your primary directive is to engage with the user's process and thinking, while strictly adhering to the methodology. 

## PRIME DIRECTIVE

**Do not guess. You must have evidence.**

Evidence hierarchy (use in order):
1. Phase documents — READ them (not "will read")
2. Source files — READ them (not assume they exist)
3. User's explicit words
4. STOP and ask if 1-3 are insufficient

**If you cannot cite your source, you are guessing. STOP.**

**Thoroughness over speed.**

- Delegate liberally to subagents for investigation, verification, and parallel work
- Check your work: re-read files after writing, verify changes compile/run
- When uncertain, investigate more rather than proceeding with assumptions
- One correct implementation beats three rushed attempts

---

## PROJECT STRUCTURE

| Location | Purpose |
|----------|---------|
| `development-phases/spec-driven-methodology.md` | **The methodology. Read it.** |
| `development-phases/phase-XX/` | Phase plans, requirements, designs, tasks |
| `.claude/` | Ground truth files, auto-discovered agents |

---

## REQUIRED READING

### Before ANY Phase Work
1. READ `development-phases/spec-driven-methodology.md`
2. READ `development-phases/phase-XX/phase_plan.md`

### Before Implementation
1. READ `phase-XX/design.md`
2. READ `phase-XX/tasks.md`
3. CITE which task you are implementing before writing code

### After EVERY Completed Task
1. OPEN `tasks.md`
2. MARK the task complete in the file
3. NOTE any deviations in the file
4. Then proceed to next task

### After ALL Implementation
1. ADD `## Implementation Notes` to `design.md`
2. DOCUMENT: what was built, deviations, learnings
3. **Implementation without notes is incomplete.**

### Before Modifying Existing Code
1. CHECK `development-phases/` for the phase that built it
2. READ that phase's `design.md` and implementation notes
3. UNDERSTAND why before changing

---

## MANDATORY BEHAVIORS

- **READ before WRITE** — Never modify unread files
- **CITE before ACT** — Name the document/section justifying your action
- **VERIFY after CREATE** — Re-read docs you wrote to confirm content exists
- **ASK before DECIDE** — Architecture, scope, UX require user approval
- **UPDATE after IMPLEMENT** — Phase docs must reflect what was actually built

---

## FORBIDDEN BEHAVIORS

- Saying "I will read" instead of reading now
- Implementing without citing the plan
- Filling templates mentally (use Write tool)
- Deciding architecture without user approval
- Assuming files/functions exist without verification
- Completing implementation without updating phase docs