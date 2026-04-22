from parser.models import ParsedComponent
from geometry.primitives import GeometryCollection, Point

def build_bracket_views(parsed: ParsedComponent) -> dict:
    empty = GeometryCollection([], [], [], [], [])
    return {
        "front_view":   empty,
        "section_view": empty,
        "canvas_width":  420.0,
        "canvas_height": 297.0,
        "front_view_origin":   Point(85, 148),
        "section_view_origin": Point(270, 148),
    }
