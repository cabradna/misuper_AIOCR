# Multi-Tenant vs Single-Tenant: Business Case Analysis

**Date:** 2026-01-05
**Purpose:** Cost comparison to inform architecture decision and support management discussions

---

## Executive Summary

**Bottom line:** Multi-tenant architecture can reduce infrastructure costs by **60-80%** and operational overhead by **50%+** compared to single-tenant, while maintaining security through proper isolation. However, single-tenant may be required for specific enterprise clients with regulatory or policy constraints.

**Recommendation:** Implement **multi-tenant as default** for cloud deployments, with single-tenant as a premium option for enterprise clients who require it.

---

## Architecture Comparison

### Multi-Tenant Model

```
┌─────────────────────────────────────────────────────────────┐
│                  SHARED INFRASTRUCTURE                       │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │Client A │  │Client B │  │Client C │  │Client D │  ...   │
│  │ context │  │ context │  │ context │  │ context │        │
│  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘        │
│       │            │            │            │              │
│  ┌────┴────────────┴────────────┴────────────┴────┐        │
│  │           Shared Application Layer             │        │
│  │      (API, extraction, injection logic)        │        │
│  └────────────────────┬───────────────────────────┘        │
│                       │                                     │
│  ┌────────────────────┴───────────────────────────┐        │
│  │              Shared Database                    │        │
│  │    (logically separated by tenant_id)          │        │
│  └─────────────────────────────────────────────────┘        │
└─────────────────────────────────────────────────────────────┘
```

### Single-Tenant Model

```
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│   CLIENT A        │  │   CLIENT B        │  │   CLIENT C        │
│   INSTANCE        │  │   INSTANCE        │  │   INSTANCE        │
├──────────────────┤  ├──────────────────┤  ├──────────────────┤
│ App Instance A   │  │ App Instance B   │  │ App Instance C   │
│ Database A       │  │ Database B       │  │ Database C       │
│ Storage A        │  │ Storage B        │  │ Storage C        │
└──────────────────┘  └──────────────────┘  └──────────────────┘
        ↑                    ↑                    ↑
   Separate            Separate            Separate
   deployment          deployment          deployment
```

---

## Cost Comparison: 10 Clients Scenario

### Assumptions
- 10 clients, each processing 500 docs/month
- Cloud Run hosting on GCP
- Minimal container: 0.5 vCPU, 512MB RAM

### Multi-Tenant Costs

| Component | Monthly Cost | Notes |
|-----------|--------------|-------|
| Cloud Run (1 instance, auto-scaling) | $15-30 | Shared, scales on demand |
| Database (1 Cloud SQL, shared) | $25-50 | Single instance, tenant isolation |
| Storage (shared bucket, separated by prefix) | $5-10 | Logical separation |
| Monitoring (1 dashboard) | $10 | Single system |
| Deployment/DevOps | 2 hours/month | One codebase |
| **Total Infrastructure** | **~$55-100/month** | |
| **Per-client infrastructure cost** | **~$5.50-10/month** | |

### Single-Tenant Costs

| Component | Monthly Cost | Notes |
|-----------|--------------|-------|
| Cloud Run (10 instances) | $150-300 | One per client |
| Database (10 Cloud SQL instances) | $250-500 | $25-50 each |
| Storage (10 buckets) | $20-50 | Separate per client |
| Monitoring (10 dashboards) | $50-100 | Per-client visibility |
| Deployment/DevOps | 20+ hours/month | 10 deployments to manage |
| **Total Infrastructure** | **~$470-950/month** | |
| **Per-client infrastructure cost** | **~$47-95/month** | |

### Cost Comparison Summary

| Metric | Multi-Tenant | Single-Tenant | Savings |
|--------|--------------|---------------|---------|
| Infrastructure/month | $55-100 | $470-950 | **80-88%** |
| Per-client cost | $5.50-10 | $47-95 | **80-88%** |
| DevOps hours/month | 2 | 20+ | **90%** |
| Deployment complexity | 1 system | 10 systems | **90%** |

---

## Scaling Analysis: 50 Clients

| Metric | Multi-Tenant | Single-Tenant |
|--------|--------------|---------------|
| Infrastructure/month | $150-300 | $2,350-4,750 |
| Per-client cost | $3-6 | $47-95 |
| DevOps hours/month | 5 | 100+ |

**Key insight:** Multi-tenant economics **improve** with scale. Single-tenant costs grow **linearly**.

---

## Security Considerations

### Multi-Tenant Security Approach

| Concern | Mitigation |
|---------|------------|
| Data isolation | Tenant ID on every row; row-level security |
| Cross-tenant access | Middleware enforces tenant context |
| Noisy neighbor | Rate limiting per tenant; resource quotas |
| Breach impact | Encryption at rest; audit logging |
| Compliance | SOC 2, ISO 27001 certification |

### Single-Tenant Security Advantages

| Advantage | Value |
|-----------|-------|
| Physical isolation | Complete separation |
| Custom security policies | Per-client configuration |
| Dedicated resources | No resource contention |
| Simpler compliance | One client per audit scope |

---

## When Each Model Makes Sense

### Multi-Tenant is Right When:

- [ ] Clients are SMBs with standard security needs
- [ ] Cost efficiency is a priority
- [ ] Rapid scaling is needed
- [ ] Standard feature set across clients
- [ ] Clients don't have specific isolation requirements

### Single-Tenant is Required When:

- [ ] Client is in highly regulated industry (banking, government)
- [ ] Client has specific compliance requirements (data residency)
- [ ] Client policy explicitly prohibits shared infrastructure
- [ ] Client requires custom configurations
- [ ] Contract specifies dedicated environment

---

## Hybrid Recommendation for MiSuper

### Proposed Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    MiSuper Platform                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────────────────────────┐  ┌──────────────────┐  │
│  │     MULTI-TENANT CLOUD          │  │  SINGLE-TENANT   │  │
│  │     (Default for Cloud)         │  │  (Premium/OnPrem)│  │
│  ├─────────────────────────────────┤  ├──────────────────┤  │
│  │ • Starter tier                  │  │ • Enterprise tier│  │
│  │ • Professional tier             │  │ • Hybrid deploys │  │
│  │ • Shared GCP infrastructure     │  │ • Full On-Prem   │  │
│  │ • Row-level tenant isolation    │  │ • Dedicated infra│  │
│  │ • Standard pricing              │  │ • Premium pricing│  │
│  └─────────────────────────────────┘  └──────────────────┘  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Pricing Implication

| Tier | Tenancy | Base Price | Rationale |
|------|---------|------------|-----------|
| Starter | Multi-tenant | $29/mo | Lowest cost, shared infra |
| Professional | Multi-tenant | $99/mo | Better support, same infra |
| Enterprise | Single-tenant | $500+/mo | Dedicated, custom |
| On-Prem | N/A (client-hosted) | Perpetual license | Fully isolated by nature |

### Management Talking Points

**For upper management discussions:**

1. **Cost:** Multi-tenant reduces infrastructure costs by 80%+
2. **Scalability:** Adding clients has near-zero marginal cost
3. **Maintenance:** One codebase to maintain, not N
4. **Speed:** Deploy features to all clients instantly
5. **Security:** Modern multi-tenant is secure (Salesforce, Slack, etc. are all multi-tenant)

**Addressing objections:**

| Objection | Response |
|-----------|----------|
| "Not secure enough" | Row-level security + encryption + audit logging; same model as Salesforce/Slack |
| "Clients want dedicated" | Offer as premium tier at 5x price; most won't pay |
| "Compliance issues" | SOC 2 / ISO 27001 certify the shared platform |
| "What if one client breaks it" | Tenant isolation, rate limiting, resource quotas |

---

## Recommendation Summary

| Decision | Recommendation |
|----------|----------------|
| Default for Cloud | **Multi-tenant** |
| Default for Hybrid | **Single-tenant** (client hardware) |
| Default for Full On-Prem | **Single-tenant** (inherent) |
| Enterprise Cloud | **Single-tenant as premium option** |

**Bottom line:** Build multi-tenant as the foundation. Offer single-tenant as premium. Let the economics speak for themselves.

---

## References

- [Multi-Tenant vs Single-Tenant Cost Analysis 2025](https://www.binadox.com/blog/multi-tenant-vs-single-tenant-saas-a-cost-benefit-analysis-for-enterprise-decision-makers/)
- [CloudZero: When to Use Each](https://www.cloudzero.com/blog/single-tenant-vs-multi-tenant/)
- [Clerk: Choosing SaaS Architecture](https://clerk.com/blog/multi-tenant-vs-single-tenant)
- [Sumo Logic: Multi-Tenant Architecture](https://www.sumologic.com/blog/multi-tenant-saas-architecture)
