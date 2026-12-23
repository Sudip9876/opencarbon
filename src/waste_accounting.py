WASTE_FACTORS = {
    "Organic": {"Landfill": 0.45, "Composting": 0.08, "Recycling": 0.02},
    "Paper & cardboard": {"Landfill": 0.35, "Composting": 0.10, "Recycling": 0.04},
    "Plastic": {"Landfill": 0.02, "Recycling": 0.08, "Incineration": 2.70},
    "Metals": {"Landfill": 0.02, "Recycling": 0.03},
    "C&D waste": {"Landfill": 0.04, "Recycling": 0.02},
    "Other MSW": {"Landfill": 0.30, "Composting": 0.10, "Incineration": 0.60},
}


def calculate_waste(rows: list[dict]) -> list[dict]:
    result = []
    for row in rows:
        material, pathway, tonnes = row["material"], row["pathway"], float(row["tonnes"])
        if tonnes < 0:
            raise ValueError("Waste quantity cannot be negative")
        if pathway not in WASTE_FACTORS.get(material, {}):
            raise ValueError(f"Unsupported pathway {pathway} for {material}")
        result.append({**row, "emissions_t": tonnes * WASTE_FACTORS[material][pathway]})
    return result
