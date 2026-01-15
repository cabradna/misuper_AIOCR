# MiSuper Pricing Dashboard

Interactive pricing calculator and cost comparison tool built with Streamlit.

## Quick Start

```bash
# Install dependencies (if not already installed)
pip install streamlit pandas

# Run the dashboard
cd /path/to/MiSuper
streamlit run dashboard/app.py
```

The dashboard will open in your browser at `http://localhost:8501`.

## Views

### 1. Cost Explorer (Internal)

**Purpose:** Technical deep-dive into cost components for internal analysis.

**Features:**
- Token-level cost breakdown
- Model selection for extraction/injection
- Per-component cost attribution (LLM, hosting)
- Volume projection
- Model pricing reference

**Use cases:**
- Understanding true cost drivers
- Comparing model performance vs cost
- Validating pricing accuracy
- Internal cost analysis

### 2. Pricing Calculator (Client-Facing)

**Purpose:** Simple calculator for clients to estimate their costs.

**Features:**
- Volume-based pricing
- Tier selection (Starter/Professional/Enterprise)
- Monthly and annual projections
- ROI calculation vs manual processing
- Savings visualization

**Use cases:**
- Sales demonstrations
- Client self-service estimation
- ROI discussions
- Tier recommendations

### 3. Deployment Comparison

**Purpose:** Compare Total Cost of Ownership across deployment options.

**Features:**
- Three-way comparison (Cloud/Hybrid/Full On-Prem)
- TCO over 1-5 years
- Cost-over-time chart
- Hardware tier selection
- Recommendation based on volume

**Use cases:**
- Architecture decisions
- Enterprise sales
- On-prem vs cloud discussions
- LatAm market positioning

## Architecture

```
dashboard/
├── app.py          # Main Streamlit application
└── README.md       # This file

pricing/            # Backend module (imported by dashboard)
├── config.py       # Dynamic JSON price loader
├── calculator.py   # Cost calculation engine
├── models.py       # Data classes
└── data/           # JSON price files (editable)
```

## Dynamic Price Updates

Prices are stored in JSON files and can be updated without code changes:

```
pricing/data/
├── gemini_prices.json      # LLM API costs
├── gcp_prices.json         # Cloud hosting costs
├── hardware_tiers.json     # GPU/local LLM specs
└── guatemala_costs.json    # Local market data
```

**To update prices:**
1. Edit the relevant JSON file
2. Click "Refresh Prices" in the dashboard sidebar
3. New prices take effect immediately

**Programmatic refresh:**
```python
from pricing.config import get_config
config = get_config()
config.refresh_all()
```

## Customization

### Adding New Models

Edit `pricing/data/gemini_prices.json`:

```json
{
  "models": {
    "new-model-id": {
      "display_name": "New Model",
      "input_per_million_tokens": 1.50,
      "output_per_million_tokens": 8.00,
      "context_window": 200000,
      "notes": "Description here"
    }
  }
}
```

### Adding New Hardware Tiers

Edit `pricing/data/hardware_tiers.json`:

```json
{
  "gpu_tiers": {
    "new_tier": {
      "display_name": "New Tier",
      "gpu": "GPU Model",
      "vram_gb": 32,
      "estimated_cost_usd": 2500,
      "tdp_watts": 400,
      "max_model": "Largest Model",
      "inference_speed_tokens_per_sec": 70
    }
  }
}
```

### Modifying Pricing Tiers

Edit the `_get_tier_pricing` method in `pricing/calculator.py`:

```python
tiers = {
    PricingTier.STARTER: {
        "monthly_base": 29.0,
        "per_document_fee": 0.15,
        "included_documents": 200,
    },
    # ... add or modify tiers
}
```

## Deployment

### Local Development

```bash
streamlit run dashboard/app.py
```

### Production (Streamlit Cloud)

1. Push to GitHub
2. Connect to [share.streamlit.io](https://share.streamlit.io)
3. Deploy from repo

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install streamlit pandas
EXPOSE 8501
CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501"]
```

## Troubleshooting

### "Module not found: pricing"

Ensure you're running from the project root:
```bash
cd /path/to/MiSuper
streamlit run dashboard/app.py
```

### Prices not updating

Click "Refresh Prices" in the sidebar, or restart the app.

### Charts not rendering

Install pandas if not present:
```bash
pip install pandas
```

## Future Enhancements

Planned features for future iterations:
- [ ] Export estimates as PDF
- [ ] Client branding customization
- [ ] Historical price tracking
- [ ] Multi-currency support (GTQ)
- [ ] Integration with actual usage metrics
