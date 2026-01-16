# Tenancy Analysis: Dashboard Planning

**Date:** 2026-01-05
**Status:** Complete
**Purpose:** Design a dashboard view to compare multi-tenant vs single-tenant architecture costs and trade-offs

---

## Problem Statement

MiSuper needs to decide on tenancy architecture for cloud deployments. The decision affects:
- Infrastructure costs (80-88% difference)
- Operational complexity
- Security posture
- Client perception
- Scalability

**Target audience for this dashboard view:**
1. Internal team — architecture decisions
2. Upper management — cost justification for multi-tenant
3. Enterprise clients — explaining isolation options

---

## Initial Thoughts: What Should This View Show?

### 1. Cost Comparison (Core)

**Per-Client Infrastructure Cost**
- Multi-tenant: $5-10/client/month
- Single-tenant: $47-95/client/month

**Scaling visualization:**
| Clients | Multi-Tenant Monthly | Single-Tenant Monthly | Savings |
|---------|---------------------|----------------------|---------|
| 10 | $55-100 | $470-950 | 80-88% |
| 25 | $100-200 | $1,175-2,375 | 91-92% |
| 50 | $150-300 | $2,350-4,750 | 93-94% |
| 100 | $250-500 | $4,700-9,500 | 95% |

**Questions to investigate:**
- At what client count does multi-tenant become obviously superior?
- What's the break-even point for single-tenant premium pricing?
- How do we visualize this compellingly?

---

### 2. Operational Overhead Comparison

**DevOps Hours per Month**
| Clients | Multi-Tenant | Single-Tenant |
|---------|--------------|---------------|
| 10 | 2-5 hours | 20-50 hours |
| 50 | 5-10 hours | 100-250 hours |

**Deployment Complexity**
- Multi-tenant: 1 codebase, 1 deployment pipeline
- Single-tenant: N codebases or complex parameterized deployments

**Questions to investigate:**
- What's the hidden cost of DevOps time?
- How do we quantify "complexity"?

---

### 3. Security Trade-offs

**Multi-Tenant Security Model**
- Row-level security (tenant_id isolation)
- Shared compute, logical separation
- Single attack surface to defend
- Compliance: SOC 2, ISO 27001 for one platform

**Single-Tenant Security Model**
- Physical/VM isolation
- Dedicated resources per client
- N attack surfaces to defend
- Compliance: Per-client audit scope

**Questions to investigate:**
- What security certifications matter for LatAm market?
- How do competitors (Salesforce, Slack) explain multi-tenant security?
- What's the real risk of cross-tenant data leakage?

---

### 4. Client Perception (LatAm Context)

**Concerns we've heard:**
- "I want my data separate"
- "Shared infrastructure feels less secure"
- "What if another client's usage affects me?"

**Counter-narratives:**
- "Salesforce, Slack, Google Workspace are all multi-tenant"
- "Single platform = more security investment, faster patches"
- "Isolation is logical, not physical — equally secure"

**Questions to investigate:**
- How do enterprise SaaS companies address multi-tenant concerns?
- What messaging resonates with security-conscious buyers?
- Are there case studies from LatAm enterprises adopting multi-tenant?

---

### 5. Break-Even Analysis

**When does single-tenant make sense?**
- Client pays premium (5x+ base price)?
- Regulatory requirement (banking, government)?
- Custom SLA requirements?

**Premium pricing model:**
- Multi-tenant: $99/month
- Single-tenant: $499/month (5x premium)
- Break-even for us: Does $499 cover the extra $40-85/month infra cost?

**Questions to investigate:**
- What premium do competitors charge for dedicated instances?
- What's the true marginal cost of a single-tenant deployment?

---

## Dashboard View Wireframe (Draft)

```
┌─────────────────────────────────────────────────────────────────┐
│  Tenant Architecture Comparison                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  [Slider: Number of Clients]  10 ──●────────────────── 100      │
│                                                                  │
│  ┌──────────────────────┐  ┌──────────────────────┐             │
│  │   MULTI-TENANT ✅    │  │   SINGLE-TENANT      │             │
│  ├──────────────────────┤  ├──────────────────────┤             │
│  │ Monthly Cost: $150   │  │ Monthly Cost: $2,350 │             │
│  │ Per-Client: $6       │  │ Per-Client: $94      │             │
│  │ DevOps: 5 hrs/mo     │  │ DevOps: 125 hrs/mo   │             │
│  │ Deployments: 1       │  │ Deployments: 25      │             │
│  └──────────────────────┘  └──────────────────────┘             │
│                                                                  │
│  [Chart: Cost vs Number of Clients]                             │
│  ┌─────────────────────────────────────────────────┐            │
│  │     $                                           │            │
│  │     │                              Single ──────│            │
│  │     │                         ────              │            │
│  │     │                   ────                    │            │
│  │     │              ────                         │            │
│  │     │         ────      Multi ─────────────────│            │
│  │     └───────────────────────────────────────────│            │
│  │           10    25    50    75    100  Clients  │            │
│  └─────────────────────────────────────────────────┘            │
│                                                                  │
│  [Expander: Security Comparison]                                │
│  [Expander: When Single-Tenant Makes Sense]                     │
│  [Expander: Management Summary]                                 │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Open Questions for Investigation

1. **Cost modeling accuracy** — Are our estimates ($5-10 vs $47-95) realistic?
2. **Competitor positioning** — How do AWS, Salesforce, etc. price single-tenant options?
3. **Security messaging** — What language convinces security teams that multi-tenant is safe?
4. **LatAm specifics** — Are there regional compliance requirements we're missing?
5. **Management pitch** — What's the most compelling visualization for executives?

---

## Next Steps

- [ ] Investigate competitor multi/single-tenant pricing
- [ ] Research security messaging best practices
- [ ] Brainstorm visualization approaches
- [ ] Self-critique: What are we missing?
- [ ] Design final dashboard view

---

## Investigation Notes

### Research: Competitor Single-Tenant Pricing

**AWS Dedicated Tenancy Premium:**
- Dedicated Instances: ~10% premium over shared on-demand instances
- Additional flat fee: $2/hour per region for dedicated capacity
- Dedicated Hosts: ~10% premium if fully utilized
- Source: [AWS EC2 Dedicated Instances](https://aws.amazon.com/ec2/pricing/dedicated-instances/)

**Enterprise SaaS Pricing Patterns:**
- McKinsey research: SaaS companies with dedicated options achieve **25-35% higher average contract values**
- 67% of enterprise SaaS providers (Salesforce, Workday) use hybrid approach: multi-tenant core + dedicated tiers
- SaaS Capital data: Enterprise-focused pricing models see 5-10% lower annual churn
- Source: [Binadox Multi-Tenant vs Single-Tenant Analysis](https://www.binadox.com/blog/multi-tenant-vs-single-tenant-saas-a-cost-benefit-analysis-for-enterprise-decision-makers/)

**Salesforce Approach:**
- No publicly listed dedicated instance pricing (requires custom enterprise quote)
- Premier Support: 30% of license fees (~15-20% typically)
- Signature Support: Custom pricing for very large customers
- "Hyperforce" for regulated industries—pricing undisclosed
- Source: [Method.me Salesforce Pricing](https://www.method.me/blog/how-much-does-salesforce-cost/)

**Key Insight:**
Our 5x premium ($99 → $499) may be **aggressive but defensible**. AWS charges only 10% extra, but that's for raw infrastructure. For a managed SaaS application, 25-35% higher contract value is the benchmark, but 5x can be justified for truly dedicated, isolated environments with custom SLAs.

---

### Research: Multi-Tenant Security Messaging

**Effective Messaging Frameworks:**
1. **"Logical isolation = physical isolation security"** — The key is to explain that data separation is enforced at the application and database level, not by hardware boundaries
2. **"One platform to defend vs. N platforms"** — Single codebase means faster security patches, more focused investment
3. **"Bank-grade encryption at rest and in transit"** — Specific technical claims build trust
4. Source: [AWS Security Practices for Multi-Tenant SaaS](https://aws.amazon.com/blogs/security/security-practices-in-aws-multi-tenant-saas-environments/)

**Certifications That Matter:**
| Market | Primary Certification | Notes |
|--------|----------------------|-------|
| USA | SOC 2 Type II | Required in enterprise RFPs; 34% of companies lost business due to missing cert |
| Europe/APAC | ISO 27001 | Aligns with GDPR; 3-year certification with annual audits |
| Both | ~80% overlap between SOC 2 and ISO 27001 |
| Regulated (finance, healthcare, govt) | Expect dual compliance |
- Source: [Secureframe SOC 2 vs ISO 27001](https://secureframe.com/blog/soc-2-vs-iso-27001)

**Trust-Building Language:**
- "Providers undergo rigorous compliance certifications for the multi-tenant environment, giving enterprise customers confidence"
- "Multi-tenant SaaS platforms leverage distributed databases and logical segmentation—if a compromise occurs, only a specific segment is affected, not the entirety"
- "Strong security becomes a selling point when customers see prioritized cost savings, scalability, AND security"
- Source: [SailPoint Multi-Tenancy Series](https://www.sailpoint.com/blog/multi-tenancy-security-scale-innovation)

---

### Research: LatAm Compliance Requirements

**Brazil (LGPD):**
- Applies to any company processing data of Brazilian subjects, regardless of location
- Does NOT mandate strict data localization, but requires "adequate protection" for transfers
- Penalties: 2% of Brazilian revenue or R$50 million per violation
- 2024: Standard Contractual Clauses (SCCs) approved for international transfers
- Competitive advantage: LGPD compliance enables serving all of LatAm
- Source: [ComplyDog Brazil LGPD Guide](https://complydog.com/blog/brazil-lgpd-complete-data-protection-compliance-guide-saas)

**Mexico (LFPDPPP):**
- No broad data localization mandates
- Sector-specific requirements may vary
- Source: [InCountry LatAm Data Residency](https://incountry.com/blog/data-residency-requirements-in-latam-brazil-mexico-and-argentina/)

**Argentina:**
- First LatAm country with EU "adequacy determination"
- Strong privacy laws influenced by EU model
- Source: [Crowell Latin American Data Privacy](https://www.crowell.com/en/insights/publications/latin-american-data-privacy)

**Guatemala:**
- No comprehensive data protection law as of 2025
- Lower regulatory barrier, but following Brazil's lead is good practice

**Key Insight:**
For LatAm market, **LGPD compliance is the benchmark**. Multi-tenant is acceptable under LGPD; what matters is adequate protection measures. This is a strong counter-argument to "I need my own server."

---

### Research: Dashboard Visualization Best Practices

**Executive Dashboard Principles:**
1. **5-second rule:** Key insights must be graspable within 5 seconds
2. **Three-tier hierarchy:** Strategic overview → Tactical insights → Operational details
3. **Show trends:** At least 1 year of data to reveal seasonality
4. **Highlight, don't overwhelm:** Use color/size/position to draw attention to key metrics
- Source: [Phoenix Strategy Group SaaS Metrics](https://www.phoenixstrategy.group/blog/ultimate-guide-to-saas-dashboard-metrics)

**Business Impact:**
- 77% of executives consider analytics critical for positive outcomes (Deloitte)
- 40% faster decisions with well-designed dashboards
- Source: [Klipfolio SaaS Dashboard](https://www.klipfolio.com/resources/dashboard-examples/saas)

**Recommended Visualizations for Tenancy Comparison:**
1. **Stacked bar chart:** Multi-tenant vs single-tenant costs by component
2. **Line chart:** Cost divergence over client count (dramatic visual impact)
3. **Gauge/speedometer:** Savings percentage (80-88% is viscerally impressive)
4. **Side-by-side cards:** Direct comparison with checkmarks/X marks
5. **Break-even calculator:** Interactive slider showing when premium pricing works
6. **Cost-over-time area chart:** Cumulative costs diverging over 1-5 years

---

### Self-Critique: Gaps and Improvements

**What's Missing:**
1. **Hybrid architectures** — We only discuss pure multi-tenant vs pure single-tenant. Many enterprises want: shared compute + dedicated database. This is a middle option we should model.
2. **Noisy neighbor risk** — We mention client concerns but don't address how we prevent one client's usage from affecting others (rate limiting, resource quotas, auto-scaling).
3. **Migration path** — What if a multi-tenant client grows and wants to move to single-tenant? Cost and complexity of migration.
4. **Disaster recovery differences** — Does single-tenant offer better DR? Faster restore? This matters for SLA discussions.
5. **Data export/portability** — Some clients want assurance they can leave. Multi-tenant can actually be easier (scoped export by tenant_id).

**Questionable Assumptions:**
1. **$5-10 vs $47-95 estimates** — Need to show derivation. Cloud Run + shared DB amortized vs dedicated instance + dedicated DB.
2. **80-88% savings claim** — Math checks out from table, but need to clarify base assumptions.
3. **DevOps hours** — Estimates feel round. Should tie to specific tasks (deployments, monitoring, patching).
4. **Linear scaling** — Multi-tenant may not scale linearly; there's overhead even at low client counts.

**What Could Backfire:**
1. **Security-conscious buyers** — If we seem dismissive of isolation concerns, sophisticated security teams will push back. Need to acknowledge legitimate use cases for single-tenant.
2. **Regulatory surprises** — Some industries (banking, government) may have explicit isolation requirements. We should proactively identify these.
3. **Competitive positioning** — If a competitor offers dedicated instances at only 2x premium, our 5x looks expensive.

**What Would Make This Stronger:**
1. **Case studies** — "Company X chose multi-tenant and saved $Y over Z years"
2. **Specific cost breakdown** — Not just totals, but: compute, database, storage, networking, DevOps labor
3. **Risk quantification** — "Cross-tenant breach probability: <0.001%" with source
4. **Interactive what-if** — Let user model their specific scenario
5. **Decision tree** — "If you're in banking, choose X. If you're in retail, choose Y."

---

## Proposed Dashboard View: Refined Design

Based on research, here's an improved wireframe:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  TENANCY ARCHITECTURE COMPARISON                               [? Help]     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  YOUR SCENARIO                                                              │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │ Number of Clients:  [10]──────●───────────────────────────────[100]   │ │
│  │ Industry: [Retail ▼]  (affects compliance recommendations)            │ │
│  │ Region:   [Guatemala ▼]                                               │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  ┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────┐ │
│  │  MULTI-TENANT ✅    │  │  HYBRID             │  │  SINGLE-TENANT      │ │
│  │  Recommended        │  │  (Dedicated DB)     │  │  Premium Option     │ │
│  ├─────────────────────┤  ├─────────────────────┤  ├─────────────────────┤ │
│  │ Monthly: $150       │  │ Monthly: $750       │  │ Monthly: $2,350     │ │
│  │ Per-Client: $6      │  │ Per-Client: $30     │  │ Per-Client: $94     │ │
│  │ DevOps: 5 hrs       │  │ DevOps: 15 hrs      │  │ DevOps: 125 hrs     │ │
│  │ Isolation: Logical  │  │ Isolation: DB-level │  │ Isolation: Full     │ │
│  │ Compliance: ✅ LGPD │  │ Compliance: ✅ LGPD │  │ Compliance: ✅ All   │ │
│  └─────────────────────┘  └─────────────────────┘  └─────────────────────┘ │
│                                                                             │
│  SAVINGS vs SINGLE-TENANT                                                   │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │  [███████████████████████████████████████████████░░░░░░░░░]  88%     │ │
│  │  You save $2,200/month ($26,400/year) with multi-tenant               │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  [Chart: Cost Over Time]                                                    │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │  $                                                                     │ │
│  │  100K │                                          Single-Tenant ──     │ │
│  │       │                                    ────                        │ │
│  │  50K  │                            ────                                │ │
│  │       │                    ────          Hybrid ─ ─ ─                  │ │
│  │  10K  │            ─ ─ ─ ─ ─ ─ ─ ─ ─                                   │ │
│  │       │  ═══════════════════════════════════════  Multi-Tenant ═══    │ │
│  │       └───────────────────────────────────────────────────────────    │ │
│  │          Year 1    Year 2    Year 3    Year 4    Year 5               │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  [▼ Security & Compliance Details]                                          │
│  [▼ When to Choose Single-Tenant]                                           │
│  [▼ Executive Summary (PDF Export)]                                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**New Elements Added:**
1. **Hybrid option** — Middle ground for clients who want dedicated database
2. **Industry selector** — Changes compliance recommendations
3. **Savings gauge** — Visual "wow factor" for 88% savings
4. **5-year projection** — Shows cumulative divergence (executive favorite)
5. **Expandable sections** — Keep main view clean, details on demand
