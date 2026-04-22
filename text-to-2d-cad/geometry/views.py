from parser.models import ParsedComponent
from .primitives import Point, Line, Circle, Arc, Rectangle, HatchRegion, GeometryCollection

def _get_val(component: ParsedComponent, name: str, default: float) -> float:
    dim = component.get_by_feature(name)
    if dim is not None:
        return dim.value
    return default

def build_front_view(component: ParsedComponent) -> GeometryCollection:
    boss_outer_dia = component.get_diameter("Boss Outer Diameter") or 60.0
    bore_dia = component.get_diameter("Internal Bore Diameter") or 40.0
    hole_dia = component.get_diameter("Mounting Holes") or 15.0
    
    top_half_pitch = _get_val(component, "Upper Hole Horizontal Half-Pitch", 20.0)
    bot_half_pitch = _get_val(component, "Lower Hole Horizontal Half-Pitch", 30.0)
    top_offset = _get_val(component, "Hole Vertical Offset (Top)", 50.0)
    bot_offset = _get_val(component, "Hole Vertical Offset (Bottom)", 40.0)
    base_width = _get_val(component, "Overall Bottom Width", 100.0)
    base_radius = _get_val(component, "Bottom Profile Radius", 70.0)

    coll = GeometryCollection()

    p_top_left = Point(-30, top_offset)
    p_top_right = Point(30, top_offset)
    
    coll.lines.append(Line(p_top_left, p_top_right))
    coll.arcs.append(Arc(Point(-30, top_offset - 5), 5.0, 90, 180))
    coll.arcs.append(Arc(Point(30, top_offset - 5), 5.0, 0, 90))
    
    coll.lines.append(Line(Point(-35, top_offset - 5), Point(-base_width/2, -bot_offset)))
    coll.lines.append(Line(Point(35, top_offset - 5), Point(base_width/2, -bot_offset)))
    
    coll.lines.append(Line(Point(-base_width/2, -bot_offset), Point(base_width/2, -bot_offset)))

    coll.circles.append(Circle(Point(0, 0), boss_outer_dia / 2.0))
    coll.circles.append(Circle(Point(0, 0), bore_dia / 2.0))

    r_hole = hole_dia / 2.0
    coll.circles.append(Circle(Point(-top_half_pitch, top_offset/2.0), r_hole))
    coll.circles.append(Circle(Point(top_half_pitch, top_offset/2.0), r_hole))
    coll.circles.append(Circle(Point(-bot_half_pitch, -bot_offset/2.0), r_hole))
    coll.circles.append(Circle(Point(bot_half_pitch, -bot_offset/2.0), r_hole))

    hw = base_width / 2.0 + 10
    hh = top_offset + 10
    coll.lines.append(Line(Point(-hw, 0), Point(hw, 0), style="centerline", layer="center"))
    coll.lines.append(Line(Point(0, -hh), Point(0, hh), style="centerline", layer="center"))

    y_top = hh
    y_bot = -hh
    coll.lines.append(Line(Point(0, y_top), Point(0, y_top + 10), style="solid", layer="section_cut"))
    coll.lines.append(Line(Point(0, y_bot), Point(0, y_bot - 10), style="solid", layer="section_cut"))

    return coll

def build_section_view(component: ParsedComponent) -> GeometryCollection:
    boss_outer_dia = component.get_diameter("Boss Outer Diameter") or 60.0
    bore_dia = component.get_diameter("Internal Bore Diameter") or 40.0
    base_thickness = _get_val(component, "Flange Base Thickness", 20.0)
    boss_length = _get_val(component, "Boss Length", 40.0)
    chamfer = _get_val(component, "Chamfer on Boss", 5.0)

    coll = GeometryCollection()

    w_base = boss_outer_dia
    r_base = Rectangle(Point(-w_base/2, 0), w_base, base_thickness)
    coll.rectangles.append(r_base)

    w_boss = boss_outer_dia
    r_boss = Rectangle(Point(-w_boss/2, base_thickness), w_boss, boss_length)
    coll.rectangles.append(r_boss)

    h_total = base_thickness + boss_length
    x_bore = bore_dia / 2.0
    coll.lines.append(Line(Point(-x_bore, 0), Point(-x_bore, h_total), style="hidden", layer="hidden"))
    coll.lines.append(Line(Point(x_bore, 0), Point(x_bore, h_total), style="hidden", layer="hidden"))

    p_tl1 = Point(-w_boss/2 + chamfer, h_total)
    p_tl2 = Point(-w_boss/2, h_total - chamfer)
    coll.lines.append(Line(p_tl1, p_tl2))

    p_tr1 = Point(w_boss/2 - chamfer, h_total)
    p_tr2 = Point(w_boss/2, h_total - chamfer)
    coll.lines.append(Line(p_tr1, p_tr2))

    left_bounds = [
        Line(Point(-w_boss/2, 0), Point(-bore_dia/2, 0)),
        Line(Point(-bore_dia/2, 0), Point(-bore_dia/2, h_total)),
        Line(Point(-bore_dia/2, h_total), p_tl1),
        Line(p_tl1, p_tl2),
        Line(p_tl2, Point(-w_boss/2, 0))
    ]
    coll.hatches.append(HatchRegion(left_bounds, 45.0, 3.0))

    right_bounds = [
        Line(Point(bore_dia/2, 0), Point(w_boss/2, 0)),
        Line(Point(w_boss/2, 0), p_tr2),
        Line(p_tr2, p_tr1),
        Line(p_tr1, Point(bore_dia/2, h_total)),
        Line(Point(bore_dia/2, h_total), Point(bore_dia/2, 0))
    ]
    coll.hatches.append(HatchRegion(right_bounds, 45.0, 3.0))

    coll.lines.append(Line(Point(0, -10), Point(0, h_total + 10), style="centerline", layer="center"))

    return coll

def build_layout(component: ParsedComponent) -> dict:
    fv = build_front_view(component)
    sv = build_section_view(component)

    fv_origin = Point(85, 148)
    sv_origin = Point(270, 148)

    fv_translated = fv.translate(fv_origin.x, fv_origin.y)
    sv_translated = sv.translate(sv_origin.x, sv_origin.y)

    return {
        "front_view": fv_translated,
        "section_view": sv_translated,
        "canvas_width": 420.0,
        "canvas_height": 297.0,
        "front_view_origin": fv_origin,
        "section_view_origin": sv_origin,
    }
