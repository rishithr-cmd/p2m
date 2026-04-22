import ezdxf
from ezdxf import units
from ezdxf.enums import TextEntityAlignment
from parser.models import ParsedComponent
from geometry.primitives import GeometryCollection, Line, Circle, Arc, Rectangle, HatchRegion, Point
from drawing.annotations import AnnotationCollection, LinearDimension, DiameterDimension, RadiusDimension, ChamferDimension, ReferenceLabel, SectionLabel

class DWGExporter:
    def __init__(self):
        self.doc = None
        self.msp = None

    def setup_document(self):
        self.doc = ezdxf.new("R2010")
        self.doc.units = units.MM
        self.msp = self.doc.modelspace()
        self._setup_layers()
        self.doc.linetypes.add("DASHED", pattern=[0.5, -0.25])
        self.doc.linetypes.add("CENTER", pattern=[1.0, -0.25, 0.25, -0.25])

    def _setup_layers(self):
        layers_config = [
            ("VISIBLE",    7, "CONTINUOUS", 50),
            ("HIDDEN",     3, "DASHED",     25),
            ("CENTER",     1, "CENTER",     25),
            ("DIMENSION",  2, "CONTINUOUS", 18),
            ("HATCH",      8, "CONTINUOUS", 13),
            ("SECTION_CUT",6, "CONTINUOUS", 70),
            ("TITLE_BLOCK",7, "CONTINUOUS", 50),
            ("BORDER",     7, "CONTINUOUS", 100),
        ]
        for name, color, linetype, lw in layers_config:
            layer = self.doc.layers.add(name)
            layer.color = color
            layer.linetype = linetype
            layer.lineweight = lw

    def export_geometry(self, geo: GeometryCollection):
        for line in geo.lines:
            self._add_line(line)
        for circle in geo.circles:
            self._add_circle(circle)
        for arc in geo.arcs:
            self._add_arc(arc)
        for rect in geo.rectangles:
            self._add_rectangle(rect)
        for hatch in geo.hatches:
            self._add_hatch(hatch)

    def _add_line(self, line: Line):
        layer = self._get_layer(line.layer)
        self.msp.add_line(
            start=(line.start.x, line.start.y),
            end=(line.end.x, line.end.y),
            dxfattribs={"layer": layer}
        )

    def _add_circle(self, circle: Circle):
        layer = self._get_layer(circle.layer)
        self.msp.add_circle(
            center=(circle.center.x, circle.center.y, 0),
            radius=circle.radius,
            dxfattribs={"layer": layer}
        )

    def _add_arc(self, arc: Arc):
        layer = self._get_layer(arc.layer)
        self.msp.add_arc(
            center=(arc.center.x, arc.center.y, 0),
            radius=arc.radius,
            start_angle=arc.start_angle,
            end_angle=arc.end_angle,
            dxfattribs={"layer": layer}
        )

    def _add_rectangle(self, rect: Rectangle):
        layer = self._get_layer(rect.layer)
        corners = rect.corners()
        for i in range(4):
            p1 = corners[i]
            p2 = corners[(i+1) % 4]
            self.msp.add_line(
                start=(p1.x, p1.y),
                end=(p2.x, p2.y),
                dxfattribs={"layer": layer}
            )

    def _add_hatch(self, hatch: HatchRegion):
        h = self.msp.add_hatch(color=8, dxfattribs={"layer": "HATCH"})
        h.set_pattern_fill("ANSI31", scale=hatch.spacing/5.0, angle=hatch.angle)
        boundary_points = []
        if hatch.boundary_lines:
            boundary_points.append((hatch.boundary_lines[0].start.x, hatch.boundary_lines[0].start.y))
            for bl in hatch.boundary_lines:
                boundary_points.append((bl.end.x, bl.end.y))
        if len(boundary_points) >= 3:
            h.paths.add_polyline_path(boundary_points, is_closed=True)

    def _get_layer(self, primitive_layer: str) -> str:
        layer_map = {
            "visible":    "VISIBLE",
            "hidden":     "HIDDEN",
            "center":     "CENTER",
            "dimension":  "DIMENSION",
            "hatch":      "HATCH",
            "section_cut":"SECTION_CUT",
        }
        return layer_map.get(primitive_layer, "VISIBLE")

    def export_annotations(self, annotations: AnnotationCollection):
        for dim in annotations.linear_dims:
            self._add_linear_dimension(dim)
        for dim in annotations.diameter_dims:
            self._add_diameter_annotation(dim)
        for dim in annotations.radius_dims:
            self._add_radius_annotation(dim)
        for dim in annotations.chamfer_dims:
            self._add_chamfer_annotation(dim)
        for label in annotations.ref_labels:
            self._add_text(label.position, label.text, height=3.0, layer="DIMENSION")
        for label in annotations.section_labels:
            self._add_text(label.position, label.label, height=4.0, layer="SECTION_CUT")

    def _add_linear_dimension(self, dim: LinearDimension):
        try:
            if dim.direction == "horizontal":
                self.msp.add_linear_dim(
                    base=(dim.dim_line_start().x, dim.dim_line_start().y),
                    p1=(dim.start.x, dim.start.y),
                    p2=(dim.end.x,   dim.end.y),
                    angle=0,
                    override={"dimtxt": 2.5, "dimasz": 2.0, "dimclrd": 2, "dimclrt": 2},
                    dxfattribs={"layer": "DIMENSION"}
                ).render()
            elif dim.direction == "vertical":
                self.msp.add_linear_dim(
                    base=(dim.dim_line_start().x, dim.dim_line_start().y),
                    p1=(dim.start.x, dim.start.y),
                    p2=(dim.end.x,   dim.end.y),
                    angle=90,
                    override={"dimtxt": 2.5, "dimasz": 2.0, "dimclrd": 2, "dimclrt": 2},
                    dxfattribs={"layer": "DIMENSION"}
                ).render()
            else:
                self.msp.add_aligned_dim(
                    p1=(dim.start.x, dim.start.y),
                    p2=(dim.end.x,   dim.end.y),
                    distance=dim.offset,
                    override={"dimtxt": 2.5, "dimasz": 2.0},
                    dxfattribs={"layer": "DIMENSION"}
                ).render()
        except Exception:
            self._add_dim_fallback(dim)

    def _add_dim_fallback(self, dim: LinearDimension):
        dl_s = dim.dim_line_start()
        dl_e = dim.dim_line_end()
        self.msp.add_line((dl_s.x, dl_s.y), (dl_e.x, dl_e.y), dxfattribs={"layer": "DIMENSION"})
        tp = dim.text_position()
        self._add_text(tp, dim.text, height=2.5, layer="DIMENSION")

    def _add_diameter_annotation(self, dim: DiameterDimension):
        ls = dim.leader_start()
        le = dim.leader_end()
        self.msp.add_line((ls.x, ls.y), (le.x, le.y), dxfattribs={"layer": "DIMENSION"})
        shelf_end_x = le.x + 8
        self.msp.add_line((le.x, le.y), (shelf_end_x, le.y), dxfattribs={"layer": "DIMENSION"})
        tp = dim.text_position()
        self._add_text(tp, dim.text, height=2.5, layer="DIMENSION")

    def _add_radius_annotation(self, dim: RadiusDimension):
        ls = dim.leader_start()
        le = dim.leader_end()
        self.msp.add_line((ls.x, ls.y), (le.x, le.y), dxfattribs={"layer": "DIMENSION"})
        tp = dim.text_position()
        self._add_text(tp, dim.text, height=2.5, layer="DIMENSION")

    def _add_chamfer_annotation(self, dim: ChamferDimension):
        ls = dim.leader_start()
        le = dim.leader_end()
        self.msp.add_line((ls.x, ls.y), (le.x, le.y), dxfattribs={"layer": "DIMENSION"})
        tp = dim.text_position()
        self._add_text(tp, dim.text, height=2.5, layer="DIMENSION")

    def _add_text(self, position: Point, text: str, height: float = 2.5, layer: str = "DIMENSION"):
        self.msp.add_text(
            text,
            dxfattribs={"layer": layer, "height": height, "insert": (position.x, position.y)}
        ).set_placement((position.x, position.y), align=TextEntityAlignment.LEFT)

    def export_title_block(self, component: ParsedComponent):
        tb_x, tb_y = 250.0, 5.0
        tb_w, tb_h  = 165.0, 35.0
        corners = [(tb_x, tb_y), (tb_x+tb_w, tb_y), (tb_x+tb_w, tb_y+tb_h), (tb_x, tb_y+tb_h)]
        for i in range(4):
            self.msp.add_line(corners[i], corners[(i+1)%4], dxfattribs={"layer": "TITLE_BLOCK"})
        mid_y = tb_y + tb_h/2
        self.msp.add_line((tb_x, mid_y), (tb_x+tb_w, mid_y), dxfattribs={"layer": "TITLE_BLOCK"})
        mid_x = tb_x + tb_w * 0.4
        self.msp.add_line((mid_x, tb_y), (mid_x, tb_y+tb_h), dxfattribs={"layer": "TITLE_BLOCK"})
        desc = component.description
        fields = [
            (tb_x+2, tb_y+tb_h*0.78, "Part Number",            2.0),
            (tb_x+2, tb_y+tb_h*0.52, desc.drawing_number,      3.0),
            (mid_x+2,tb_y+tb_h*0.78, "Sheet size",             2.0),
            (mid_x+2,tb_y+tb_h*0.52, "A3",                     3.0),
            (tb_x+2, tb_y+tb_h*0.25, f"SCALE: {desc.scale}",  1.8),
            (mid_x+2,tb_y+tb_h*0.25, "ALL DIMS IN mm",         1.8),
        ]
        for fx, fy, text, h in fields:
            self._add_text(Point(fx, fy), text, height=h, layer="TITLE_BLOCK")

    def export_border(self):
        border_pts = [(5,5),(415,5),(415,292),(5,292)]
        for i in range(4):
            self.msp.add_line(border_pts[i], border_pts[(i+1)%4], dxfattribs={"layer": "BORDER"})

    def save(self, output_path: str):
        self.doc.saveas(output_path)
        print(f"DWG file saved: {output_path}")

    def export(self, layout: dict, annotations: AnnotationCollection, component: ParsedComponent, output_path: str):
        self.setup_document()
        self.export_border()
        self.export_geometry(layout["front_view"])
        self.export_geometry(layout["section_view"])
        self.export_annotations(annotations)
        self.export_title_block(component)
        self.save(output_path)
