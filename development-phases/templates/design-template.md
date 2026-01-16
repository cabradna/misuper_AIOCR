# Phase XX — <Feature/Initiative Name>: Design

## Overview
Summarize the technical approach translating the requirements into a concrete blueprint. State key design principles and constraints (e.g., match existing theme, use existing patterns, avoid breaking changes).

## Architecture

### System Diagram
- High-level components and their relationships
- External dependencies and integrations
- Link to diagram asset: `./assets/<diagram>.png` (optional)

### Component/Module Breakdown
- <Module/Component A>: purpose, responsibilities, inputs/outputs
- <Module/Component B>: purpose, responsibilities, inputs/outputs

## Frontend (if applicable)

### Routing
- Root: </> → <HomePage/entry>
- New: </module> → <ModuleLanding>
- Nested: </module/subpage> → <SubPage>
- Protected routes strategy
- Fallback policy (redirect vs 404)

### Key UI Components
- <ComponentName>: purpose, props, behaviors, accessibility
- Variants: <active/placeholder/disabled> and styling rules
- Responsive behavior per breakpoint

### State Management
- Local state: <hooks/reducers>
- Contexts: <Auth/Theme/Preferences>
- Persistence: <localStorage/sessionStorage>
- Error and loading states

### Styling
- Theme references: <palette, typography, spacing, radii>
- Reusable patterns (hover, focus, elevation)
- Accessibility (ARIA labels, keyboard nav)

### Code Skeleton (illustrative)
```tsx
// example only; adapt to your stack
export default function <Component>() {
  // hooks
  // state
  return (
    <Box>{/* structure */}</Box>
  )
}
```

## Backend/BFF (if applicable)

### API Endpoints
- Method/Path: purpose
- Request/Response schemas
- Status codes and error model
- Authentication/Authorization

### Data Model
- Entities: fields, constraints
- Relations: ER notes
- Migration plan

### Integration Points
- External services: protocol, retry/circuit breaker
- Message flows (if async)

## Data Flow
- Post-authentication flow (if UI)
- Primary user flows with steps
- Sequence diagrams (optional; mermaid)

## Observability and Testing
- Client: navigation tracking, performance metrics
- Server: request metrics, logging, traces
- Test strategy: unit, integration, e2e; what to mock vs simulate

## Risks and Mitigations
- <risk> → <mitigation>

## Non-Functional Requirements Mapping
- Performance, reliability, security, accessibility

## Decision Log
- <date> — <decision> — <rationale>

