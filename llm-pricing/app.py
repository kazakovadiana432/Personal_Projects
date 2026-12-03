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
    st.write(
        "One current model per provider, chosen for this task. "
        "Coding uses the advanced model, support the balanced model, "
        "classification the small high-volume model. "
        "The blended column prices an 80% input / 20% output mix. "
        "The chart compares the bill, not the quality."
    )
    st.dataframe(for_task(PRICES, task), width="stretch", hide_index=True)
    st.plotly_chart(provider_comparison_chart(for_task(PRICES, task), task), width="stretch")


pages = {
    "Provider pricing": page_providers
}

st.set_page_config(page_title="LLM pricing economics", layout="wide")
st.sidebar.title("LLM pricing economics")
choice = st.sidebar.radio("Page", list(pages))
pages[choice]()
