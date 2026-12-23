from dataclasses import dataclass


@dataclass(frozen=True)
class Factor:
    factor_id: str
    activity: str
    value: float
    unit: str
    geography: str = "India (illustrative)"
    year: str = "Provisional"
    source: str = "Illustrative demonstration assumption; replace before disclosure"
    status: str = "PROVISIONAL"


FACTORS = {
    "Diesel": Factor("OC-F-001", "Diesel", 2.68, "kg CO2e/litre"),
    "Petrol": Factor("OC-F-002", "Petrol", 2.31, "kg CO2e/litre"),
    "LPG": Factor("OC-F-003", "LPG", 1.51, "kg CO2e/kg"),
    "Electricity": Factor("OC-F-004", "Electricity", 0.716, "kg CO2e/kWh"),
    "Purchased goods": Factor("OC-F-005", "Purchased goods", 1.20, "kg CO2e/kg"),
    "Upstream transport": Factor("OC-F-006", "Upstream transport", 0.12, "kg CO2e/tonne-km"),
    "Business travel": Factor("OC-F-007", "Business travel", 0.18, "kg CO2e/passenger-km"),
    "Employee commuting": Factor("OC-F-008", "Employee commuting", 0.12, "kg CO2e/passenger-km"),
    "Downstream transport": Factor("OC-F-009", "Downstream transport", 0.12, "kg CO2e/tonne-km"),
    "Product end of life": Factor("OC-F-010", "Product end of life", 0.30, "kg CO2e/kg"),
}


def calculate_emissions(quantity: float, factor: Factor, unit: str) -> float:
    if quantity < 0:
        raise ValueError("Activity quantity cannot be negative")
    if unit != factor.unit.split("/")[-1]:
        raise ValueError(f"Unit {unit!r} is incompatible with factor unit {factor.unit!r}")
    return quantity * factor.value


def emissions_kg(quantity: float, factor_value: float) -> float:
    if quantity < 0 or factor_value < 0:
        raise ValueError("Quantity and factor must be non-negative")
    return quantity * factor_value
