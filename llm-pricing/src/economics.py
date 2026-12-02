"""Monthly bill and margin, in USD"""


def calculate_monthly_cost(
    monthly_requests: float,
    avg_input_tokens: float,
    avg_output_tokens: float,
    input_usd_per_1m: float,
    output_usd_per_1m: float,
) -> float:
    """Bill for one month of the same average request"""
    input_cost = monthly_requests * avg_input_tokens / 1_000_000 * input_usd_per_1m
    output_cost = monthly_requests * avg_output_tokens / 1_000_000 * output_usd_per_1m
    return input_cost + output_cost


def calculate_margin(revenue_usd: float, cost_usd: float) -> dict:
    """Revenue minus inference cost, and that gap as a share of revenue"""
    margin = revenue_usd - cost_usd
    if revenue_usd == 0:
        margin_pct = float("nan")
    else:
        margin_pct = margin / revenue_usd
    return {
        "revenue_usd": revenue_usd,
        "cost_usd": cost_usd,
        "margin_usd": margin,
        "margin_pct": margin_pct,
    }
