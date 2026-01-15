# Dashboard Improvements Review

**Date:** 2026-01-05
**Reviewer:** Claude Code
**Dashboard URL:** http://localhost:8502

---

## Executive Summary

The MiSuper Pricing Calculator dashboard is functional and provides valuable cost analysis across 4 views. The UI follows Streamlit conventions with a clean dark theme. Below are observations and proposed improvements organized by view and category.

---

## View-by-View Review

### 1. Cost Explorer

**What I Observed:**
- Document parameters section with pages, complexity, and extraction fields inputs
- Token estimation breakdown showing input/output tokens and costs
- Cost breakdown by operation (input, output, caching)
- Volume projection chart with monthly/annual views
- Sources & References expander at bottom

**Strengths:**
- Clear token estimation with per-page breakdown
- Helpful cost breakdown visualization
- Good use of metrics cards for key figures

**Issues Identified:**
- [ ] Page title appears truncated/cut off at top
- [ ] Token estimation assumes static values - could benefit from range estimates
- [ ] Volume projection chart Y-axis could use currency formatting ($)
- [ ] No explanation of what "complexity" means for users unfamiliar with the system

**Proposed Improvements:**
1. Add tooltips/help icons explaining complexity levels (Low/Medium/High)
2. Add currency formatting to chart axes
3. Consider adding a "typical document" preset for quick estimates
4. Add visual indicator showing cost tier thresholds

---

### 2. Pricing Calculator

**What I Observed:**
- Three tier cards (Starter, Professional, Enterprise) with monthly pricing
- Per-document costs and included documents
- ROI Calculator section with sliders
- Expandable "What's Included" sections per tier
- Sources & References expander

**Strengths:**
- Clean tier card layout with visual hierarchy
- Green checkmark on recommended tier draws attention
- ROI calculator is interactive and useful
- Good breakdown of what's included per tier

**Issues Identified:**
- [ ] Tier cards lack visual differentiation beyond text
- [ ] "Est. cost at X docs/mo" could show savings vs pay-as-you-go
- [ ] ROI section appears below fold - may be missed
- [ ] No comparison table for quick tier feature comparison

**Proposed Improvements:**
1. Add subtle border/background color differentiation between tiers
2. Add a "Compare Tiers" summary table showing features side-by-side
3. Move ROI calculator higher or add anchor link
4. Add "savings" badge showing discount vs per-document rate
5. Consider adding annual pricing option with discount

---

### 3. Deployment Comparison

**What I Observed:**
- Three deployment options: Cloud, Hybrid, Full On-Prem
- Input sliders for documents/month, projection period, hardware tier
- TCO cards showing 3-year cost and monthly average
- "Cost Over Time" line chart
- Expandable details per deployment option
- Recommendation section at bottom
- Sources & References expander

**Strengths:**
- Excellent TCO comparison layout
- Green checkmark clearly identifies lowest-cost option
- Interactive sliders update calculations in real-time
- Cost Over Time chart shows crossover points well
- Hardware tier selector is intuitive

**Issues Identified:**
- [ ] "One-time" cost shown for Hybrid/On-Prem but not prominent enough
- [ ] Chart legend could be more visible
- [ ] Missing break-even point indicator on chart
- [ ] Hardware tier dropdown could show GPU specs inline
- [ ] Recommendation section may be below fold

**Proposed Improvements:**
1. Add vertical line on chart showing break-even point between options
2. Make one-time costs more visually distinct (different background?)
3. Add GPU specs tooltip to hardware tier selector
4. Add "Pros/Cons" quick summary for each deployment type
5. Consider adding sensitivity analysis (what if volume changes?)

---

### 4. Tenancy Comparison

**What I Observed:**
- Three tenancy models: Multi-Tenant, Hybrid, Single-Tenant
- Input controls for clients, industry, projection period
- Monthly cost cards with per-client breakdown
- DevOps hours estimate per model
- Isolation level indicators (Logical/Database/Full)
- Compliance tags (LGPD, HIPAA, Banking)
- Savings comparison section
- Cost Scaling chart by number of clients
- Detailed Cost Breakdown table
- Expandable sections: Security & Compliance, When to Choose Single-Tenant, Executive Summary
- Sources & References expander

**Strengths:**
- Comprehensive comparison with multiple dimensions
- DevOps hours is a unique and valuable metric
- Isolation and compliance indicators are clear
- Cost scaling chart shows dramatic differences effectively
- Executive Summary expander is perfect for stakeholders
- Cost breakdown table provides transparency

**Issues Identified:**
- [ ] Industry selector impact not immediately clear
- [ ] Compliance tags could link to more details
- [ ] Large savings numbers ($90K+) may need context
- [ ] Chart extends to 120 clients but slider defaults lower
- [ ] Color coding for isolation levels could be improved (yellow/orange similar)

**Proposed Improvements:**
1. Add explanation of how industry selection affects calculations
2. Make compliance tags clickable to show requirements
3. Add percentage context to large savings numbers
4. Sync chart X-axis range with client slider value
5. Use more distinct colors for isolation levels (e.g., yellow/blue/green)
6. Consider adding "typical client count" industry benchmarks

---

## Cross-Cutting Improvements

### UI/UX Consistency

| Issue | Current State | Recommendation |
|-------|---------------|----------------|
| Page titles | Sometimes truncated | Ensure titles fully visible |
| Metrics cards | Inconsistent sizing | Standardize card widths |
| Charts | Different styling | Unify chart color scheme |
| Expanders | Various arrow styles | Consistent expand/collapse icons |

### Navigation & Discovery

1. **Add view descriptions** - Brief subtitle explaining each view's purpose
2. **Add quick links** - Jump between related views (e.g., "See Tenancy options" from Pricing)
3. **Breadcrumb context** - Show which inputs carry across views
4. **Mobile responsiveness** - Test and optimize for smaller screens

### Data & Calculations

1. **Input validation** - Warn when values seem unrealistic
2. **Assumption transparency** - Show key assumptions (e.g., token/page ratio)
3. **Export capability** - Allow PDF/CSV export of estimates
4. **Scenario saving** - Let users save and compare scenarios

### Sources & References

The Sources & References sections are well-implemented across all views. Minor suggestions:

1. Add "Last updated" date more prominently
2. Consider grouping by "Primary" vs "Background" sources
3. Add brief context for each link (what data comes from it)

---

## Priority Matrix

### High Priority (Do First)
- [x] Add tooltips/help for complex inputs (complexity, industry effects) ✅ **IMPLEMENTED**
- [ ] Fix page title truncation (not actually an issue - was viewport artifact)
- [x] Add break-even indicator to Deployment Comparison chart ✅ **IMPLEMENTED**
- [x] Improve isolation level color coding in Tenancy Comparison ✅ **IMPLEMENTED**

### Medium Priority
- [x] Add tier comparison table to Pricing Calculator ✅ **IMPLEMENTED**
- [ ] Add export functionality (PDF quotes) — deferred to future phase
- [x] Sync chart ranges with input sliders ✅ **IMPLEMENTED**
- [ ] Add "typical values" presets — deferred to future phase

### Low Priority (Nice to Have)
- [ ] Scenario saving/comparison
- [ ] Mobile optimization
- [ ] Animated transitions between calculations
- [ ] Dark/light theme toggle

---

## Technical Notes

- Dashboard built with Streamlit (Python)
- Uses `st.radio` for view selection in sidebar
- Charts upgraded from `st.line_chart` to Altair for better control
- Dark theme is default (Streamlit theming)
- Data loaded from JSON files in `/pricing/data/`

---

## Implementation Notes (2026-01-05)

### Changes Made

#### 1. Tenancy Comparison - Isolation Colors (High Priority)
**File:** `dashboard/app.py` (lines 774-786)
**Change:** Updated isolation badge colors from yellow/orange/green to yellow/blue/green for better visual distinction.

```python
# Before
isolation_colors = {"logical": "🟡", "database": "🟠", "full": "🟢"}

# After
isolation_colors = {"logical": "🟡", "database": "🔵", "full": "🟢"}
```

Also added descriptive captions below each isolation level:
- Logical: "Row-level separation"
- Database: "Dedicated DB per client"
- Full: "Complete infrastructure isolation"

---

#### 2. Deployment Comparison - Break-Even Indicator (High Priority)
**File:** `dashboard/app.py` (lines 576-666)
**Change:** Replaced simple `st.line_chart` with Altair chart that includes:
- Red dashed vertical lines showing break-even points
- Labels on break-even lines
- Caption showing break-even months
- Proper currency formatting on Y-axis

**Logic:** Calculates intersection points using formula:
```
break_even_month = (initial_cost_B - initial_cost_A) / (monthly_cost_A - monthly_cost_B)
```

---

#### 3. Industry Guidance in Tenancy Comparison (High Priority)
**File:** `dashboard/app.py` (lines 788-797)
**Change:** Added industry-specific guidance caption below the industry selector.

Shows contextual help like:
- General: "Standard multi-tenant with LGPD compliance"
- Healthcare: "Hybrid recommended for PHI data (HIPAA)"
- Finance/Banking: "Single-tenant often required by regulators"

---

#### 4. Hardware Tier with GPU Specs (High Priority)
**File:** `dashboard/app.py` (lines 506-519)
**Change:** Added inline GPU specs to hardware tier dropdown:
- Entry: "RTX 4060 (8GB) - $300"
- Standard: "RTX 4060 Ti (16GB) - $450"
- Professional: "RTX 3090 (24GB) - $700"
- Enterprise: "RTX 4090 (24GB) - $1,800"

---

#### 5. Tier Comparison Table (Medium Priority)
**File:** `dashboard/app.py` (lines 372-403)
**Change:** Added "Compare All Tiers" expander containing:
- Feature comparison table (9 features across 3 tiers)
- Effective cost per document at different volumes (100, 500, 1K, 5K, 10K docs)
- Helpful caption explaining tier economics

---

#### 6. Tenancy Chart with Current Selection Marker (Medium Priority)
**File:** `dashboard/app.py` (lines 963-1017)
**Change:**
- Dynamic X-axis range based on current client count (extends +25 beyond selection)
- White dashed vertical line showing current selection
- "Current: N" label on the marker
- Proper currency formatting on Y-axis
- Updated caption explaining the marker

---

#### 7. Sidebar View Descriptions (Medium Priority)
**File:** `dashboard/app.py` (lines 75-96)
**Change:** Added descriptive captions below view selector:
- Cost Explorer: "Token-level cost analysis"
- Pricing Calculator: "Client pricing estimates"
- Deployment Comparison: "Cloud vs On-Prem TCO"
- Tenancy Comparison: "Multi vs Single tenant costs"

---

### Testing Results

All improvements verified via browser:

| Improvement | View | Status |
|-------------|------|--------|
| Isolation colors (Y/B/G) | Tenancy | ✅ Working |
| Break-even indicator | Deployment | ✅ Working |
| Industry guidance | Tenancy | ✅ Working |
| GPU specs in dropdown | Deployment | ✅ Working |
| Tier comparison table | Pricing | ✅ Working |
| Chart current marker | Tenancy | ✅ Working |
| View descriptions | All | ✅ Working |

---

### Files Modified

1. `dashboard/app.py` — All UI improvements
2. `dashboard/IMPROVEMENTS.md` — This documentation

### Dependencies Added

- `altair` — Already available in Streamlit, used for advanced charting

---

*Implementation completed: 2026-01-05*
