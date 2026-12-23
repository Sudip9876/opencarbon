import pytest
from src.carbon_calculator import emissions_kg, FACTORS, calculate_emissions
from src.scope1 import calculate_scope1
from src.scope2 import calculate_scope2
from src.scope3 import calculate_scope3
from src.product_footprint import product_footprint
from src.waste_accounting import calculate_waste
from src.data_validation import validate_activity_frame
import pandas as pd


def test_activity_times_factor():
    assert emissions_kg(10, 2.5) == 25


def test_scope_calculations():
    assert calculate_scope1({"Diesel": 100})["Diesel"] == 268
    assert calculate_scope2(1000) == pytest.approx(716)
    assert calculate_scope3([{"quantity": 2, "factor": 3}])[0]["emissions_kg"] == 6


def test_invalid_units_and_negative_activity():
    with pytest.raises(ValueError): calculate_emissions(1, FACTORS["Diesel"], "kWh")
    with pytest.raises(ValueError): emissions_kg(-1, 1)


def test_product_footprint():
    result=product_footprint({"clay":(10,2)},5,1,2,3,.5,10)
    assert result["total_kg"] == pytest.approx(28.5)
    assert result["kg_per_tile"] == pytest.approx(2.85)
    with pytest.raises(ValueError): product_footprint({},0,0,0,0,0,0)


def test_waste_path_validation():
    assert calculate_waste([{"material":"Plastic","pathway":"Recycling","tonnes":2}])[0]["emissions_t"] == .16
    with pytest.raises(ValueError): calculate_waste([{"material":"Metal","pathway":"Composting","tonnes":2}])


def test_duplicate_activity_records():
    data=pd.DataFrame([{"month":"Jan","activity":"Diesel","quantity":10,"unit":"litre"},{"month":"Jan","activity":"Diesel","quantity":10,"unit":"litre"}])
    with pytest.raises(ValueError): validate_activity_frame(data)
