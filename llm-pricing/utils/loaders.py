"""Read the yaml config and the two csv files. Reject a file that is missing a column or has a negative price."""

from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "providers.yaml"
PROVIDERS_CSV = ROOT / "data" / "providers.csv"
SCENARIOS_CSV = ROOT / "data" / "scenarios.csv"

PROVIDER_COLUMNS = ["provider", "model", "task", "input_usd_per_1m", "output_usd_per_1m"]
SCENARIO_COLUMNS = ["scenario", "task", "monthly_requests", "avg_input_tokens", "avg_output_tokens"]


def load_yaml(path: Path = CONFIG_PATH) -> dict:
    """Return the assumptions file as a dict."""
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} did not parse into a mapping")
    return data


def load_csv(path: Path) -> pd.DataFrame:
    """Read one csv. Empty files are a mistake, not a quiet zero."""
    frame = pd.read_csv(path)
    if len(frame) == 0:
        raise ValueError(f"{path.name} has no rows")
    return frame


def _missing_columns(frame: pd.DataFrame, columns: list[str]) -> list[str]:
    return [column for column in columns if column not in frame.columns]


def _bad_number(values: pd.Series) -> bool:
    numbers = pd.to_numeric(values, errors="coerce").tolist()
    return any(pd.isna(number) or number < 0 for number in numbers)


def validate_providers(frame: pd.DataFrame) -> pd.DataFrame:
    """Check the price file and return it with numeric price columns."""
    missing = _missing_columns(frame, PROVIDER_COLUMNS)
    if missing:
        raise ValueError("providers.csv is missing columns: " + ", ".join(missing))
    out = frame.copy()
    for column in ["input_usd_per_1m", "output_usd_per_1m"]:
        if _bad_number(out[column]):
            raise ValueError(f"providers.csv.{column} must be a number >= 0")
        out[column] = pd.to_numeric(out[column])
    out["task"] = out["task"].astype(str).str.strip()
    if any(task in ("", "nan") for task in out["task"]):
        raise ValueError("providers.csv has a row with no task")
    pairs = list(zip(out["provider"], out["task"]))
    if len(pairs) != len(set(pairs)):
        raise ValueError("providers.csv has two models for the same provider and task")
    return out


def validate_scenarios(frame: pd.DataFrame) -> pd.DataFrame:
    """Check the workload file and return it with numeric columns."""
    missing = _missing_columns(frame, SCENARIO_COLUMNS)
    if missing:
        raise ValueError("scenarios.csv is missing columns: " + ", ".join(missing))
    out = frame.copy()
    for column in ["monthly_requests", "avg_input_tokens", "avg_output_tokens"]:
        if _bad_number(out[column]):
            raise ValueError(f"scenarios.csv.{column} must be a number >= 0")
        out[column] = pd.to_numeric(out[column])
    out["scenario"] = out["scenario"].astype(str).str.strip()
    out["task"] = out["task"].astype(str).str.strip()
    if any(value in ("", "nan") for value in out["scenario"]) or any(
        value in ("", "nan") for value in out["task"]
    ):
        raise ValueError("scenarios.csv has a row with no scenario or no task")
    pairs = list(zip(out["scenario"], out["task"]))
    if len(pairs) != len(set(pairs)):
        raise ValueError("scenarios.csv has two rows for the same scenario and task")
    return out
