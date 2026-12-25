"""Validated activity-data intake for user-entered corporate inventories."""
import pandas as pd
import numpy as np

ACTIVITY_SPECS = {
    "Diesel": {"scope": "Scope 1", "category": "Stationary/mobile fuel combustion", "unit": "litre", "factor": 2.68},
    "Petrol": {"scope": "Scope 1", "category": "Stationary/mobile fuel combustion", "unit": "litre", "factor": 2.31},
    "LPG": {"scope": "Scope 1", "category": "Stationary fuel combustion", "unit": "kg", "factor": 1.51},
    "Electricity": {"scope": "Scope 2", "category": "Purchased electricity · location-based", "unit": "kWh", "factor": 0.716},
    "Purchased goods": {"scope": "Scope 3", "category": "Category 1 · Purchased goods", "unit": "kg", "factor": 1.20},
    "Upstream transport": {"scope": "Scope 3", "category": "Category 4 · Upstream transport", "unit": "tonne-km", "factor": 0.12},
    "Waste treatment": {"scope": "Scope 3", "category": "Category 5 · Waste generated", "unit": "tonne", "factor": 0.30},
    "Business travel": {"scope": "Scope 3", "category": "Category 6 · Business travel", "unit": "passenger-km", "factor": 0.18},
    "Employee commuting": {"scope": "Scope 3", "category": "Category 7 · Employee commuting", "unit": "passenger-km", "factor": 0.12},
    "Downstream transport": {"scope": "Scope 3", "category": "Category 9 · Downstream transport", "unit": "tonne-km", "factor": 0.12},
    "Product end of life": {"scope": "Scope 3", "category": "Category 12 · End-of-life treatment", "unit": "kg", "factor": 0.30},
}

REQUIRED_COLUMNS = {"period", "activity", "quantity", "unit"}


def calculate_inventory(frame: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    data = frame[list(REQUIRED_COLUMNS)].copy()
    if data.empty:
        raise ValueError("Add at least one activity record")
    data["quantity"] = pd.to_numeric(data["quantity"], errors="coerce")
    if data["quantity"].isna().any() or not np.isfinite(data["quantity"]).all():
        raise ValueError("Every quantity must be a finite number")
    if (data["quantity"] < 0).any():
        raise ValueError("Activity quantities cannot be negative")
    if data[["period", "activity", "unit"]].isna().any().any():
        raise ValueError("Period, activity and unit are required for each record")
    if data[["period", "activity", "unit"]].astype(str).apply(lambda col: col.str.strip().eq("")).any().any():
        raise ValueError("Period, activity and unit cannot be blank")
    if data.duplicated(["period", "activity", "unit"]).any():
        raise ValueError("Duplicate activity records found for the same period")
    unknown = sorted(set(data["activity"]) - set(ACTIVITY_SPECS))
    if unknown:
        raise ValueError(f"Unsupported activity: {', '.join(unknown)}")
    data["scope"] = data["activity"].map(lambda x: ACTIVITY_SPECS[x]["scope"])
    data["category"] = data["activity"].map(lambda x: ACTIVITY_SPECS[x]["category"])
    data["expected_unit"] = data["activity"].map(lambda x: ACTIVITY_SPECS[x]["unit"])
    wrong = data[data["unit"].str.strip().str.lower() != data["expected_unit"].str.lower()]
    if not wrong.empty:
        item = wrong.iloc[0]
        raise ValueError(f"{item['activity']} expects {item['expected_unit']}, not {item['unit']}")
    data["factor_kgco2e_per_unit"] = data["activity"].map(lambda x: ACTIVITY_SPECS[x]["factor"])
    data["emissions_kgco2e"] = data["quantity"] * data["factor_kgco2e_per_unit"]
    data["factor_status"] = "PROVISIONAL · illustrative"
    return data

import math


def apply_factor_register(result: pd.DataFrame, factors: dict) -> pd.DataFrame:
    """Apply validated, user-supplied factors without losing their provenance."""
    if result.empty:
        return result.copy()
    if not isinstance(factors, dict):
        raise ValueError("Factor register must be a mapping")
    for activity, entry in factors.items():
        if activity not in ACTIVITY_SPECS or not isinstance(entry, dict):
            raise ValueError("Factor register contains an unsupported activity")
        value = entry.get("factor")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{activity} requires a finite nonnegative factor")
        for field in ("source", "year"):
            text = entry.get(field)
            if not isinstance(text, str) or not text.strip() or text.strip() in ("Illustrative default", "Unspecified"):
                raise ValueError(f"{activity} requires a documented {field}")
    output = result.copy()
    output["factor_source"] = output["activity"].map(lambda a: factors.get(a, {}).get("source", "Illustrative default"))
    output["factor_year"] = output["activity"].map(lambda a: factors.get(a, {}).get("year", "Unspecified"))
    output["factor_kgco2e_per_unit"] = output["activity"].map(
        lambda a: factors.get(a, {}).get("factor", ACTIVITY_SPECS[a]["factor"]))
    output["emissions_kgco2e"] = output["quantity"] * output["factor_kgco2e_per_unit"]
    if not np.isfinite(output["emissions_kgco2e"]).all():
        raise ValueError("Calculated emissions exceed the supported numeric range")
    output["factor_status"] = output["activity"].map(lambda a: "User supplied" if a in factors else "Illustrative")
    return output
