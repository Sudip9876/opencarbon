from .carbon_calculator import FACTORS, emissions_kg


def calculate_scope2(electricity_kwh: float, factor: float | None = None) -> float:
    return emissions_kg(electricity_kwh, FACTORS["Electricity"].value if factor is None else factor)
