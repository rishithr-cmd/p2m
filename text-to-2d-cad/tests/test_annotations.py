import pytest
import math
from parser.models import ParsedComponent, ComponentDescription
from geometry.primitives import Point
from drawing.annotations import LinearDimension, DiameterDimension, RadiusDimension, ChamferDimension, AnnotationCollection
from drawing.dimension_builder import annotate_front_view, annotate_section_view, build_all_annotations

@pytest.fixture
def dummy_component() -> ParsedComponent:
    desc = ComponentDescription(
        raw_text="", projection_type="Third Angle", drawing_number="123",
        title="Test", scale="1:1", standard="ISO", component_type="flange"
    )
    return ParsedComponent(description=desc, dimensions=[])

@pytest.fixture
def layout():
    return {
        "front_view_origin": Point(85, 148),
        "section_view_origin": Point(270, 148)
    }

def test_front_view_annotation_count(dummy_component):
    coll = annotate_front_view(dummy_component, Point(0, 0))
    assert coll.count() >= 9

def test_linear_dim_dim_line_horizontal():
    ld = LinearDimension(start=Point(0, 0), end=Point(10, 0), offset=8, direction="horizontal", text="10")
    assert ld.dim_line_start().y == ld.dim_line_end().y

def test_linear_dim_ext_lines_vertical():
    ld = LinearDimension(start=Point(0, 0), end=Point(10, 0), offset=8, direction="horizontal", text="10")
    el1 = ld.ext_line_1()
    assert el1[0].x == el1[1].x
    assert el1[0].y != el1[1].y

def test_diameter_leader_starts_on_circle():
    dd = DiameterDimension(circle_center=Point(0,0), radius=10, angle=45, text="Ø20")
    ls = dd.leader_start()
    dist = math.hypot(ls.x, ls.y)
    assert abs(dist - 10.0) < 0.01

def test_radius_dim_text_outside_circle():
    rd = RadiusDimension(arc_center=Point(0,0), radius=10, angle=45, text="R10")
    le = rd.leader_end()
    dist = math.hypot(le.x, le.y)
    assert dist > 10.0

def test_chamfer_dim_has_leader():
    cd = ChamferDimension(chamfer_point=Point(5,5), text="CH 5")
    assert cd.leader_start() != cd.leader_end()

def test_section_view_has_section_title(dummy_component):
    coll = annotate_section_view(dummy_component, Point(0,0))
    has_section_title = False
    for lbl in coll.ref_labels:
        if "SECTION" in lbl.text:
            has_section_title = True
    assert has_section_title

def test_merge_annotations(dummy_component, layout):
    coll_fv = annotate_front_view(dummy_component, layout["front_view_origin"])
    coll_all = build_all_annotations(dummy_component, layout)
    assert coll_all.count() > coll_fv.count()

def test_arrows_point_inward():
    ld = LinearDimension(start=Point(0, 0), end=Point(10, 0), offset=8, direction="horizontal", text="10")
    arrs = ld.arrows()
    assert arrs[0].direction == 0.0
    assert arrs[1].direction == 180.0
