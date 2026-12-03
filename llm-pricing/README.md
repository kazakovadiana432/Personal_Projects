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

`utils/loaders.py` reads the yaml and the csv files and rejects a missing column, a negative price, or two models for the same provider and task.

`src/pricing.py` turns the two list prices into one blended price and ranks the models for a task, cheapest first.

`src/economics.py` works out the monthly bill and the margin against the customer price.

`src/gpu_model.py` takes the hourly GPU price and spreads it over the tokens produced at each utilization. The GPU chart lives in that file.

`src/charts.py` draws the provider price chart and the margin chart. `app.py` is the three pages: provider prices, unit economics, and GPU utilization.

## Assumptions

Prices were copied from each provider's public price page on 2 December 2026.

Sources: [OpenAI pricing](https://developers.openai.com/api/docs/pricing), standard. [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing), the model they point agentic coding at. [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), standard rate after 30 Nov 2026. [DeepSeek pricing](https://api-docs.deepseek.com/quick_start/pricing/), peak cache-miss input and peak output. [Nebius Token Factory catalog](https://tokenfactory.nebius.com/model-catalog.md).

Coding agent uses the current advanced model.

| Provider | Model | Input / 1M | Output / 1M |
| --- | --- | ---: | ---: |
| OpenAI | gpt-6.2-astra | $8.00 | $40.00 |
| Anthropic | claude-opus-5-5 | $4.00 | $20.00 |
| Google | gemini-4-carbon | $4.00 | $20.00 |
| DeepSeek | deepseek-v4-pro | $1.32 | $3.96 |
| Nebius | Kimi-K3.1-Pro | $2.00 | $10.00 |


Support chatbot uses the balanced model, or Flash where that is the volume model.

| Provider | Model | Input / 1M | Output / 1M |
| --- | --- | ---: | ---: |
| OpenAI | gpt-6.2-sol | $2.00 | $10.00 |
| Anthropic | claude-sonnet-5-5 | $2.00 | $10.00 |
| Google | gemini-4-hydrogen | $1.50 | $7.50 |
| DeepSeek | deepseek-flash | $0.30 | $1.20 |
| Nebius | MiniMax-M3.1-Flash | $0.15 | $0.60 |

Classification uses the small high-volume model.

| Provider | Model | Input / 1M | Output / 1M |
| --- | --- | ---: | ---: |
| OpenAI | gpt-6-luna | $0.10 | $0.50 |
| Anthropic | claude-haiku-5-5 | $0.10 | $0.50 |
| Google | gemini-3.8-flash | $0.75 | $3.75 |
| DeepSeek | deepseek-flash | $0.30 | $1.20 |
| Nebius | Nemotron-3.5-Lightning | $0.06 | $0.24 |

A few limits sit on these prices. Haiku's rate is for prompts up to 100k tokens. Gemini 3.8 Flash doubles on 1 January 2027. The DeepSeek rows are the peak rate, and off-peak is half. Gemini's output price includes thinking tokens. Cache, batch, long context, and regional uplifts are left out. DeepSeek publishes two models, so support and classification both use Flash.

## How a bill is calculated

The blended price per 1M tokens is 80% of the input price plus 20% of the output price. That mix is only for the ranking on the first page. A monthly bill uses the input and output lengths from the scenario.

Revenue is all tokens, input plus output, times the customer price. The default is $1.50 per 1M. Margin is revenue minus the inference bill.

The GPU is one H100 at $2.50 an hour for 730 hours, so $1,825 for the month whether the card is busy or idle. At full speed the assumption is 2,500 tokens a second. A busier card produces more tokens in that same hour, so each token costs less. The monthly bill stays $1,825. The table uses 30%, 50%, 70%, and 90%.

On the unit economics page a single task can be edited in the sidebar. Self-serve is coding only. Product team is coding plus support. Enterprise is coding, support, and classification. An account with more than one task is the sum of those tasks, each on the model routed to it.