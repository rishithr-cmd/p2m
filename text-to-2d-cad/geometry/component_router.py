from parser.models import ParsedComponent
from geometry.views import build_front_view, build_section_view
from geometry.bracket_views import build_bracket_views
from geometry.shaft_views import build_shaft_views
from geometry.primitives import Point

def route_component(parsed: ParsedComponent) -> dict:
    ctype = parsed.description.component_type
    
    FRONT_VIEW_ORIGIN = (85, 148)
    SECTION_VIEW_ORIGIN = (270, 148)

    if ctype == "bracket":
        return build_bracket_views(parsed)
    elif ctype == "shaft":
        return build_shaft_views(parsed)
    else:
        return {
            "front_view":   build_front_view(parsed).translate(*FRONT_VIEW_ORIGIN),
            "section_view": build_section_view(parsed).translate(*SECTION_VIEW_ORIGIN),
            "canvas_width":  420.0,
            "canvas_height": 297.0,
            "front_view_origin":   Point(*FRONT_VIEW_ORIGIN),
            "section_view_origin": Point(*SECTION_VIEW_ORIGIN),
        }
