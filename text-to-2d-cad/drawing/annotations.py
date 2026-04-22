from dataclasses import dataclass, field
import math
from typing import List, Tuple
from geometry.primitives import Point, Line

@dataclass
class ArrowHead:
    tip: Point
    direction: float  # angle in degrees (0=right, 90=up, 180=left, 270=down)
    size: float = 2.5
    style: str = "filled"

@dataclass
class LinearDimension:
    start: Point
    end: Point
    offset: float
    direction: str  # "horizontal" | "vertical" | "aligned"
    text: str
    tolerance_text: str = ""
    text_pos: str = "above"
    layer: str = "dimension"
    
    def dim_line_start(self) -> Point:
        if self.direction == "horizontal":
            return Point(self.start.x, self.start.y + self.offset)
        elif self.direction == "vertical":
            return Point(self.start.x + self.offset, self.start.y)
        return self.start

    def dim_line_end(self) -> Point:
        if self.direction == "horizontal":
            return Point(self.end.x, self.end.y + self.offset)
        elif self.direction == "vertical":
            return Point(self.end.x + self.offset, self.end.y)
        return self.end
        
    def ext_line_1(self) -> Tuple[Point, Point]:
        ext_start = self.start
        if self.direction == "horizontal":
            ext_end = Point(self.start.x, self.start.y + self.offset + (2 if self.offset > 0 else -2))
        elif self.direction == "vertical":
            ext_end = Point(self.start.x + self.offset + (2 if self.offset > 0 else -2), self.start.y)
        else:
            ext_end = ext_start
        return (ext_start, ext_end)
        
    def ext_line_2(self) -> Tuple[Point, Point]:
        ext_start = self.end
        if self.direction == "horizontal":
            ext_end = Point(self.end.x, self.end.y + self.offset + (2 if self.offset > 0 else -2))
        elif self.direction == "vertical":
            ext_end = Point(self.end.x + self.offset + (2 if self.offset > 0 else -2), self.end.y)
        else:
            ext_end = ext_start
        return (ext_start, ext_end)
        
    def text_position(self) -> Point:
        ds = self.dim_line_start()
        de = self.dim_line_end()
        cx = (ds.x + de.x) / 2.0
        cy = (ds.y + de.y) / 2.0
        if self.direction == "horizontal":
            return Point(cx, cy + (2.0 if self.offset >= 0 else -2.0))
        elif self.direction == "vertical":
            return Point(cx + (2.0 if self.offset >= 0 else -2.0), cy)
        return Point(cx, cy)
        
    def arrows(self) -> List[ArrowHead]:
        ds = self.dim_line_start()
        de = self.dim_line_end()
        if self.direction == "horizontal":
            return [
                ArrowHead(tip=ds, direction=0.0),   
                ArrowHead(tip=de, direction=180.0)  
            ]
        elif self.direction == "vertical":
            if ds.y < de.y:
                return [
                    ArrowHead(tip=ds, direction=90.0),   
                    ArrowHead(tip=de, direction=270.0)   
                ]
            else:
                return [
                    ArrowHead(tip=ds, direction=270.0),
                    ArrowHead(tip=de, direction=90.0)
                ]
        return []

@dataclass
class DiameterDimension:
    circle_center: Point
    radius: float
    angle: float
    text: str
    tolerance_text: str = ""
    leader_length: float = 15.0
    layer: str = "dimension"
    
    def leader_start(self) -> Point:
        rad = math.radians(self.angle)
        return Point(
            self.circle_center.x + self.radius * math.cos(rad),
            self.circle_center.y + self.radius * math.sin(rad)
        )
        
    def leader_end(self) -> Point:
        rad = math.radians(self.angle)
        dist = self.radius + self.leader_length
        return Point(
            self.circle_center.x + dist * math.cos(rad),
            self.circle_center.y + dist * math.sin(rad)
        )
        
    def text_position(self) -> Point:
        le = self.leader_end()
        return Point(le.x + 2.0, le.y)

@dataclass
class RadiusDimension:
    arc_center: Point
    radius: float
    angle: float
    text: str
    layer: str = "dimension"
    leader_length: float = 15.0
    
    def leader_start(self) -> Point:
        rad = math.radians(self.angle)
        return Point(
            self.arc_center.x + self.radius * math.cos(rad),
            self.arc_center.y + self.radius * math.sin(rad)
        )
        
    def leader_end(self) -> Point:
        rad = math.radians(self.angle)
        dist = self.radius + self.leader_length
        return Point(
            self.arc_center.x + dist * math.cos(rad),
            self.arc_center.y + dist * math.sin(rad)
        )
        
    def text_position(self) -> Point:
        le = self.leader_end()
        return Point(le.x + 2.0, le.y)

@dataclass
class ChamferDimension:
    chamfer_point: Point
    text: str
    angle: float = 225.0
    leader_length: float = 12.0
    layer: str = "dimension"
    
    def leader_start(self) -> Point:
        return self.chamfer_point
        
    def leader_end(self) -> Point:
        rad = math.radians(self.angle)
        return Point(
            self.chamfer_point.x + self.leader_length * math.cos(rad),
            self.chamfer_point.y + self.leader_length * math.sin(rad)
        )
        
    def text_position(self) -> Point:
        le = self.leader_end()
        return Point(le.x + 2.0, le.y)

@dataclass
class ReferenceLabel:
    position: Point
    text: str
    layer: str = "dimension"

@dataclass
class SectionLabel:
    position: Point
    label: str = "A"
    cut_line: Line = None
    layer: str = "section"

@dataclass
class AnnotationCollection:
    linear_dims: List[LinearDimension] = field(default_factory=list)
    diameter_dims: List[DiameterDimension] = field(default_factory=list)
    radius_dims: List[RadiusDimension] = field(default_factory=list)
    chamfer_dims: List[ChamferDimension] = field(default_factory=list)
    ref_labels: List[ReferenceLabel] = field(default_factory=list)
    section_labels: List[SectionLabel] = field(default_factory=list)

    def all_annotations(self) -> list:
        return self.linear_dims + self.diameter_dims + self.radius_dims + \
               self.chamfer_dims + self.ref_labels + self.section_labels

    def count(self) -> int:
        return len(self.all_annotations())
