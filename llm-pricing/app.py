"""Three pages for LLM list prices, unit margin, and GPU utilization."""

import sys
from pathlib import Path

import streamlit as st
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.charts import margin_chart, provider_comparison_chart
from src.pricing import compare_providers, for_task
from utils.loaders import load_yaml
from src.gpu_model import utilization_scenarios, utilization_chart
from src.economics import calculate_margin, calculate_monthly_cost
from utils.loaders import SCENARIOS_CSV, load_csv, load_yaml, validate_scenarios

CONFIG = load_yaml()
PRICES = compare_providers()
SCENARIOS = validate_scenarios(load_csv(SCENARIOS_CSV))
TASKS = SCENARIOS["task"].drop_duplicates().tolist()
missing_tasks = sorted(set(TASKS) - set(PRICES["task"]))
if missing_tasks:
    raise ValueError("scenarios.csv names a task with no model: " + ", ".join(missing_tasks))


def show_result(result: dict) -> None:
    """Revenue, inference cost, and margin for the provider selected in the sidebar."""
    revenue = result["revenue_usd"]
    a, b, c, d = st.columns(4)
    a.metric("Revenue", "{:.2f}".format(revenue))
    b.metric("Inference cost", "{:.2f}".format(result["cost_usd"]))
    c.metric("Margin", "{:.2f}".format(result["margin_usd"]))
    d.metric("Margin %", "{:.1%}".format(result["margin_pct"]) if revenue else "n/a")


def show_margin_table(table: pd.DataFrame) -> None:
    display = table.copy()
    display["cost_usd"] = display["cost_usd"].map("{:.2f}".format)
    display["margin_usd"] = display["margin_usd"].map("{:.2f}".format)
    display["margin_pct"] = display["margin_pct"].map("{:.1%}".format)
    st.dataframe(
        display.rename(
            columns={
                "provider": "Provider",
                "model": "Model",
                "cost_usd": "Inference cost",
                "margin_usd": "Margin USD",
                "margin_pct": "Margin",
            }
        ),
        width="stretch",
        hide_index=True,
    )
    st.plotly_chart(margin_chart(table), width="stretch")


def page_providers() -> None:
    st.header("Provider pricing comparison")
    task = st.selectbox("Task", TASKS)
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

def page_mixed_scenario(preset: str) -> None:
    """A customer account made of several tasks. The bill is the sum."""
    chosen = SCENARIOS.loc[SCENARIOS["scenario"] == preset].reset_index(drop=True)
    st.write(
        "This account is the sum of the tasks below. Each task keeps the model routed to it."
    )
    customer_price = st.sidebar.number_input(
        "Price charged to the customer, USD per 1M tokens",
        min_value=0.0,
        value=float(CONFIG["customer"]["price_usd_per_1m"]),
        step=0.1,
        format="%.2f",
        key="mixed_price",
    )
    views = {task: for_task(PRICES, task) for task in chosen["task"]}
    providers = views[str(chosen.iloc[0]["task"])]["provider"].tolist()
    by_provider = []
    for provider_name in providers:
        lines = []
        for _, item in chosen.iterrows():
            row = views[str(item["task"])]
            row = row.loc[row["provider"] == provider_name].iloc[0]
            lines.append(
                {
                    "task": item["task"],
                    "requests": int(item["monthly_requests"]),
                    "model": str(row["model"]),
                    "cost": calculate_monthly_cost(
                        float(item["monthly_requests"]),
                        float(item["avg_input_tokens"]),
                        float(item["avg_output_tokens"]),
                        float(row["input_usd_per_1m"]),
                        float(row["output_usd_per_1m"]),
                    ),
                }
            )
        by_provider.append(
            {
                "provider": provider_name,
                "model": ", ".join(line["model"] for line in lines),
                "cost_usd": sum(line["cost"] for line in lines),
                "lines": lines,
            }
        )
    by_provider.sort(key=lambda item: item["cost_usd"])
    provider_name = st.sidebar.selectbox(
        "Inference provider",
        [item["provider"] for item in by_provider],
        key="econ_provider",
    )
    selected = next(item for item in by_provider if item["provider"] == provider_name)
    total_million = (
        chosen["monthly_requests"] * (chosen["avg_input_tokens"] + chosen["avg_output_tokens"])
    ).sum() / 1_000_000
    revenue = float(total_million) * customer_price
    result = calculate_margin(revenue, selected["cost_usd"])
    show_result(result)

    breakdown = []
    for line in selected["lines"]:
        breakdown.append(
            {
                "Task": line["task"],
                "Requests": f"{line['requests']:,}",
                "Model": line["model"],
                "Inference cost": "{:.2f}".format(line["cost"]), 
                "Share": "{:.0%}".format(line['cost'] / selected['cost_usd']) if selected["cost_usd"] else "n/a",
            }
        )
    st.dataframe(pd.DataFrame(breakdown), width="stretch", hide_index=True)

    comparison = []
    for item in by_provider:
        margin = calculate_margin(revenue, item["cost_usd"])
        comparison.append(
            {
                "provider": item["provider"],
                "model": item["model"],
                "cost_usd": margin["cost_usd"],
                "margin_usd": margin["margin_usd"],
                "margin_pct": margin["margin_pct"],
            }
        )
    show_margin_table(pd.DataFrame(comparison))


def page_unit_economics() -> None:
    st.header("Unit economics")
    st.write(
        "Revenue is the customer price times total tokens. "
        "Inference cost is the provider list price for the same tokens. "
        "Margin is the gap. It says nothing about quality or support cost."
    )
    preset = st.sidebar.selectbox(
        "Start from a scenario",
        ["Custom"] + SCENARIOS["scenario"].drop_duplicates().tolist(),
    )
    if preset != "Custom" and (SCENARIOS["scenario"] == preset).sum() > 1:
        page_mixed_scenario(preset)
        return

    defaults = CONFIG["defaults"]
    if preset == "Custom":
        task = st.sidebar.selectbox("Task", TASKS, key="econ_task")
        default_requests = int(defaults["monthly_requests"])
        default_input = int(defaults["avg_input_tokens"])
        default_output = int(defaults["avg_output_tokens"])
    else:
        chosen = SCENARIOS.loc[SCENARIOS["scenario"] == preset].iloc[0]
        task = str(chosen["task"])
        default_requests = int(chosen["monthly_requests"])
        default_input = int(chosen["avg_input_tokens"])
        default_output = int(chosen["avg_output_tokens"])
    view = for_task(PRICES, task)

    requests = st.sidebar.number_input(
        "Monthly requests", min_value=0, value=default_requests, step=1000, key=f"req_{preset}"
    )
    avg_input = st.sidebar.number_input(
        "Average input tokens", min_value=0, value=default_input, step=50, key=f"in_{preset}"
    )
    avg_output = st.sidebar.number_input(
        "Average output tokens", min_value=0, value=default_output, step=10, key=f"out_{preset}"
    )
    customer_price = st.sidebar.number_input(
        "Price charged to the customer, USD per 1M tokens",
        min_value=0.0,
        value=float(CONFIG["customer"]["price_usd_per_1m"]),
        step=0.1,
        format="%.2f",
    )
    provider_name = st.sidebar.selectbox(
        "Inference provider", view["provider"].tolist(), key="econ_provider"
    )
    row = view.loc[view["provider"] == provider_name].iloc[0]
    st.caption(f"{task} is priced on {row['model']}. The table uses the model each provider routes to this task.")

    input_tokens = requests * avg_input
    output_tokens = requests * avg_output
    total_million = (input_tokens + output_tokens) / 1_000_000
    revenue = total_million * customer_price
    cost = calculate_monthly_cost(
        requests,
        avg_input,
        avg_output,
        float(row["input_usd_per_1m"]),
        float(row["output_usd_per_1m"]),
    )
    show_result(calculate_margin(revenue, cost))

    rows = []
    for _, provider in view.iterrows():
        provider_cost = calculate_monthly_cost(
            requests,
            avg_input,
            avg_output,
            float(provider["input_usd_per_1m"]),
            float(provider["output_usd_per_1m"]),
        )
        margin = calculate_margin(revenue, provider_cost)
        rows.append(
            {
                "provider": provider["provider"],
                "model": provider["model"],
                "cost_usd": margin["cost_usd"],
                "margin_usd": margin["margin_usd"],
                "margin_pct": margin["margin_pct"],
            }
        )
    show_margin_table(pd.DataFrame(rows))

pages = {
    "Provider pricing": page_providers,
    "GPU utilization": page_gpu,
    "Unit economics": page_unit_economics
}

st.set_page_config(page_title="LLM pricing economics", layout="wide")
st.sidebar.title("LLM pricing economics")
choice = st.sidebar.radio("Page", list(pages))
pages[choice]()
