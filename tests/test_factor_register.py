import pandas as pd
import pytest

from src.inventory import calculate_inventory, apply_factor_register


def inventory():
    return calculate_inventory(pd.DataFrame([
        {"period": "2025-01", "activity": "Electricity", "quantity": 100, "unit": "kWh"}
    ]))


def test_custom_factor_preserves_provenance():
    result = apply_factor_register(inventory(), {
        "Electricity": {"factor": 0.5, "source": "Example source", "year": "2025"}
    })
    assert result.iloc[0]["emissions_kgco2e"] == 50
    assert result.iloc[0]["factor_source"] == "Example source"
    assert result.iloc[0]["factor_status"] == "User supplied"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1, True])
def test_reject_invalid_factors(value):
    with pytest.raises(ValueError):
        apply_factor_register(inventory(), {
            "Electricity": {"factor": value, "source": "Example source", "year": "2025"}
        })


def test_reject_missing_provenance():
    with pytest.raises(ValueError):
        apply_factor_register(inventory(), {"Electricity": {"factor": 0.5}})
