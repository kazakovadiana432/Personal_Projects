# LLM pricing economics

This project compares published token prices, the margin on a workload, and what GPU utilization does to the cost of a token.

The customer price and the GPU throughput are assumptions in a yaml file.

## Business problem

An infrastructure company can buy tokens from an API or serve them on its own GPU. The product question is where each choice starts to pay for itself.

The file answers which bill is smaller under a stated mix of input and output tokens.

## How to run

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\streamlit run app.py
```

`notebooks/exploration.ipynb` calls the same functions.

## What each part does

`config/providers.yaml` holds predefined rules and assumptions for the GPU, the default customer price and share in input/output tokens.

`data/providers.csv` holds one model per provider for each task. 

`data/scenarios.csv` holds the single-task workloads and three customer accounts. An account can contain more than one task.
