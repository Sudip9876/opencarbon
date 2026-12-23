from .carbon_calculator import emissions_kg


def product_footprint(materials: dict[str, tuple[float, float]], electricity_kwh: float,
                      electricity_factor: float, fuel_kgco2e: float, transport_tkm: float,
                      transport_factor: float, batch_tiles: int) -> dict:
    if batch_tiles <= 0:
        raise ValueError("Batch tile count must be positive")
    material_parts = {name: emissions_kg(qty, factor) for name, (qty, factor) in materials.items()}
    manufacturing = emissions_kg(electricity_kwh, electricity_factor) + fuel_kgco2e
    transport = emissions_kg(transport_tkm, transport_factor)
    total = sum(material_parts.values()) + manufacturing + transport
    return {"materials": material_parts, "manufacturing_kg": manufacturing,
            "transport_kg": transport, "total_kg": total, "kg_per_tile": total / batch_tiles}
