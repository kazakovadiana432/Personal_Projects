"""Three pages for LLM list prices, unit margin, and GPU utilization."""

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.charts import provider_comparison_chart
from src.pricing import compare_providers, for_task
from utils.loaders import load_yaml
from src.gpu_model import utilization_scenarios, utilization_chart

CONFIG = load_yaml()
PRICES = compare_providers()

def page_providers() -> None:
    st.header("Provider pricing comparison")
    task = st.selectbox("Task", PRICES["task"].drop_duplicates().tolist())
    view = for_task(PRICES, task)
    show = view[["rank", "provider", "model", "input_usd_per_1m", "output_usd_per_1m", "blended_usd_per_1m", "notes"]].copy()
    st.write(
        "One current model per provider, chosen for this task. "
        "Coding uses the advanced model, support the balanced model, "
        "classification the small high-volume model. "
        "The blended column prices an 80% input / 20% output mix. "
        "The chart compares the bill, not the quality."
    )
    for column in ["input_usd_per_1m", "output_usd_per_1m", "blended_usd_per_1m"]:
        show[column] = show[column].map("{:.2f}".format)
    show.columns = ["Rank", "Provider", "Model", "Input USD / 1M", "Output USD / 1M", "Blended USD / 1M", "Notes"]
    st.dataframe(show, width="stretch", hide_index=True)
    st.plotly_chart(provider_comparison_chart(view, task), width="stretch")
    cheapest = view.iloc[0]
    most_expensive = view.iloc[-1]
    st.caption(
        f"Cheapest blend: {cheapest['provider']} {cheapest['model']} at "
        f"{cheapest['blended_usd_per_1m']:.2f} per 1M. "
        f"The most expensive blend: {most_expensive['provider']} {most_expensive['model']} at "
        f"{most_expensive['blended_usd_per_1m']:.2f} per 1M."
    )

def page_gpu() -> None:
    st.header("GPU utilization scenarios")
    gpu = CONFIG["gpu"]
    hourly = float(gpu["hourly_usd"])
    monthly_bill = hourly * float(gpu["hours_per_month"])
    st.write(
        f"One {gpu['name']} at {hourly:.2f} per hour is {monthly_bill:.2f} per month, "
        f"busy or idle. Throughput at full utilization is an assumption: "
        f"{gpu['tokens_per_second_at_100pct']:,} tokens per second. "
    )

    customer_price = float(CONFIG["customer"]["price_usd_per_1m"])
    levels = [float(level) for level in CONFIG["utilization_levels"]]
    scenarios = utilization_scenarios(
        hourly,
        float(gpu["tokens_per_second_at_100pct"]),
        levels,
        customer_price,
    )
    show = scenarios.copy() 
    show["utilization"] = show["utilization"].map("{:.0%}".format)
    show["cost_per_token"] = show["cost_per_token"].map("{:.8f}".format)
    show["cost_usd_per_1m"] = show["cost_usd_per_1m"].map("{:.2f}".format)
    show["margin_usd_per_1m"] = show["margin_usd_per_1m"].map("{:.2f}".format)
    show["margin_pct"] = show["margin_pct"].map("{:.1%}".format)
    show.columns = ["Utilization", "Cost per token", "Cost per 1M", "Margin per 1M", "Margin %"]
    st.dataframe(show, width="stretch", hide_index=True)
    st.plotly_chart(utilization_chart(scenarios), width="stretch")

    full_utilization = utilization_scenarios(
        hourly,
        float(gpu["tokens_per_second_at_100pct"]),
        [1.0],
        customer_price,
    ).iloc[0]
    st.caption(
        f"Even at 100% utilization the assumed GPU costs {full_utilization['cost_usd_per_1m']:.2f} per 1M tokens. "
        "A cheap API can still be the lower bill when this throughput and this hourly rate are the planning numbers."
    )



pages = {
    "Provider pricing": page_providers,
    "GPU utilization": page_gpu
}

st.set_page_config(page_title="LLM pricing economics", layout="wide")
st.sidebar.title("LLM pricing economics")
choice = st.sidebar.radio("Page", list(pages))
pages[choice]()
