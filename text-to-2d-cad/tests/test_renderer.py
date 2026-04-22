import pytest
import os
from parser.models import ParsedComponent, ComponentDescription
from geometry.primitives import GeometryCollection, Point, Line, Circle, HatchRegion
from drawing.annotations import AnnotationCollection, ArrowHead
from drawing.renderer import CADRenderer

@pytest.fixture
def dummy_component() -> ParsedComponent:
    desc = ComponentDescription(
        raw_text="", projection_type="Third Angle", drawing_number="BM-B-112",
        title="Test", scale="1:1", standard="ISO", component_type="flange"
    )
    return ParsedComponent(description=desc, dimensions=[])

@pytest.fixture
def empty_layout():
    return {
        "front_view": GeometryCollection(),
        "section_view": GeometryCollection(),
        "front_view_origin": Point(85, 148),
        "section_view_origin": Point(270, 148)
    }

@pytest.fixture
def empty_annotations():
    return AnnotationCollection()

def test_canvas_setup_creates_figure(empty_layout, empty_annotations):
    renderer = CADRenderer(empty_layout, empty_annotations)
    renderer.setup_canvas()
    assert renderer.fig is not None
    assert renderer.ax is not None

def test_draw_line_solid(empty_layout, empty_annotations):
    renderer = CADRenderer(empty_layout, empty_annotations)
    renderer.setup_canvas()
    initial_lines = len(renderer.ax.lines)
    renderer._draw_line(Line(Point(0,0), Point(10,10)))
    assert len(renderer.ax.lines) == initial_lines + 1

def test_draw_circle_adds_patch(empty_layout, empty_annotations):
    renderer = CADRenderer(empty_layout, empty_annotations)
    renderer.setup_canvas()
    initial_patches = len(renderer.ax.patches)
    renderer._draw_circle(Circle(Point(0,0), 10))
    assert len(renderer.ax.patches) == initial_patches + 1

def test_draw_hatch_adds_lines(empty_layout, empty_annotations):
    renderer = CADRenderer(empty_layout, empty_annotations)
    renderer.setup_canvas()
    initial_lines = len(renderer.ax.lines)
    hr = HatchRegion(boundary_lines=[
        Line(Point(0,0), Point(10,0)),
        Line(Point(10,0), Point(10,10)),
        Line(Point(10,10), Point(0,10)),
        Line(Point(0,10), Point(0,0))
    ], spacing=2.0)
    renderer._draw_hatch(hr)
    assert len(renderer.ax.lines) > initial_lines + 3

def test_arrowhead_is_triangle(empty_layout, empty_annotations):
    renderer = CADRenderer(empty_layout, empty_annotations)
    renderer.setup_canvas()
    initial_patches = len(renderer.ax.patches)
    renderer._draw_arrowhead(ArrowHead(tip=Point(0,0), direction=45.0))
    assert len(renderer.ax.patches) == initial_patches + 1

def test_title_block_contains_part_number(dummy_component, empty_layout, empty_annotations):
    renderer = CADRenderer(empty_layout, empty_annotations)
    renderer.setup_canvas()
    renderer.render_title_block(dummy_component)
    texts = [t.get_text() for t in renderer.ax.texts]
    assert "BM-B-112" in texts

def test_full_render_creates_file():
    from main import run_pipeline
    from examples.flange_input import DESCRIPTION, MEASUREMENTS
    output_path = "output/drawing.png"
    if os.path.exists(output_path):
        os.remove(output_path)
    run_pipeline(DESCRIPTION, MEASUREMENTS, output_path)
    assert os.path.exists(output_path)
    assert os.path.getsize(output_path) > 50000
