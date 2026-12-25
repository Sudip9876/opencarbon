import pandas as pd
from src.exports import spreadsheet_csv


def test_csv_escapes_formula_text_and_preserves_numbers():
    text = spreadsheet_csv(pd.DataFrame({"name": ["=1+1", "  @example", "Normal"], "quantity": [1, 2, 3]}))
    assert "'=1+1" in text
    assert "'  @example" in text
    assert "Normal,3" in text
