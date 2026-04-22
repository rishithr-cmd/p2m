from parser.models import ParsedComponent
from geometry.primitives import Point
from .annotations import (
    LinearDimension, DiameterDimension, RadiusDimension,
    ChamferDimension, ReferenceLabel, SectionLabel,
    AnnotationCollection
)

def annotate_front_view(component: ParsedComponent, front_view_origin: Point) -> AnnotationCollection:
    coll = AnnotationCollection()
    cx = front_view_origin.x
    cy = front_view_origin.y
    
    # 1. TOP WIDTH REFERENCE
    coll.linear_dims.append(LinearDimension(
        start=Point(cx-35, cy+55), end=Point(cx+35, cy+55),
        offset=8, direction="horizontal", text="70 REF", layer="dimension"
    ))
    
    # 2. BOTTOM WIDTH REFERENCE
    coll.linear_dims.append(LinearDimension(
        start=Point(cx-50, cy-55), end=Point(cx+50, cy-55),
        offset=8, direction="horizontal", text="100 REF"
    ))
    
    # 3. UPPER HOLE HALF-PITCH
    coll.linear_dims.append(LinearDimension(
        start=Point(cx-20, cy+55), end=Point(cx, cy+55),
        offset=5, direction="horizontal", text="20"
    ))
    coll.linear_dims.append(LinearDimension(
        start=Point(cx, cy+55), end=Point(cx+20, cy+55),
        offset=5, direction="horizontal", text="20"
    ))
    
    # 4. LOWER HOLE HALF-PITCH
    coll.linear_dims.append(LinearDimension(
        start=Point(cx-30, cy-62), end=Point(cx, cy-62),
        offset=5, direction="horizontal", text="30"
    ))
    coll.linear_dims.append(LinearDimension(
        start=Point(cx, cy-62), end=Point(cx+30, cy-62),
        offset=5, direction="horizontal", text="30"
    ))
    
    # 5. LEFT SIDE VERTICAL DIMENSION
    coll.linear_dims.append(LinearDimension(
        start=Point(cx-60, cy+25), end=Point(cx-60, cy-25),
        offset=5, direction="vertical", text="50"
    ))
    
    # 6. LEFT SIDE VERTICAL DIMENSION (bottom)
    coll.linear_dims.append(LinearDimension(
        start=Point(cx-60, cy-25), end=Point(cx-60, cy-55),
        offset=5, direction="vertical", text="40"
    ))
    
    # 7. MOUNTING HOLE DIAMETER
    coll.diameter_dims.append(DiameterDimension(
        circle_center=Point(cx-20, cy+25), radius=7.5,
        angle=135.0, text="Ø15", leader_length=12.0
    ))
    
    # 8. BOTTOM PROFILE RADIUS
    coll.radius_dims.append(RadiusDimension(
        arc_center=Point(cx, cy-125), radius=70.0,
        angle=60.0, text="R70 REF"
    ))
    
    # 9. SECTION CUT LABELS
    coll.section_labels.append(SectionLabel(
        position=Point(cx-45, cy+58), label="A"
    ))
    coll.section_labels.append(SectionLabel(
        position=Point(cx-45, cy-68), label="A"
    ))
    
    return coll

def annotate_section_view(component: ParsedComponent, section_view_origin: Point) -> AnnotationCollection:
    coll = AnnotationCollection()
    cx = section_view_origin.x
    cy = section_view_origin.y
    
    # 1. BASE THICKNESS
    coll.linear_dims.append(LinearDimension(
        start=Point(cx-30, cy-20), end=Point(cx+30, cy-20),
        text="20", offset=8, direction="horizontal"
    ))
    
    # 2. BOSS LENGTH
    coll.linear_dims.append(LinearDimension(
        start=Point(cx-30, cy+20), end=Point(cx+30, cy+20),
        text="40", offset=8, direction="horizontal"
    ))
    
    # 3. BOSS OUTER DIAMETER
    coll.linear_dims.append(LinearDimension(
        start=Point(cx+30, cy-20), end=Point(cx+30, cy+20),
        text="Ø60", offset=10, direction="vertical"
    ))
    
    # 4. BORE DIAMETER
    coll.linear_dims.append(LinearDimension(
        start=Point(cx+20, cy-20), end=Point(cx+20, cy+20),
        text="Ø40", offset=5, direction="vertical"
    ))
    
    # 5. SECOND BORE LABEL
    coll.diameter_dims.append(DiameterDimension(
        circle_center=Point(cx, cy), radius=20.0,
        angle=0.0, text="Ø40", leader_length=15.0
    ))
    
    # 6. CHAMFER
    coll.chamfer_dims.append(ChamferDimension(
        chamfer_point=Point(cx+30, cy+20), text="CH 5",
        angle=225.0, leader_length=14.0
    ))
    
    # 7. SECTION TITLE
    coll.ref_labels.append(ReferenceLabel(
        position=Point(cx, cy-55), text="SECTION A-A"
    ))
    
    return coll

def build_all_annotations(component: ParsedComponent, layout: dict) -> AnnotationCollection:
    fv_origin = layout["front_view_origin"]
    sv_origin = layout["section_view_origin"]
    
    ac1 = annotate_front_view(component, fv_origin)
    ac2 = annotate_section_view(component, sv_origin)
    
    coll = AnnotationCollection()
    coll.linear_dims = ac1.linear_dims + ac2.linear_dims
    coll.diameter_dims = ac1.diameter_dims + ac2.diameter_dims
    coll.radius_dims = ac1.radius_dims + ac2.radius_dims
    coll.chamfer_dims = ac1.chamfer_dims + ac2.chamfer_dims
    coll.ref_labels = ac1.ref_labels + ac2.ref_labels
    coll.section_labels = ac1.section_labels + ac2.section_labels
    return coll
