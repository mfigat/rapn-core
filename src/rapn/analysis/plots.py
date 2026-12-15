from __future__ import annotations

from pathlib import Path

import pandas as pd

from .trace_loader import load_step_log


def prepare_step_dataframe(csv_path: str | Path) -> pd.DataFrame:
    """
    Load step log and return a DataFrame prepared for plotting.

    """
    df = load_step_log(csv_path)

    required_columns = {"step", "time", "marking"}
    missing = required_columns - set(df.columns)
    if missing:
        missing_str = ", ".join(sorted(missing))
        raise ValueError(f"Step log is missing required columns: {missing_str}")

    df = df.sort_values(by=["step", "time"], na_position="last").reset_index(drop=True)
    return df
