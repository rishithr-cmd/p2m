import pytest
from parser import parse_component

DESCRIPTION = """
Title: Reference Flange
Part No: BM-B-112
Scale: 1:1
Standard: ISO 2768-m

A standard flange. It features a main circular body with a central bore.
There are multiple evenly spaced mounting holes around the perimeter.
"""

MEASUREMENTS = """
Internal Bore Diameter | Ø40 mm  | ±0.3      | —
Boss Outer Diameter    | Ø60 mm  | ±0.3      | —
Bottom Profile Radius  | R70 REF | Reference | —
Chamfer on Boss        | CH 5 mm | ±0.2      | —
"""

def test_bore_diameter_parsed():
    result = parse_component(DESCRIPTION, MEASUREMENTS)
    dim = result.get_by_feature("Internal Bore Diameter")
    assert dim is not None
    assert dim.value == 40.0
    assert dim.prefix == "Ø"

def test_chamfer_parsed():
    result = parse_component(DESCRIPTION, MEASUREMENTS)
    dim = result.get_by_feature("Chamfer on Boss")
    assert dim is not None
    assert dim.value == 5.0
    assert dim.prefix == "CH"

def test_radius_is_reference():
    result = parse_component(DESCRIPTION, MEASUREMENTS)
    dim = result.get_by_feature("Bottom Profile Radius")
    assert dim is not None
    assert dim.is_reference is True

def test_component_type_is_flange():
    result = parse_component(DESCRIPTION, MEASUREMENTS)
    assert result.description.component_type == "flange"

def test_drawing_number():
    result = parse_component(DESCRIPTION, MEASUREMENTS)
    assert result.description.drawing_number == "BM-B-112"

def test_get_all_diameters():
    result = parse_component(DESCRIPTION, MEASUREMENTS)
    diams = result.get_all_diameters()
    assert len(diams) == 2
    assert all(d.prefix == "Ø" for d in diams)
