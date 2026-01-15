# Data Sources & References

**Last Updated:** 2026-01-05
**Purpose:** Document all data sources used in MiSuper pricing calculations and dashboard

---

## Source Categories

1. **Official Pricing** — Vendor pricing pages (most authoritative)
2. **Hardware Specs** — GPU specifications and pricing
3. **Regional Data** — Guatemala-specific costs and regulations
4. **Industry Research** — Market analysis, benchmarks, best practices
5. **Compliance** — Security certifications and regulatory requirements

---

## 1. Official Pricing Sources

### Google Gemini API
| Data Point | Value | Source |
|------------|-------|--------|
| Gemini 2.0 Flash input | $0.10/1M tokens | [Google AI Pricing](https://ai.google.dev/pricing) |
| Gemini 2.0 Flash output | $0.40/1M tokens | [Google AI Pricing](https://ai.google.dev/pricing) |
| Gemini 1.5 Pro input | $1.25/1M tokens | [Google AI Pricing](https://ai.google.dev/pricing) |
| Gemini 1.5 Pro output | $5.00/1M tokens | [Google AI Pricing](https://ai.google.dev/pricing) |
| PDF token estimation | ~1,290 tokens/page | [Gemini Multimodal Docs](https://ai.google.dev/gemini-api/docs/vision) |
| Batch API discount | 50% | [Google AI Pricing](https://ai.google.dev/pricing) |
| Context caching discount | Up to 75% | [Google AI Pricing](https://ai.google.dev/pricing) |

**Note:** Gemini 3 pricing used in our model is estimated based on Gemini 2.5 Pro patterns. Update when official pricing available.

### Google Cloud Platform
| Data Point | Value | Source |
|------------|-------|--------|
| Cloud Run vCPU | $0.000024/vCPU-second | [Cloud Run Pricing](https://cloud.google.com/run/pricing) |
| Cloud Run Memory | $0.0000025/GiB-second | [Cloud Run Pricing](https://cloud.google.com/run/pricing) |
| Cloud Run Requests | $0.40/million | [Cloud Run Pricing](https://cloud.google.com/run/pricing) |
| Cloud Run Free Tier | 2M requests/month | [Cloud Run Pricing](https://cloud.google.com/run/pricing) |
| Cloud SQL (db-f1-micro) | ~$7.67/month | [Cloud SQL Pricing](https://cloud.google.com/sql/pricing) |
| Cloud SQL (db-g1-small) | ~$25.55/month | [Cloud SQL Pricing](https://cloud.google.com/sql/pricing) |
| Cloud Storage | $0.020/GB/month | [Cloud Storage Pricing](https://cloud.google.com/storage/pricing) |

---

## 2. Hardware Sources

### GPU Specifications & Pricing
| GPU | VRAM | TDP | Est. Price | Source |
|-----|------|-----|------------|--------|
| RTX 4060 | 8 GB | 115W | $300 | [NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4060-4060ti/), [NewEgg](https://www.newegg.com) |
| RTX 4060 Ti 16GB | 16 GB | 165W | $450 | [NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4060-4060ti/) |
| RTX 3090 (used) | 24 GB | 350W | $700 | [eBay](https://www.ebay.com), secondary market |
| RTX 4090 | 24 GB | 450W | $1,800 | [NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4090/) |

### Local LLM Models
| Model | Params | VRAM (Q4) | Source |
|-------|--------|-----------|--------|
| Qwen 3 4B/7B | 4B/7.6B | 2.6/4.9 GB | [Qwen GitHub](https://github.com/QwenLM/Qwen), [HuggingFace](https://huggingface.co/Qwen) |
| Gemma 3 4B | 4B | 2.6 GB | [Google Gemma](https://ai.google.dev/gemma), [HuggingFace](https://huggingface.co/google/gemma-3-4b-it) |
| Llama 3.1 8B | 8B | 5.1 GB | [Meta Llama](https://llama.meta.com/), [HuggingFace](https://huggingface.co/meta-llama) |
| Mistral Small 3 | 24B | 14.5 GB | [Mistral AI](https://mistral.ai/), [HuggingFace](https://huggingface.co/mistralai) |

**Quantization notes:** VRAM estimates are for Q4_K_M quantization via llama.cpp or similar.

---

## 3. Regional Data (Guatemala)

### Labor Costs
| Data Point | Value | Source |
|------------|-------|--------|
| Minimum wage (2026) | Q4,252/month | [MINTRAB Guatemala](https://www.mintrabajo.gob.gt/) |
| Minimum wage (USD) | ~$552/month | Converted at Q7.70/USD |
| Hourly rate | ~$3.45/hour | 160 hours/month |

### Electricity
| Data Point | Value | Source |
|------------|-------|--------|
| Commercial rate | ~$0.18/kWh | [CNEE Guatemala](https://www.cnee.gob.gt/), local utility rates |
| Residential rate | ~$0.12/kWh | [CNEE Guatemala](https://www.cnee.gob.gt/) |

**Note:** Electricity rates vary by provider (EEGSA, ENERGUATE, etc.) and consumption tier.

### Exchange Rate
| Data Point | Value | Source |
|------------|-------|--------|
| GTQ/USD | 7.70 | [Banguat](https://www.banguat.gob.gt/) (Banco de Guatemala) |

---

## 4. Industry Research

### Multi-Tenant vs Single-Tenant
| Finding | Source |
|---------|--------|
| AWS dedicated instances: ~10% premium | [AWS EC2 Dedicated Instances](https://aws.amazon.com/ec2/pricing/dedicated-instances/) |
| Enterprise SaaS: 25-35% higher contract values for dedicated | McKinsey research (referenced in [Binadox](https://www.binadox.com/blog/multi-tenant-vs-single-tenant-saas-a-cost-benefit-analysis-for-enterprise-decision-makers/)) |
| 67% of enterprise SaaS use hybrid approach | PwC Digital IQ Survey |
| 5-10% lower churn with enterprise pricing | SaaS Capital |

### IDP Market (Document Processing)
| Finding | Source |
|---------|--------|
| LatAm IDP market: 2% global share | [MarketsandMarkets](https://www.marketsandmarkets.com/) |
| LatAm IDP growth: 23% YoY | Industry reports |
| Competitor pricing: $0.02-0.30/page | [Docsumo](https://www.docsumo.com/pricing), [Nanonets](https://nanonets.com/pricing), [ABBYY](https://www.abbyy.com/) |

### Dashboard Best Practices
| Finding | Source |
|---------|--------|
| 5-second rule for executive dashboards | [Phoenix Strategy Group](https://www.phoenixstrategy.group/blog/ultimate-guide-to-saas-dashboard-metrics) |
| 77% executives consider analytics critical | Deloitte |
| 40% faster decisions with good dashboards | [Klipfolio](https://www.klipfolio.com/resources/dashboard-examples/saas) |

---

## 5. Compliance & Security

### Certifications
| Certification | Relevance | Source |
|---------------|-----------|--------|
| SOC 2 Type II | US enterprise standard | [AICPA](https://www.aicpa.org/), [Secureframe](https://secureframe.com/blog/soc-2-vs-iso-27001) |
| ISO 27001 | International standard | [ISO](https://www.iso.org/isoiec-27001-information-security.html) |
| ~80% overlap between SOC 2 and ISO 27001 | [AICPA mapping](https://www.aicpa.org/) |
| 34% of companies lost business due to missing cert | Industry surveys |

### Data Protection (LatAm)
| Regulation | Details | Source |
|------------|---------|--------|
| LGPD (Brazil) | No strict data localization; adequate protection required | [ComplyDog](https://complydog.com/blog/brazil-lgpd-complete-data-protection-compliance-guide-saas) |
| LFPDPPP (Mexico) | No broad localization mandates | [InCountry](https://incountry.com/blog/data-residency-requirements-in-latam-brazil-mexico-and-argentina/) |
| Argentina | First LatAm with EU adequacy | [Crowell](https://www.crowell.com/en/insights/publications/latin-american-data-privacy) |
| Guatemala | No comprehensive data protection law (as of 2025) | Local research |

---

## 6. Source URLs Quick Reference

### Official Pricing
- Google AI Pricing: https://ai.google.dev/pricing
- Cloud Run Pricing: https://cloud.google.com/run/pricing
- Cloud SQL Pricing: https://cloud.google.com/sql/pricing
- Cloud Storage Pricing: https://cloud.google.com/storage/pricing

### Hardware
- NVIDIA GeForce: https://www.nvidia.com/en-us/geforce/
- NewEgg (pricing): https://www.newegg.com
- eBay (used GPUs): https://www.ebay.com

### Local LLMs
- Qwen: https://github.com/QwenLM/Qwen
- Gemma: https://ai.google.dev/gemma
- Llama: https://llama.meta.com/
- Mistral: https://mistral.ai/

### Guatemala
- MINTRAB (labor): https://www.mintrabajo.gob.gt/
- CNEE (electricity): https://www.cnee.gob.gt/
- Banguat (exchange): https://www.banguat.gob.gt/

### Industry Research
- AWS Dedicated: https://aws.amazon.com/ec2/pricing/dedicated-instances/
- AWS Multi-Tenant Security: https://aws.amazon.com/blogs/security/security-practices-in-aws-multi-tenant-saas-environments/
- Binadox Analysis: https://www.binadox.com/blog/multi-tenant-vs-single-tenant-saas-a-cost-benefit-analysis-for-enterprise-decision-makers/

### Compliance
- SOC 2 vs ISO 27001: https://secureframe.com/blog/soc-2-vs-iso-27001
- LGPD Guide: https://complydog.com/blog/brazil-lgpd-complete-data-protection-compliance-guide-saas
- LatAm Data Residency: https://incountry.com/blog/data-residency-requirements-in-latam-brazil-mexico-and-argentina/

---

## Update Schedule

| Data Category | Update Frequency | Last Updated |
|---------------|------------------|--------------|
| Gemini API Pricing | Monthly | 2026-01-05 |
| GCP Pricing | Monthly | 2026-01-05 |
| Hardware Prices | Quarterly | 2026-01-05 |
| Guatemala Costs | Annually | 2026-01-05 |
| Industry Research | As needed | 2026-01-05 |

---

## Notes for Dashboard Implementation

Each view should include a "Sources & References" expander at the bottom with:

1. **Grouped by category** — Makes it easy to find specific sources
2. **Clickable links** — All URLs should be hyperlinks
3. **Last updated date** — Shows data freshness
4. **Disclaimer** — "Prices subject to change; verify with official sources"

### View-Specific Sources

| View | Primary Sources |
|------|-----------------|
| Cost Explorer | Gemini API, GCP pricing, token estimation |
| Pricing Calculator | Guatemala labor costs, tier pricing rationale |
| Deployment Comparison | Hardware specs, electricity, local LLM models |
| Tenancy Comparison | AWS dedicated, industry research, compliance |
