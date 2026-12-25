"""CSV export helpers for spreadsheet consumers."""
import pandas as pd


def spreadsheet_csv(frame: pd.DataFrame) -> str:
    """Escape formula-like text while preserving numeric values."""
    def escape(value):
        if isinstance(value, str) and (value.startswith(("\t", "\r", "\n")) or
                                      value.lstrip().startswith(("=", "+", "-", "@"))):
            return "'" + value
        return value

    safe = frame.copy()
    for column in safe.columns:
        safe[column] = safe[column].map(escape)
    return safe.to_csv(index=False)
