from .carbon_calculator import FACTORS, emissions_kg


def calculate_scope1(fuel_litres: dict[str, float], lpg_kg: float = 0) -> dict[str, float]:
    result = {fuel: emissions_kg(qty, FACTORS[fuel].value) for fuel, qty in fuel_litres.items()}
    if lpg_kg:
        result["LPG"] = emissions_kg(lpg_kg, FACTORS["LPG"].value)
    return result
