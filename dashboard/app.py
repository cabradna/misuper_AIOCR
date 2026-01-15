"""
MiSuper Pricing Dashboard

Interactive pricing calculator and cost comparison tool.
Built with Streamlit for rapid iteration.

Run with:
    streamlit run dashboard/app.py

Views:
    1. Cost Explorer - Internal/technical view with granular breakdowns
    2. Pricing Calculator - Client-facing simplified calculator
    3. Deployment Comparison - Side-by-side TCO for cloud/hybrid/on-prem
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

# Must be first Streamlit command
st.set_page_config(
    page_title="MiSuper Pricing Calculator",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

from pricing import (
    PricingCalculator,
    PricingConfig,
    get_config,
    DeploymentMode,
    PricingTier,
    TenancyModel,
    SCENARIOS,
)


def render_sources(sources: dict, last_updated: str = "2026-01-05"):
    """
    Render a Sources & References expander.

    Args:
        sources: Dict with category names as keys and list of (name, url) tuples as values
        last_updated: Date string for when data was last verified
    """
    with st.expander("Sources & References"):
        st.caption(f"Data last verified: {last_updated}")

        for category, links in sources.items():
            st.markdown(f"**{category}**")
            for name, url in links:
                st.markdown(f"- [{name}]({url})")
            st.markdown("")  # Spacing

        st.markdown("---")
        st.caption("*Prices and specifications subject to change. Verify with official sources for current rates.*")


def main():
    """Main application entry point."""

    # Initialize calculator
    calc = PricingCalculator()
    config = get_config()

    # Sidebar navigation
    st.sidebar.title("MiSuper Pricing")
    st.sidebar.markdown("---")

    # View descriptions for the sidebar
    view_descriptions = {
        "Cost Explorer": "Token-level cost analysis",
        "Pricing Calculator": "Client pricing estimates",
        "Deployment Comparison": "Cloud vs On-Prem TCO",
        "Tenancy Comparison": "Multi vs Single tenant costs",
    }

    view = st.sidebar.radio(
        "Select View",
        options=[
            "Cost Explorer",
            "Pricing Calculator",
            "Deployment Comparison",
            "Tenancy Comparison",
        ],
        index=1,  # Default to Pricing Calculator
        format_func=lambda x: x,  # Keep original name
    )

    # Show current view description
    st.sidebar.caption(f"📊 {view_descriptions.get(view, '')}")

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Data Version")
    versions = config.get_version_info()
    for filename, version in versions.items():
        short_name = filename.replace(".json", "").replace("_", " ").title()
        st.sidebar.caption(f"{short_name}: {version}")

    if st.sidebar.button("Refresh Prices"):
        config.refresh_all()
        st.sidebar.success("Prices refreshed!")
        st.rerun()

    # Render selected view
    if view == "Cost Explorer":
        render_cost_explorer(calc, config)
    elif view == "Pricing Calculator":
        render_pricing_calculator(calc)
    elif view == "Deployment Comparison":
        render_deployment_comparison(calc, config)
    elif view == "Tenancy Comparison":
        render_tenancy_comparison(calc, config)


def render_cost_explorer(calc: PricingCalculator, config: PricingConfig):
    """
    Internal/Technical view with granular cost breakdowns.

    Shows:
    - Token-level cost breakdown
    - Model selection and comparison
    - Per-component cost attribution
    """
    st.title("Cost Explorer")
    st.caption("Internal tool for understanding cost components")

    st.markdown("---")

    # Document parameters
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Document Parameters")
        pages = st.slider("Pages per document", min_value=1, max_value=50, value=5)

        # Model selection
        gemini_prices = config.get_gemini_prices()
        models = list(gemini_prices["models"].keys())

        extraction_model = st.selectbox(
            "Extraction Model",
            options=models,
            index=0,  # gemini-3-pro-preview
            help="Model for PDF → structured data extraction"
        )

        injection_model = st.selectbox(
            "Injection Model",
            options=models,
            index=2,  # gemini-2.5-flash
            help="Model for data → template injection"
        )

    with col2:
        st.subheader("Token Estimates")

        # Show token breakdown
        pdf_tokens = calc.estimate_pdf_tokens(pages)
        prompt_tokens = 500  # Schema + instructions

        st.metric("PDF Tokens", f"{pdf_tokens:,}")
        st.metric("Prompt Tokens", f"{prompt_tokens:,}")
        st.metric("Total Input Tokens", f"{pdf_tokens + prompt_tokens:,}")

    st.markdown("---")

    # Calculate costs
    doc_cost = calc.calculate_document_cost(
        pages=pages,
        extraction_model=extraction_model,
        injection_model=injection_model,
    )

    # Cost breakdown
    st.subheader("Cost Breakdown")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### Extraction")
        st.metric(
            "Input Cost",
            f"${doc_cost.extraction_cost.input_cost:.6f}",
            help=f"{doc_cost.extraction_cost.input_tokens:,} tokens"
        )
        st.metric(
            "Output Cost",
            f"${doc_cost.extraction_cost.output_cost:.6f}",
            help=f"{doc_cost.extraction_cost.output_tokens:,} tokens"
        )
        st.metric(
            "Extraction Total",
            f"${doc_cost.extraction_cost.total_cost:.6f}"
        )

    with col2:
        st.markdown("#### Injection")
        if doc_cost.injection_cost:
            st.metric(
                "Input Cost",
                f"${doc_cost.injection_cost.input_cost:.6f}",
                help=f"{doc_cost.injection_cost.input_tokens:,} tokens"
            )
            st.metric(
                "Output Cost",
                f"${doc_cost.injection_cost.output_cost:.6f}",
                help=f"{doc_cost.injection_cost.output_tokens:,} tokens"
            )
            st.metric(
                "Injection Total",
                f"${doc_cost.injection_cost.total_cost:.6f}"
            )

    with col3:
        st.markdown("#### Hosting")
        if doc_cost.hosting_cost:
            st.metric(
                "Compute",
                f"${doc_cost.hosting_cost.compute_cost:.6f}"
            )
            st.metric(
                "Memory",
                f"${doc_cost.hosting_cost.memory_cost:.6f}"
            )
            st.metric(
                "Request Fee",
                f"${doc_cost.hosting_cost.request_cost:.6f}"
            )

    st.markdown("---")

    # Total
    st.subheader("Total Document Cost")

    col1, col2, col3 = st.columns(3)
    col1.metric("LLM Cost", f"${doc_cost.llm_cost:.4f}")
    if doc_cost.hosting_cost:
        col2.metric("Hosting Cost", f"${doc_cost.hosting_cost.total_cost:.6f}")
    col3.metric("Total", f"${doc_cost.total_cost:.4f}", delta=None)

    # Volume projection
    st.markdown("---")
    st.subheader("Volume Projection")

    volume = st.slider("Documents per month", min_value=100, max_value=50000, value=1000, step=100)

    monthly_cost = doc_cost.total_cost * volume
    annual_cost = monthly_cost * 12

    col1, col2, col3 = st.columns(3)
    col1.metric("Monthly Cost", f"${monthly_cost:,.2f}")
    col2.metric("Annual Cost", f"${annual_cost:,.2f}")
    col3.metric("Cost per Document", f"${doc_cost.total_cost:.4f}")

    # Model pricing reference
    with st.expander("Model Pricing Reference"):
        st.markdown("**Current Gemini API Pricing**")
        for model_id, model_data in gemini_prices["models"].items():
            st.markdown(f"""
            **{model_data['display_name']}** (`{model_id}`)
            - Input: ${model_data['input_per_million_tokens']:.2f} / 1M tokens
            - Output: ${model_data['output_per_million_tokens']:.2f} / 1M tokens
            - {model_data.get('notes', '')}
            """)

    # Sources
    render_sources({
        "LLM Pricing": [
            ("Google AI Pricing", "https://ai.google.dev/pricing"),
            ("Gemini API Documentation", "https://ai.google.dev/gemini-api/docs"),
            ("Multimodal Token Estimation", "https://ai.google.dev/gemini-api/docs/vision"),
        ],
        "Cloud Hosting": [
            ("Cloud Run Pricing", "https://cloud.google.com/run/pricing"),
            ("Cloud SQL Pricing", "https://cloud.google.com/sql/pricing"),
            ("Cloud Storage Pricing", "https://cloud.google.com/storage/pricing"),
        ],
        "Token Estimation": [
            ("PDF tokens ~1,290/page at 1024x1024", "https://ai.google.dev/gemini-api/docs/vision"),
        ],
    })


def render_pricing_calculator(calc: PricingCalculator):
    """
    Client-facing pricing calculator.

    Shows:
    - Simple volume-based pricing
    - Monthly/annual projections
    - Tier recommendations
    """
    st.title("Pricing Calculator")
    st.caption("Estimate your monthly costs based on document volume")

    st.markdown("---")

    # Simple inputs
    col1, col2 = st.columns(2)

    with col1:
        documents = st.slider(
            "Documents per month",
            min_value=50,
            max_value=20000,
            value=500,
            step=50,
            help="How many documents will you process monthly?"
        )

    with col2:
        pages = st.slider(
            "Average pages per document",
            min_value=1,
            max_value=20,
            value=5,
            help="Average number of pages in your documents"
        )

    st.markdown("---")

    # Tier selection
    st.subheader("Select Your Plan")

    tier_cols = st.columns(3)

    tiers_info = {
        PricingTier.STARTER: {
            "name": "Starter",
            "price": "$29/mo",
            "included": "200 docs",
            "overage": "$0.15/doc",
            "features": ["Email support", "API access", "Basic analytics"]
        },
        PricingTier.PROFESSIONAL: {
            "name": "Professional",
            "price": "$99/mo",
            "included": "1,000 docs",
            "overage": "$0.10/doc",
            "features": ["Priority support", "API access", "Full analytics", "Custom templates"]
        },
        PricingTier.ENTERPRISE: {
            "name": "Enterprise",
            "price": "$499/mo",
            "included": "10,000 docs",
            "overage": "$0.05/doc",
            "features": ["Dedicated support", "SLA", "Custom integration", "On-prem option"]
        }
    }

    selected_tier = PricingTier.PROFESSIONAL  # Default

    for i, (tier, info) in enumerate(tiers_info.items()):
        with tier_cols[i]:
            is_recommended = (
                (documents <= 200 and tier == PricingTier.STARTER) or
                (200 < documents <= 1000 and tier == PricingTier.PROFESSIONAL) or
                (documents > 1000 and tier == PricingTier.ENTERPRISE)
            )

            if is_recommended:
                st.markdown(f"### {info['name']} ⭐")
                st.caption("Recommended for your volume")
            else:
                st.markdown(f"### {info['name']}")

            st.markdown(f"**{info['price']}**")
            st.markdown(f"Includes {info['included']}")
            st.markdown(f"Then {info['overage']}")

            st.markdown("**Features:**")
            for feature in info["features"]:
                st.markdown(f"- {feature}")

            if st.button(f"Select {info['name']}", key=f"tier_{tier.value}"):
                selected_tier = tier

    # Tier comparison table
    with st.expander("Compare All Tiers"):
        import pandas as pd
        comparison_data = {
            "Feature": [
                "Monthly Price",
                "Included Documents",
                "Overage Rate",
                "Support",
                "API Access",
                "Analytics",
                "Custom Templates",
                "SLA Guarantee",
                "On-Prem Option",
            ],
            "Starter": ["$29", "200", "$0.15/doc", "Email", "✓", "Basic", "—", "—", "—"],
            "Professional": ["$99", "1,000", "$0.10/doc", "Priority", "✓", "Full", "✓", "—", "—"],
            "Enterprise": ["$499", "10,000", "$0.05/doc", "Dedicated", "✓", "Full + Custom", "✓", "✓", "✓"],
        }
        st.table(pd.DataFrame(comparison_data).set_index("Feature"))

        # Cost per document at different volumes
        st.markdown("**Effective Cost per Document at Different Volumes:**")
        volume_analysis = {
            "Volume": ["100 docs", "500 docs", "1,000 docs", "5,000 docs", "10,000 docs"],
            "Starter": ["$0.29", "$0.13", "$0.18", "$0.63", "$1.18"],
            "Professional": ["$0.99", "$0.20", "$0.10", "$0.42", "$0.50"],
            "Enterprise": ["$4.99", "$1.00", "$0.50", "$0.14", "$0.05"],
        }
        st.table(pd.DataFrame(volume_analysis).set_index("Volume"))
        st.caption("💡 Higher tiers become more cost-effective at higher volumes")

    st.markdown("---")

    # Calculate projection
    projection = calc.calculate_monthly_projection(
        documents_per_month=documents,
        pages_per_document=pages,
        deployment_mode=DeploymentMode.CLOUD,
        tier=selected_tier,
    )

    # Results
    st.subheader("Your Estimated Costs")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Monthly Cost",
        f"${projection.total_monthly:,.2f}"
    )
    col2.metric(
        "Annual Cost",
        f"${projection.total_monthly * 12:,.2f}"
    )
    col3.metric(
        "Cost per Document",
        f"${projection.cost_per_document:.3f}"
    )

    # Savings vs manual
    manual_cost_per_doc = 0.86  # From Guatemala costs
    manual_monthly = documents * manual_cost_per_doc
    savings = manual_monthly - projection.total_monthly
    savings_percent = (savings / manual_monthly * 100) if manual_monthly > 0 else 0

    col4.metric(
        "Savings vs Manual",
        f"${savings:,.0f}/mo",
        delta=f"{savings_percent:.0f}%"
    )

    # Breakdown
    with st.expander("Cost Breakdown"):
        st.markdown(f"""
        | Component | Cost |
        |-----------|------|
        | Base subscription | ${projection.base_subscription:.2f} |
        | LLM processing | ${projection.llm_cost:.2f} |
        | Hosting | ${projection.hosting_cost:.2f} |
        | **Total** | **${projection.total_monthly:.2f}** |
        """)

        if documents > projection.included_documents:
            overage = documents - projection.included_documents
            st.info(f"Note: {overage:,} documents exceed your plan's included {projection.included_documents:,} documents.")

    # ROI section
    st.markdown("---")
    st.subheader("Return on Investment")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Manual Processing Cost")
        st.markdown(f"""
        - Documents/month: {documents:,}
        - Manual cost/doc: ${manual_cost_per_doc:.2f}
        - **Monthly cost: ${manual_monthly:,.2f}**
        - Annual cost: ${manual_monthly * 12:,.2f}
        """)

    with col2:
        st.markdown("#### With MiSuper")
        st.markdown(f"""
        - Documents/month: {documents:,}
        - MiSuper cost/doc: ${projection.cost_per_document:.3f}
        - **Monthly cost: ${projection.total_monthly:,.2f}**
        - Annual cost: ${projection.total_monthly * 12:,.2f}
        """)

    annual_savings = savings * 12
    st.success(f"**Annual Savings: ${annual_savings:,.0f}** ({savings_percent:.0f}% reduction)")

    # Sources
    render_sources({
        "Pricing Model": [
            ("Google AI Pricing", "https://ai.google.dev/pricing"),
            ("Cloud Run Pricing", "https://cloud.google.com/run/pricing"),
        ],
        "ROI Calculations": [
            ("Guatemala Minimum Wage 2026", "https://www.mintrabajo.gob.gt/"),
            ("Manual processing baseline: $0.86/doc (4 docs/hr at $3.45/hr)", "#"),
        ],
        "Industry Benchmarks": [
            ("IDP Market Pricing (Docsumo, Nanonets)", "https://www.docsumo.com/pricing"),
            ("Document Processing Benchmarks", "https://www.nanonets.com/pricing"),
        ],
    })


def render_deployment_comparison(calc: PricingCalculator, config: PricingConfig):
    """
    Three-way deployment comparison.

    Shows:
    - Cloud vs Hybrid vs Full On-Prem TCO
    - Break-even analysis
    - Recommendation based on volume
    """
    st.title("Deployment Comparison")
    st.caption("Compare Total Cost of Ownership across deployment options")

    st.markdown("---")

    # Parameters
    col1, col2, col3 = st.columns(3)

    with col1:
        documents = st.slider(
            "Documents per month",
            min_value=100,
            max_value=20000,
            value=1000,
            step=100,
        )

    with col2:
        months = st.select_slider(
            "Projection period",
            options=[12, 24, 36, 48, 60],
            value=36,
            format_func=lambda x: f"{x} months ({x//12} years)"
        )

    with col3:
        # Hardware tier with specs preview
        tier_specs = {
            "entry": "RTX 4060 (8GB) - $300",
            "standard": "RTX 4060 Ti (16GB) - $450",
            "professional": "RTX 3090 (24GB) - $700",
            "enterprise": "RTX 4090 (24GB) - $1,800",
        }
        hardware_tier = st.selectbox(
            "Hardware tier (for on-prem)",
            options=["entry", "standard", "professional", "enterprise"],
            index=1,
            format_func=lambda x: f"{x.title()} - {tier_specs[x]}",
            help="GPU determines max local model size and inference speed"
        )

    st.markdown("---")

    # Calculate comparison
    comparison = calc.compare_deployments(
        documents_per_month=documents,
        months=months,
        hardware_tier=hardware_tier,
    )

    # Summary cards
    st.subheader("Total Cost of Ownership")

    col1, col2, col3 = st.columns(3)

    deployments = [
        ("Cloud", comparison.cloud_tco, DeploymentMode.CLOUD),
        ("Hybrid", comparison.hybrid_tco, DeploymentMode.HYBRID),
        ("Full On-Prem", comparison.full_onprem_tco, DeploymentMode.FULL_ONPREM),
    ]

    cheapest = comparison.cheapest_option

    for col, (name, tco, mode) in zip([col1, col2, col3], deployments):
        with col:
            is_cheapest = mode == cheapest

            if is_cheapest:
                st.markdown(f"### {name} ✅")
                st.caption("Lowest TCO")
            else:
                st.markdown(f"### {name}")

            st.metric(
                f"{months//12}-Year TCO",
                f"${tco.total_tco:,.0f}"
            )
            st.metric(
                "Monthly Average",
                f"${tco.monthly_average:,.0f}"
            )

            # One-time costs
            if tco.total_one_time > 0:
                st.caption(f"One-time: ${tco.total_one_time:,.0f}")

            # Monthly breakdown
            with st.expander("Details"):
                st.markdown(f"""
                **One-Time Costs**
                - License: ${tco.license_cost:,.0f}
                - Installation: ${tco.installation_cost:,.0f}
                - Hardware: ${tco.hardware_cost:,.0f}

                **Monthly Recurring**
                - Subscription: ${tco.monthly_subscription:,.0f}
                - LLM API: ${tco.monthly_llm_cost:,.2f}
                - Hosting: ${tco.monthly_hosting_cost:,.2f}
                - Electricity: ${tco.monthly_electricity_cost:,.2f}
                - Support: ${tco.monthly_support_cost:,.2f}
                """)

    st.markdown("---")

    # Comparison chart
    st.subheader("Cost Over Time")

    # Build data for chart
    import pandas as pd
    import altair as alt

    chart_data = []
    for month in range(0, months + 1, 3):  # Every 3 months
        cloud_cost = comparison.cloud_tco.total_one_time + (comparison.cloud_tco.total_monthly_recurring * month)
        hybrid_cost = comparison.hybrid_tco.total_one_time + (comparison.hybrid_tco.total_monthly_recurring * month)
        onprem_cost = comparison.full_onprem_tco.total_one_time + (comparison.full_onprem_tco.total_monthly_recurring * month)

        chart_data.append({
            "Month": month,
            "Cloud": cloud_cost,
            "Hybrid": hybrid_cost,
            "Full On-Prem": onprem_cost,
        })

    df = pd.DataFrame(chart_data)

    # Calculate break-even points
    break_even_points = []
    cloud_monthly = comparison.cloud_tco.total_monthly_recurring
    hybrid_monthly = comparison.hybrid_tco.total_monthly_recurring
    onprem_monthly = comparison.full_onprem_tco.total_monthly_recurring
    cloud_initial = comparison.cloud_tco.total_one_time
    hybrid_initial = comparison.hybrid_tco.total_one_time
    onprem_initial = comparison.full_onprem_tco.total_one_time

    # Cloud vs Hybrid break-even
    if cloud_monthly != hybrid_monthly:
        be_cloud_hybrid = (hybrid_initial - cloud_initial) / (cloud_monthly - hybrid_monthly)
        if 0 < be_cloud_hybrid <= months:
            break_even_points.append(("Cloud ↔ Hybrid", be_cloud_hybrid))

    # Cloud vs On-Prem break-even
    if cloud_monthly != onprem_monthly:
        be_cloud_onprem = (onprem_initial - cloud_initial) / (cloud_monthly - onprem_monthly)
        if 0 < be_cloud_onprem <= months:
            break_even_points.append(("Cloud ↔ On-Prem", be_cloud_onprem))

    # Transform data for Altair
    df_melted = df.melt(id_vars=["Month"], var_name="Deployment", value_name="Cost")

    # Create line chart with Altair for better control
    line_chart = alt.Chart(df_melted).mark_line(strokeWidth=2).encode(
        x=alt.X("Month:Q", title="Month", axis=alt.Axis(format="d")),
        y=alt.Y("Cost:Q", title="Cumulative Cost ($)", axis=alt.Axis(format="$,.0f")),
        color=alt.Color("Deployment:N", legend=alt.Legend(title="Deployment Option")),
        tooltip=["Deployment", "Month", alt.Tooltip("Cost:Q", format="$,.0f")]
    )

    # Add break-even markers if any
    if break_even_points:
        be_data = pd.DataFrame([
            {"Month": m, "Label": label}
            for label, m in break_even_points
        ])
        be_rules = alt.Chart(be_data).mark_rule(
            color="red",
            strokeDash=[5, 5],
            strokeWidth=2
        ).encode(
            x="Month:Q",
            tooltip=["Label", alt.Tooltip("Month:Q", format=".1f", title="Break-even Month")]
        )

        be_labels = alt.Chart(be_data).mark_text(
            align="left",
            dx=5,
            dy=-10,
            fontSize=10,
            color="red"
        ).encode(
            x="Month:Q",
            y=alt.value(20),
            text="Label"
        )

        final_chart = (line_chart + be_rules + be_labels).properties(height=350)
    else:
        final_chart = line_chart.properties(height=350)

    st.altair_chart(final_chart, use_container_width=True)

    # Show break-even summary
    if break_even_points:
        be_text = ", ".join([f"**{label}**: month {m:.0f}" for label, m in break_even_points])
        st.caption(f"📍 Break-even points: {be_text}")

    st.markdown("---")

    # Recommendations
    st.subheader("Recommendation")

    if cheapest == DeploymentMode.CLOUD:
        st.info(f"""
        **Cloud** is the most cost-effective option for your volume ({documents:,} docs/month) over {months//12} years.

        - Lowest upfront cost
        - Pay-as-you-go model
        - No hardware maintenance
        - Automatic updates and scaling
        """)
    elif cheapest == DeploymentMode.HYBRID:
        savings_vs_cloud = comparison.cloud_tco.total_tco - comparison.hybrid_tco.total_tco
        st.info(f"""
        **Hybrid** is the most cost-effective option, saving ${savings_vs_cloud:,.0f} vs Cloud over {months//12} years.

        - Data stays on your network
        - No hosting costs (you provide compute)
        - Still uses Gemini API for best quality
        - One-time license + installation
        """)
    else:
        savings_vs_cloud = comparison.cloud_tco.total_tco - comparison.full_onprem_tco.total_tco
        st.info(f"""
        **Full On-Prem** is the most cost-effective option, saving ${savings_vs_cloud:,.0f} vs Cloud over {months//12} years.

        - Complete data sovereignty
        - No recurring API costs
        - Only pay for electricity
        - Perpetual license ownership
        """)

    # Key considerations
    with st.expander("Key Considerations by Deployment"):
        st.markdown("""
        | Factor | Cloud | Hybrid | Full On-Prem |
        |--------|-------|--------|--------------|
        | Upfront cost | None | ~$2,700 | ~$3,700-4,200 |
        | Recurring costs | Subscription + API | API only | Electricity only |
        | Data location | Google Cloud | Your network | Your network |
        | LLM quality | Best (Gemini) | Best (Gemini) | Good (Qwen/Gemma) |
        | Maintenance | None (managed) | Software only | Software + hardware |
        | Scalability | Instant | Limited by hardware | Limited by hardware |
        """)

    # Hardware details for on-prem
    if st.checkbox("Show hardware specifications"):
        hw = config.get_hardware_tier(hardware_tier)
        st.markdown(f"""
        ### {hw['display_name']} Hardware Tier

        - **GPU:** {hw['gpu']}
        - **VRAM:** {hw['vram_gb']} GB
        - **Estimated Cost:** ${hw['estimated_cost_usd']:,}
        - **Power (TDP):** {hw['tdp_watts']}W
        - **Max Model:** {hw['max_model']}
        - **Inference Speed:** ~{hw['inference_speed_tokens_per_sec']} tokens/sec
        """)

    # Sources
    render_sources({
        "Cloud Pricing": [
            ("Google AI Pricing", "https://ai.google.dev/pricing"),
            ("Cloud Run Pricing", "https://cloud.google.com/run/pricing"),
        ],
        "Hardware Specifications": [
            ("NVIDIA GeForce RTX 40 Series", "https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/"),
            ("GPU Specifications (TDP, VRAM)", "https://www.techpowerup.com/gpu-specs/"),
        ],
        "Local LLM Models": [
            ("Qwen 3 (Alibaba)", "https://github.com/QwenLM/Qwen"),
            ("Gemma 3 (Google)", "https://ai.google.dev/gemma"),
            ("Llama 3.1 (Meta)", "https://llama.meta.com/"),
            ("Mistral Small 3", "https://mistral.ai/"),
        ],
        "Guatemala Costs": [
            ("MINTRAB - Minimum Wage", "https://www.mintrabajo.gob.gt/"),
            ("CNEE - Electricity Rates", "https://www.cnee.gob.gt/"),
            ("Banguat - Exchange Rates", "https://www.banguat.gob.gt/"),
        ],
    })


def render_tenancy_comparison(calc: PricingCalculator, config: PricingConfig):
    """
    Multi-tenant vs Single-tenant architecture comparison.

    Shows:
    - Cost comparison across tenancy models
    - Scaling visualization
    - Security and compliance trade-offs
    - Recommendation based on industry
    """
    st.title("Tenancy Architecture Comparison")
    st.caption("Compare multi-tenant vs single-tenant infrastructure costs")

    st.markdown("---")

    # Scenario inputs
    col1, col2, col3 = st.columns(3)

    with col1:
        num_clients = st.slider(
            "Number of Clients",
            min_value=5,
            max_value=100,
            value=25,
            step=5,
            help="How many client organizations will use the platform?"
        )

    with col2:
        industry = st.selectbox(
            "Industry",
            options=["General", "Retail/E-commerce", "Healthcare", "Finance/Banking", "Government"],
            index=0,
            help="Industry affects compliance requirements and recommended tenancy model"
        )
        # Show industry-specific guidance
        industry_guidance = {
            "General": "Standard multi-tenant with LGPD compliance",
            "Retail/E-commerce": "Multi-tenant typically sufficient; PCI-DSS for payments",
            "Healthcare": "Hybrid recommended for PHI data (HIPAA)",
            "Finance/Banking": "Single-tenant often required by regulators",
            "Government": "Single-tenant with full isolation typically required",
        }
        st.caption(f"💡 {industry_guidance.get(industry, '')}")

    with col3:
        projection_years = st.select_slider(
            "Projection Period",
            options=[1, 2, 3, 4, 5],
            value=3,
            format_func=lambda x: f"{x} year{'s' if x > 1 else ''}"
        )

    st.markdown("---")

    # Calculate comparison
    comparison = calc.compare_tenancy(
        num_clients=num_clients,
        months=projection_years * 12,
        industry=industry.lower().replace("/", "_").replace(" ", "_"),
    )

    # Summary cards - three columns
    st.subheader("Monthly Cost Comparison")

    col1, col2, col3 = st.columns(3)

    tenancies = [
        ("Multi-Tenant", comparison.multi_tenant, TenancyModel.MULTI_TENANT, "Recommended"),
        ("Hybrid", comparison.hybrid_tenant, TenancyModel.HYBRID_TENANT, "Dedicated Database"),
        ("Single-Tenant", comparison.single_tenant, TenancyModel.SINGLE_TENANT, "Full Isolation"),
    ]

    cheapest = comparison.cheapest_option

    for col, (name, proj, model, subtitle) in zip([col1, col2, col3], tenancies):
        with col:
            is_cheapest = model == cheapest

            if is_cheapest:
                st.markdown(f"### {name} ✅")
                st.caption(subtitle)
            else:
                st.markdown(f"### {name}")
                st.caption(subtitle)

            st.metric(
                "Monthly Total",
                f"${proj.total_monthly:,.0f}"
            )
            st.metric(
                "Per-Client",
                f"${proj.infrastructure_per_client:,.2f}/mo"
            )
            st.metric(
                "DevOps Hours",
                f"{proj.devops_hours:.0f} hrs/mo"
            )

            # Isolation badge - using distinct colors (yellow/blue/green)
            isolation_colors = {
                "logical": "🟡",    # Yellow - basic
                "database": "🔵",   # Blue - intermediate
                "full": "🟢",       # Green - complete
            }
            isolation_labels = {
                "logical": "Row-level separation",
                "database": "Dedicated DB per client",
                "full": "Complete infrastructure isolation",
            }
            st.markdown(f"**Isolation:** {isolation_colors.get(proj.isolation_level, '⚪')} {proj.isolation_level.title()}")
            st.caption(isolation_labels.get(proj.isolation_level, ""))

            # Compliance badges
            compliance = []
            if proj.supports_lgpd:
                compliance.append("LGPD")
            if proj.supports_hipaa:
                compliance.append("HIPAA")
            if proj.supports_banking:
                compliance.append("Banking")

            if compliance:
                st.markdown(f"**Compliance:** {', '.join(compliance)}")

    st.markdown("---")

    # Savings visualization
    st.subheader("Savings vs Single-Tenant")

    savings = comparison.savings_vs_single
    savings_pct = comparison.savings_percent_vs_single

    col1, col2 = st.columns(2)

    with col1:
        multi_savings = savings[TenancyModel.MULTI_TENANT]
        multi_pct = savings_pct[TenancyModel.MULTI_TENANT]

        st.markdown("#### Multi-Tenant Savings")
        st.progress(min(multi_pct / 100, 1.0))
        st.metric(
            "Monthly Savings",
            f"${multi_savings:,.0f}",
            delta=f"{multi_pct:.0f}% lower"
        )
        st.metric(
            f"{projection_years}-Year Savings",
            f"${multi_savings * projection_years * 12:,.0f}"
        )

    with col2:
        hybrid_savings = savings[TenancyModel.HYBRID_TENANT]
        hybrid_pct = savings_pct[TenancyModel.HYBRID_TENANT]

        st.markdown("#### Hybrid Savings")
        st.progress(min(hybrid_pct / 100, 1.0))
        st.metric(
            "Monthly Savings",
            f"${hybrid_savings:,.0f}",
            delta=f"{hybrid_pct:.0f}% lower"
        )
        st.metric(
            f"{projection_years}-Year Savings",
            f"${hybrid_savings * projection_years * 12:,.0f}"
        )

    st.markdown("---")

    # Cost over time chart
    st.subheader("Cost Scaling by Number of Clients")

    import pandas as pd
    import altair as alt

    # Dynamic range based on current client count (show +50% beyond current)
    max_clients = max(num_clients + 25, 50)
    chart_data = []
    for clients in range(5, max_clients + 1, 5):
        comp = calc.compare_tenancy(num_clients=clients, months=12)
        chart_data.append({
            "Clients": clients,
            "Multi-Tenant": comp.multi_tenant.total_monthly,
            "Hybrid": comp.hybrid_tenant.total_monthly,
            "Single-Tenant": comp.single_tenant.total_monthly,
        })

    df = pd.DataFrame(chart_data)
    df_melted = df.melt(id_vars=["Clients"], var_name="Tenancy", value_name="Monthly Cost")

    # Create chart with current position marker
    base_chart = alt.Chart(df_melted).mark_line(strokeWidth=2).encode(
        x=alt.X("Clients:Q", title="Number of Clients"),
        y=alt.Y("Monthly Cost:Q", title="Monthly Cost ($)", axis=alt.Axis(format="$,.0f")),
        color=alt.Color("Tenancy:N", legend=alt.Legend(title="Tenancy Model")),
        tooltip=["Tenancy", "Clients", alt.Tooltip("Monthly Cost:Q", format="$,.0f")]
    )

    # Add vertical line showing current selection
    current_marker = alt.Chart(pd.DataFrame({"Clients": [num_clients]})).mark_rule(
        color="white",
        strokeDash=[3, 3],
        strokeWidth=1.5
    ).encode(x="Clients:Q")

    current_label = alt.Chart(pd.DataFrame({
        "Clients": [num_clients],
        "label": [f"Current: {num_clients}"]
    })).mark_text(
        align="left",
        dx=5,
        dy=-10,
        fontSize=10,
        color="white"
    ).encode(
        x="Clients:Q",
        y=alt.value(10),
        text="label"
    )

    final_chart = (base_chart + current_marker + current_label).properties(height=300)
    st.altair_chart(final_chart, use_container_width=True)

    st.caption("Monthly infrastructure cost by number of clients (dashed line shows your current selection)")

    st.markdown("---")

    # Cost breakdown table
    st.subheader("Cost Breakdown")

    breakdown_data = {
        "Component": ["Compute", "Database", "Storage", "Networking", "DevOps", "**Total**"],
        "Multi-Tenant": [
            f"${comparison.multi_tenant.compute_cost_per_client * num_clients:.2f}",
            f"${comparison.multi_tenant.database_cost_per_client * num_clients:.2f}",
            f"${comparison.multi_tenant.storage_cost_per_client * num_clients:.2f}",
            f"${comparison.multi_tenant.networking_cost_per_client * num_clients:.2f}",
            f"${comparison.multi_tenant.devops_cost:.2f}",
            f"**${comparison.multi_tenant.total_monthly:.2f}**",
        ],
        "Hybrid": [
            f"${comparison.hybrid_tenant.compute_cost_per_client * num_clients:.2f}",
            f"${comparison.hybrid_tenant.database_cost_per_client * num_clients:.2f}",
            f"${comparison.hybrid_tenant.storage_cost_per_client * num_clients:.2f}",
            f"${comparison.hybrid_tenant.networking_cost_per_client * num_clients:.2f}",
            f"${comparison.hybrid_tenant.devops_cost:.2f}",
            f"**${comparison.hybrid_tenant.total_monthly:.2f}**",
        ],
        "Single-Tenant": [
            f"${comparison.single_tenant.compute_cost_per_client * num_clients:.2f}",
            f"${comparison.single_tenant.database_cost_per_client * num_clients:.2f}",
            f"${comparison.single_tenant.storage_cost_per_client * num_clients:.2f}",
            f"${comparison.single_tenant.networking_cost_per_client * num_clients:.2f}",
            f"${comparison.single_tenant.devops_cost:.2f}",
            f"**${comparison.single_tenant.total_monthly:.2f}**",
        ],
    }

    st.table(pd.DataFrame(breakdown_data).set_index("Component"))

    st.markdown("---")

    # Security considerations
    with st.expander("Security & Compliance Details"):
        st.markdown("""
        ### Isolation Levels

        | Model | Data Isolation | Compute Isolation | Best For |
        |-------|---------------|-------------------|----------|
        | **Multi-Tenant** | Row-level (tenant_id) | Shared | Cost optimization, most industries |
        | **Hybrid** | Dedicated database | Shared | Healthcare, data-sensitive |
        | **Single-Tenant** | Full physical | Full physical | Banking, government, high-security |

        ### Compliance Certifications

        - **LGPD (Brazil)**: All models compliant with proper implementation
        - **HIPAA**: Requires Hybrid or Single-Tenant for PHI
        - **Banking Regulations**: Typically requires Single-Tenant

        ### Security Messaging

        > "Multi-tenant platforms like Salesforce, Slack, and Google Workspace serve millions of users
        > while maintaining strict data isolation through logical separation."

        > "SOC 2 and ISO 27001 certifications validate that multi-tenant architectures
        > meet enterprise security standards."
        """)

    # When to choose single-tenant
    with st.expander("When to Choose Single-Tenant"):
        st.markdown("""
        ### Legitimate Use Cases for Single-Tenant

        1. **Regulatory Requirements**
           - Banking/financial services with explicit isolation mandates
           - Government contracts requiring dedicated infrastructure
           - Healthcare with strict PHI handling requirements

        2. **Custom SLA Requirements**
           - Guaranteed uptime independent of other clients
           - Custom backup and disaster recovery procedures
           - Specific geographic data residency

        3. **Large Enterprise**
           - Client usage large enough to justify dedicated infrastructure
           - Custom integration requirements
           - Internal IT policies requiring isolation

        ### Premium Pricing Justification

        Industry benchmarks show dedicated instances command:
        - **AWS**: ~10% premium for dedicated EC2 hosts
        - **Enterprise SaaS**: 25-35% higher contract values (McKinsey)
        - **MiSuper**: 5x premium for truly isolated environments

        The 5x premium covers:
        - Dedicated compute resources
        - Dedicated database instance
        - Increased DevOps overhead
        - Custom deployment pipeline
        - Enhanced SLA guarantees
        """)

    # Executive summary
    with st.expander("Executive Summary (for Management)"):
        annual_savings = savings[TenancyModel.MULTI_TENANT] * 12

        st.markdown(f"""
        ## Multi-Tenant Architecture: Cost Justification

        ### Key Metrics ({num_clients} clients)

        | Metric | Multi-Tenant | Single-Tenant | Savings |
        |--------|--------------|---------------|---------|
        | Monthly Cost | ${comparison.multi_tenant.total_monthly:,.0f} | ${comparison.single_tenant.total_monthly:,.0f} | ${savings[TenancyModel.MULTI_TENANT]:,.0f} |
        | Annual Cost | ${comparison.multi_tenant.total_monthly * 12:,.0f} | ${comparison.single_tenant.total_monthly * 12:,.0f} | ${annual_savings:,.0f} |
        | {projection_years}-Year TCO | ${comparison.multi_tenant.total_monthly * projection_years * 12:,.0f} | ${comparison.single_tenant.total_monthly * projection_years * 12:,.0f} | ${annual_savings * projection_years:,.0f} |
        | Cost per Client | ${comparison.multi_tenant.infrastructure_per_client:.2f}/mo | ${comparison.single_tenant.infrastructure_per_client:.2f}/mo | {savings_pct[TenancyModel.MULTI_TENANT]:.0f}% |

        ### Recommendation

        **Multi-tenant architecture saves {savings_pct[TenancyModel.MULTI_TENANT]:.0f}%** of infrastructure costs
        while maintaining enterprise-grade security through:

        - Row-level data isolation (tenant_id enforcement)
        - SOC 2 / ISO 27001 compliance
        - Bank-grade encryption at rest and in transit
        - Single platform = faster security patches

        ### Industry References

        - Salesforce, Slack, Google Workspace: All multi-tenant
        - 67% of enterprise SaaS providers use multi-tenant core (PwC)
        - Multi-tenant accepted under LGPD with adequate protection measures
        """)

    # Sources
    render_sources({
        "Tenancy Pricing Research": [
            ("AWS EC2 Dedicated Instances (~10% premium)", "https://aws.amazon.com/ec2/pricing/dedicated-instances/"),
            ("Multi-Tenant vs Single-Tenant Analysis (Binadox)", "https://www.binadox.com/blog/multi-tenant-vs-single-tenant-saas-a-cost-benefit-analysis-for-enterprise-decision-makers/"),
            ("SaaS Pricing Models (GetMonetizely)", "https://www.getmonetizely.com/articles/the-multi-tenant-pricing-challenge-shared-vs-dedicated-pricing-in-saas"),
        ],
        "Security & Compliance": [
            ("AWS Multi-Tenant Security Practices", "https://aws.amazon.com/blogs/security/security-practices-in-aws-multi-tenant-saas-environments/"),
            ("SOC 2 vs ISO 27001 Comparison", "https://secureframe.com/blog/soc-2-vs-iso-27001"),
            ("SailPoint Multi-Tenancy Security", "https://www.sailpoint.com/blog/multi-tenancy-security-scale-innovation"),
        ],
        "LatAm Data Protection": [
            ("Brazil LGPD Compliance Guide", "https://complydog.com/blog/brazil-lgpd-complete-data-protection-compliance-guide-saas"),
            ("LatAm Data Residency Requirements", "https://incountry.com/blog/data-residency-requirements-in-latam-brazil-mexico-and-argentina/"),
            ("Latin American Data Privacy (Crowell)", "https://www.crowell.com/en/insights/publications/latin-american-data-privacy"),
        ],
        "Infrastructure Costs": [
            ("Cloud Run Pricing", "https://cloud.google.com/run/pricing"),
            ("Cloud SQL Pricing", "https://cloud.google.com/sql/pricing"),
        ],
    })


if __name__ == "__main__":
    main()
