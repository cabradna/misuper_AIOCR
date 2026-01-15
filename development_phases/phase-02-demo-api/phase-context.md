# Phase 02 — Demo API: Context

## Purpose

Wrap the working POC in a minimal FastAPI so the frontend team can build a demo UI.

## Why Now

- Internal demo next week
- Frontend team needs endpoints to build against
- POC works but is CLI-only

## What We Have

```
poc/
├── extractor.py    ✓ works
├── injector.py     ✓ works
├── main.py         ✓ CLI works
├── schemas/        ✓ minuta schema
└── templates/      ✓ minuta template
```

## What We're Adding

```
poc/
└── api.py          ← ONE new file (~100 lines)
```

## Design Principles

1. **Don't restructure** — POC code works, just wrap it
2. **Minimal API** — 3 endpoints, no more
3. **No defaults** — Schema and template required in every request. Explicit > implicit.
4. **No schema management** — That's a future separate service
5. **Sync is fine** — 15-30s wait acceptable for demo

## Future Architecture (Context)

```
┌─────────────────┐     ┌─────────────────┐
│ Schema Service  │────▶│ Extraction API  │ ← this phase
│ (future, w/ UI) │     │ (stateless)     │
└─────────────────┘     └─────────────────┘
```

The extraction API is a dumb pipe. It receives a schema and extracts. Where schemas come from is another service's job.

## Success Criteria

- [ ] `POST /extract` works with PDF upload
- [ ] `POST /inject` works with JSON input
- [ ] Frontend team can integrate independently
- [ ] Demo runs smoothly
