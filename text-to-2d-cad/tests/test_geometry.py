import pytest
from parser.models import ParsedComponent, ComponentDescription, DimensionEntry
from geometry.primitives import GeometryCollection, Point, Circle
from geometry.views import build_front_view, build_section_view, build_layout

@pytest.fixture
def dummy_component() -> ParsedComponent:
    desc = ComponentDescription(
        raw_text="",
        projection_type="Third Angle",
        drawing_number="123",
        title="Test",
        scale="1:1",
        standard="ISO",
        component_type="flange"
    )
    dims = [
        DimensionEntry(feature="Mounting Holes", dimension_raw="Ø15 mm", value=15.0, unit="mm", prefix="Ø", is_reference=False, tolerance="", critical=True),
        DimensionEntry(feature="Boss Outer Diameter", dimension_raw="Ø60 mm", value=60.0, unit="mm", prefix="Ø", is_reference=False, tolerance="", critical=True),
        DimensionEntry(feature="Internal Bore Diameter", dimension_raw="Ø40 mm", value=40.0, unit="mm", prefix="Ø", is_reference=False, tolerance="", critical=True),
    ]
    return ParsedComponent(description=desc, dimensions=dims)

def test_front_view_has_4_mounting_holes(dummy_component):
    fv = build_front_view(dummy_component)
    mounting_holes = [c for c in fv.circles if c.radius == 7.5]
    assert len(mounting_holes) == 4

def test_front_view_has_boss_circle(dummy_component):
    fv = build_front_view(dummy_component)
    boss_circles = [c for c in fv.circles if c.radius == 30.0]
    assert len(boss_circles) == 1

def test_front_view_has_bore_circle(dummy_component):
    fv = build_front_view(dummy_component)
    bore_circles = [c for c in fv.circles if c.radius == 20.0]
    assert len(bore_circles) == 1

def test_front_view_has_centerlines(dummy_component):
    fv = build_front_view(dummy_component)
    centerlines = [l for l in fv.lines if l.layer == "center"]
    assert len(centerlines) >= 2

def test_section_view_has_hatch(dummy_component):
    sv = build_section_view(dummy_component)
    assert len(sv.hatches) > 0

def test_section_view_bore_is_dashed(dummy_component):
    sv = build_section_view(dummy_component)
    hidden_lines = [l for l in sv.lines if l.layer == "hidden"]
    assert len(hidden_lines) >= 2

def test_layout_canvas_is_A3(dummy_component):
    layout = build_layout(dummy_component)
    assert layout["canvas_width"] == 420.0
    assert layout["canvas_height"] == 297.0

def test_geometry_collection_translate():
    coll = GeometryCollection()
    coll.circles.append(Circle(Point(0, 0), 10.0))
    t_coll = coll.translate(10, 20)
    assert t_coll.circles[0].center.x == 10
    assert t_coll.circles[0].center.y == 20
