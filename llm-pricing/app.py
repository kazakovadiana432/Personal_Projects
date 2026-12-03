"""Three pages for LLM list prices, unit margin, and GPU utilization."""

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.charts import provider_comparison_chart
from src.pricing import compare_providers, for_task
from utils.loaders import load_yaml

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


pages = {
    "Provider pricing": page_providers
}

st.set_page_config(page_title="LLM pricing economics", layout="wide")
st.sidebar.title("LLM pricing economics")
choice = st.sidebar.radio("Page", list(pages))
pages[choice]()
