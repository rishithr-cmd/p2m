from dataclasses import dataclass, field
from typing import List

@dataclass
class Point:
    x: float
    y: float
    
    def translate(self, dx: float, dy: float) -> 'Point':
        return Point(self.x + dx, self.y + dy)
        
    def scale(self, factor: float) -> 'Point':
        return Point(self.x * factor, self.y * factor)

@dataclass
class Line:
    start: Point
    end: Point
    style: str = "solid"     # "solid" | "dashed" | "centerline" | "hidden"
    layer: str = "visible"   # "visible" | "hidden" | "center" | "dimension"

@dataclass
class Circle:
    center: Point
    radius: float
    style: str = "solid"
    layer: str = "visible"

@dataclass
class Arc:
    center: Point
    radius: float
    start_angle: float
    end_angle: float
    style: str = "solid"
    layer: str = "visible"

@dataclass
class Rectangle:
    origin: Point
    width: float
    height: float
    style: str = "solid"
    layer: str = "visible"
    
    def corners(self) -> List[Point]:
        p1 = self.origin
        p2 = Point(self.origin.x + self.width, self.origin.y)
        p3 = Point(self.origin.x + self.width, self.origin.y + self.height)
        p4 = Point(self.origin.x, self.origin.y + self.height)
        return [p1, p2, p3, p4]
        
    def center(self) -> Point:
        return Point(self.origin.x + self.width / 2.0, self.origin.y + self.height / 2.0)

@dataclass
class HatchRegion:
    boundary_lines: List[Line]
    angle: float = 45.0
    spacing: float = 3.0
    layer: str = "hatch"

@dataclass
class GeometryCollection:
    lines: List[Line] = field(default_factory=list)
    circles: List[Circle] = field(default_factory=list)
    arcs: List[Arc] = field(default_factory=list)
    rectangles: List[Rectangle] = field(default_factory=list)
    hatches: List[HatchRegion] = field(default_factory=list)

    def all_primitives(self) -> list:
        return self.lines + self.circles + self.arcs + self.rectangles + self.hatches

    def add(self, other: 'GeometryCollection') -> 'GeometryCollection':
        return GeometryCollection(
            lines=self.lines + other.lines,
            circles=self.circles + other.circles,
            arcs=self.arcs + other.arcs,
            rectangles=self.rectangles + other.rectangles,
            hatches=self.hatches + other.hatches
        )

    def translate(self, dx: float, dy: float) -> 'GeometryCollection':
        new_lines = [Line(l.start.translate(dx, dy), l.end.translate(dx, dy), l.style, l.layer) for l in self.lines]
        new_circles = [Circle(c.center.translate(dx, dy), c.radius, c.style, c.layer) for c in self.circles]
        new_arcs = [Arc(a.center.translate(dx, dy), a.radius, a.start_angle, a.end_angle, a.style, a.layer) for a in self.arcs]
        new_rects = [Rectangle(r.origin.translate(dx, dy), r.width, r.height, r.style, r.layer) for r in self.rectangles]
        
        new_hatches = []
        for h in self.hatches:
            new_bounds = [Line(l.start.translate(dx, dy), l.end.translate(dx, dy), l.style, l.layer) for l in h.boundary_lines]
            new_hatches.append(HatchRegion(new_bounds, h.angle, h.spacing, h.layer))
            
        return GeometryCollection(
            lines=new_lines,
            circles=new_circles,
            arcs=new_arcs,
            rectangles=new_rects,
            hatches=new_hatches
        )

    def scale(self, factor: float) -> 'GeometryCollection':
        new_lines = [Line(l.start.scale(factor), l.end.scale(factor), l.style, l.layer) for l in self.lines]
        new_circles = [Circle(c.center.scale(factor), c.radius * factor, c.style, c.layer) for c in self.circles]
        new_arcs = [Arc(a.center.scale(factor), a.radius * factor, a.start_angle, a.end_angle, a.style, a.layer) for a in self.arcs]
        new_rects = [Rectangle(r.origin.scale(factor), r.width * factor, r.height * factor, r.style, r.layer) for r in self.rectangles]
        
        new_hatches = []
        for h in self.hatches:
            new_bounds = [Line(l.start.scale(factor), l.end.scale(factor), l.style, l.layer) for l in h.boundary_lines]
            new_hatches.append(HatchRegion(new_bounds, h.angle, h.spacing * factor, h.layer))
            
        return GeometryCollection(
            lines=new_lines,
            circles=new_circles,
            arcs=new_arcs,
            rectangles=new_rects,
            hatches=new_hatches
        )
