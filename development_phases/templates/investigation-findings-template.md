# Phase XX — Pre-Implementation Investigation Findings

## Date: <YYYY-MM-DD>

## Existing Frontend Structure (if UI)
✅ Confirmed Existing
- `<app>/src/pages/`
- `<app>/src/components/` (e.g., layout, routing, common)
- `<app>/src/hooks/`
- `<app>/src/theme/`

❌ Need to Create
- `<app>/src/components/<scope>/`
- `<app>/src/data/` (for mock data, if used)
- New pages/components/hooks listed below

## Existing Backend/Microservices (if backend)
✅ Confirmed Existing
- `services/<name>/src/api/*` (routers)
- `services/<name>/src/core|services/*`

❌ Need to Create
- New routers/schemas/services listed below

## Routing / API Configuration

Current State
```
<show current root behavior and key routes or API endpoints>
```

Required Changes
- <Change root route / add new routes/endpoints>
- <Add protected routes / auth policies>

## Dependencies Confirmed
✅ Present
- <libraries or PyPI packages>

Missing/To Add
- <if any>

## Build/Tooling Aliases (if Vite frontend)
- '@/': './src/'
- '@components/': './src/components/'
- '@pages/': './src/pages/'
- '@hooks/': './src/hooks/'
- '@utils/': './src/utils/'

## Theme/Style Configuration (if UI)
- Primary: <color>
- Typography: <font>
- Component overrides of interest: <MuiButton, MuiCard, ...>

## Implementation Strategy
Milestones
1. <Milestone 1>
2. <Milestone 2>
3. <Milestone 3>

Each milestone requires
- Prereqs done
- Integration task
- Verification steps

## Mock Data Requirements (if any)
- <what’s needed for demos/tests>

## Notes
- <extras, pitfalls, cleanup candidates>

