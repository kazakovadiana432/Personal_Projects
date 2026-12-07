"""Cost per token for one GPU at a few utilization rates.

The hourly price does not change when the card is idle. The cost per token does,
because more tokens share that price.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.economics import calculate_margin


def utilization_scenarios(
    hourly_usd: float,
    tokens_per_second_at_100pct: float,
    levels: list[float],
    customer_price_usd_per_1m: float,
) -> pd.DataFrame:
    """Cost and margin per 1M tokens at each utilization."""
    rows = []
    for level in levels:
        tokens_per_hour = tokens_per_second_at_100pct * 3600 * level
        cost_per_1m = hourly_usd / tokens_per_hour * 1_000_000
        margin = calculate_margin(customer_price_usd_per_1m, cost_per_1m)
        rows.append(
            {
                "utilization": level,
                "cost_per_token": cost_per_1m / 1_000_000,
                "cost_usd_per_1m": cost_per_1m,
                "margin_usd_per_1m": margin["margin_usd"],
                "margin_pct": margin["margin_pct"],
            }
        )
    return pd.DataFrame(rows)

def utilization_chart(scenarios: pd.DataFrame) -> go.Figure:
    """Cost and margin per 1M tokens at each utilization."""
    plotted = scenarios.rename(columns={"cost_usd_per_1m": "Cost", "margin_usd_per_1m": "Margin"})
    return px.line(
        plotted,
        x="utilization",
        y=["Cost", "Margin"],
        markers=True,
        title="Cost and margin per 1M tokens at each utilization",
        labels={"utilization": "Utilization", "value": "USD per 1M tokens"},
    )