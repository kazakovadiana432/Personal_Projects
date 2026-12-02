"""Turn list prices into one comparable number per model."""

import pandas as pd

from utils.loaders import PROVIDERS_CSV, load_csv, load_yaml, validate_providers


def compare_providers() -> pd.DataFrame:
    """Load the price file, add the blended price, and rank cheapest first."""
    config = load_yaml()
    input_share = float(config["blend"]["input_share"])
    output_share = float(config["blend"]["output_share"])
    prices = validate_providers(load_csv(PROVIDERS_CSV)).copy()
    prices["blended_usd_per_1m"] = (
        input_share * prices["input_usd_per_1m"] + output_share * prices["output_usd_per_1m"]
    ).round(4)
    prices["input_share"] = input_share
    prices["output_share"] = output_share
    ranked = prices.sort_values(["blended_usd_per_1m", "provider"]).reset_index(drop=True)
    ranked.insert(0, "rank", ranked.index + 1)
    return ranked


def for_task(prices: pd.DataFrame, task: str) -> pd.DataFrame:
    """One model per provider for this task, cheapest blend first."""
    matched = prices.loc[prices["task"] == task].drop(columns=["rank"]).copy()
    if len(matched) == 0:
        raise ValueError(f"no prices for task {task}")
    matched = matched.sort_values(["blended_usd_per_1m", "provider"]).reset_index(drop=True)
    matched.insert(0, "rank", matched.index + 1)
    return matched
