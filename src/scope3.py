from .carbon_calculator import emissions_kg


def calculate_scope3(rows: list[dict]) -> list[dict]:
    return [{**row, "emissions_kg": emissions_kg(row["quantity"], row["factor"])} for row in rows]
