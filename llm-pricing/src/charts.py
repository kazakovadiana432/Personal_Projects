import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def provider_comparison_chart(prices: pd.DataFrame, task: str) -> go.Figure:
    """Input, output, and blended price per 1M tokens, one group per provider."""
    long = prices.melt(
        id_vars=["provider", "model"],
        value_vars=["input_usd_per_1m", "output_usd_per_1m", "blended_usd_per_1m"],
        var_name="component",
        value_name="usd_per_1m",
    )
    input_share = float(prices["input_share"].iloc[0])
    labels = {
        "input_usd_per_1m": "Input",
        "output_usd_per_1m": "Output",
        "blended_usd_per_1m": f"Blended {input_share:.0%} input",
    }
    long["component"] = long["component"].map(labels)
    fig = px.bar(
        long,
        x="provider",
        y="usd_per_1m",
        color="component",
        barmode="group",
        hover_data=["model"],
        text_auto="$.2f",
        labels={"usd_per_1m": "USD per 1M tokens", "provider": ""},
        title=f"{task}: list price per 1M tokens",
    )
    fig.update_layout(template="plotly_white", legend_title="")
    return fig


def margin_chart(margins: pd.DataFrame) -> go.Figure:
    """Margin percent by provider for one workload and one customer price."""
    fig = px.bar(
        margins,
        x="provider",
        y="margin_pct",
        text=margins["margin_pct"].map(lambda value: f"{value:.0%}"),
        labels={"margin_pct": "Margin", "provider": ""},
        title="Margin after inference cost, same customer price for every provider",
    )
    fig.update_layout(template="plotly_white", yaxis_tickformat=".0%")
    return fig


def utilization_chart(scenarios: pd.DataFrame) -> go.Figure:
    """GPU cost and margin per 1M tokens as utilization rises."""
    long = scenarios.melt(
        id_vars=["utilization"],
        value_vars=["cost_usd_per_1m", "margin_usd_per_1m"],
        var_name="line",
        value_name="usd_per_1m",
    )
    long["line"] = long["line"].map(
        {
            "cost_usd_per_1m": "GPU cost",
            "margin_usd_per_1m": "Margin",
        }
    )
    long["utilization_label"] = long["utilization"].map(lambda value: f"{value:.0%}")
    fig = px.line(
        long,
        x="utilization_label",
        y="usd_per_1m",
        color="line",
        markers=True,
        labels={"utilization_label": "GPU utilization", "usd_per_1m": "USD per 1M tokens"},
        title="A fuller GPU cuts cost per token. The monthly GPU bill stays the same.",
    )
    fig.update_layout(template="plotly_white", legend_title="")
    return fig
