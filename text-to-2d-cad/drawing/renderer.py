import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
from matplotlib.patches import FancyArrowPatch, Arc as MplArc
import numpy as np

from parser.models import ParsedComponent
from geometry.primitives import GeometryCollection, Line, Circle, Arc, Rectangle, HatchRegion, Point
from drawing.annotations import AnnotationCollection, LinearDimension, DiameterDimension, RadiusDimension, ChamferDimension, ReferenceLabel, SectionLabel, ArrowHead
from drawing.styles import *

class CADRenderer:
    def __init__(self, layout: dict, annotations: AnnotationCollection):
        self.layout = layout
        self.annotations = annotations
        self.fig = None
        self.ax = None

    def setup_canvas(self):
        MM_TO_INCHES = 1/25.4
        fig_w = A3_WIDTH_MM * MM_TO_INCHES
        fig_h = A3_HEIGHT_MM * MM_TO_INCHES
        
        self.fig = plt.figure(figsize=(fig_w, fig_h), dpi=DPI, facecolor=CANVAS_BG_COLOR)
        self.ax = self.fig.add_axes([0, 0, 1, 1], facecolor=CANVAS_BG_COLOR)
        
        self.ax.set_xlim(0, A3_WIDTH_MM)
        self.ax.set_ylim(0, A3_HEIGHT_MM)
        self.ax.set_aspect('equal')
        self.ax.axis('off')
        
        da = mpatches.Rectangle((5, 5), A3_WIDTH_MM - 10, A3_HEIGHT_MM - 10, fill=True, facecolor=DRAWING_AREA_COLOR, edgecolor='none')
        self.ax.add_patch(da)

    def render_geometry(self, geo: GeometryCollection):
        for line in geo.lines:
            self._draw_line(line)
        for circle in geo.circles:
            self._draw_circle(circle)
        for arc in geo.arcs:
            self._draw_arc(arc)
        for rect in geo.rectangles:
            self._draw_rectangle(rect)
        for hatch in geo.hatches:
            self._draw_hatch(hatch)

    def _draw_line(self, line: Line):
        style = LINE_STYLES.get(line.style, LINE_STYLES["solid"])
        self.ax.plot([line.start.x, line.end.x], [line.start.y, line.end.y], **style)

    def _draw_circle(self, circle: Circle):
        style = LINE_STYLES.get(circle.style, LINE_STYLES["solid"])
        patch = plt.Circle((circle.center.x, circle.center.y), circle.radius, fill=False, **style)
        self.ax.add_patch(patch)

    def _draw_arc(self, arc: Arc):
        style = LINE_STYLES.get(arc.style, LINE_STYLES["solid"])
        patch = MplArc((arc.center.x, arc.center.y), 2*arc.radius, 2*arc.radius, angle=0, theta1=arc.start_angle, theta2=arc.end_angle, **style)
        self.ax.add_patch(patch)

    def _draw_rectangle(self, rect: Rectangle):
        style = LINE_STYLES.get(rect.style, LINE_STYLES["solid"])
        patch = mpatches.Rectangle((rect.origin.x, rect.origin.y), rect.width, rect.height, fill=False, **style)
        self.ax.add_patch(patch)

    def _draw_hatch(self, hatch: HatchRegion):
        if not hatch.boundary_lines:
            return
        xs = [l.start.x for l in hatch.boundary_lines] + [l.end.x for l in hatch.boundary_lines]
        ys = [l.start.y for l in hatch.boundary_lines] + [l.end.y for l in hatch.boundary_lines]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        angle_rad = np.radians(hatch.angle)
        span = max(x_max-x_min, y_max-y_min) * 2
        num_lines = int(span / hatch.spacing)
        cx, cy = (x_min + x_max) / 2, (y_min + y_max) / 2
        dx, dy = np.cos(angle_rad) * span, np.sin(angle_rad) * span
        perp_x, perp_y = -np.sin(angle_rad), np.cos(angle_rad)
        
        for i in range(-num_lines//2, num_lines//2 + 1):
            ox = cx + perp_x * i * hatch.spacing
            oy = cy + perp_y * i * hatch.spacing
            x0, y0 = ox - dx/2, oy - dy/2
            x1, y1 = ox + dx/2, oy + dy/2
            x0c, x1c = max(x_min, min(x_max, x0)), max(x_min, min(x_max, x1))
            y0c, y1c = max(y_min, min(y_max, y0)), max(y_min, min(y_max, y1))
            if (x0c, y0c) != (x1c, y1c):
                self.ax.plot([x0c, x1c], [y0c, y1c], color="#000000", linewidth=HATCH_LINEWIDTH, linestyle="-")

    def render_annotations(self, annotations: AnnotationCollection):
        for dim in annotations.linear_dims:
            self._draw_linear_dimension(dim)
        for dim in annotations.diameter_dims:
            self._draw_diameter_dimension(dim)
        for dim in annotations.radius_dims:
            self._draw_radius_dimension(dim)
        for dim in annotations.chamfer_dims:
            self._draw_chamfer_dimension(dim)
        for label in annotations.ref_labels:
            self._draw_ref_label(label)
        for label in annotations.section_labels:
            self._draw_section_label(label)

    def _draw_linear_dimension(self, dim: LinearDimension):
        for p1, p2 in [dim.ext_line_1(), dim.ext_line_2()]:
            self.ax.plot([p1.x, p2.x], [p1.y, p2.y], **LINE_STYLES["dimension"])
        dl_start = dim.dim_line_start()
        dl_end = dim.dim_line_end()
        self.ax.plot([dl_start.x, dl_end.x], [dl_start.y, dl_end.y], **LINE_STYLES["dimension"])
        for arrow in dim.arrows():
            self._draw_arrowhead(arrow)
        tp = dim.text_position()
        self.ax.text(tp.x, tp.y, dim.text, ha="center", va="center", **TEXT_STYLES["dimension"])
        if dim.tolerance_text:
            self.ax.text(tp.x, tp.y - 2.5, dim.tolerance_text, ha="center", va="center", **TEXT_STYLES["tolerance"])

    def _draw_diameter_dimension(self, dim: DiameterDimension):
        ls = dim.leader_start()
        le = dim.leader_end()
        self.ax.plot([ls.x, le.x], [ls.y, le.y], **LINE_STYLES["dimension"])
        shelf_end = Point(le.x + 8, le.y)
        self.ax.plot([le.x, shelf_end.x], [le.y, shelf_end.y], **LINE_STYLES["dimension"])
        arrow = ArrowHead(tip=ls, direction=(dim.angle + 180) % 360, size=ARROW_SIZE_MM)
        self._draw_arrowhead(arrow)
        tp = dim.text_position()
        self.ax.text(tp.x, tp.y, dim.text, ha="left", va="center", **TEXT_STYLES["dimension"])

    def _draw_radius_dimension(self, dim: RadiusDimension):
        ls = dim.leader_start()
        le = dim.leader_end()
        self.ax.plot([ls.x, le.x], [ls.y, le.y], **LINE_STYLES["dimension"])
        arrow = ArrowHead(tip=ls, direction=(dim.angle + 180) % 360, size=ARROW_SIZE_MM)
        self._draw_arrowhead(arrow)
        tp = dim.text_position()
        self.ax.text(tp.x, tp.y, dim.text, ha="center", va="bottom", **TEXT_STYLES["dimension"])

    def _draw_chamfer_dimension(self, dim: ChamferDimension):
        ls = dim.leader_start()
        le = dim.leader_end()
        self.ax.plot([ls.x, le.x], [ls.y, le.y], **LINE_STYLES["dimension"])
        arrow = ArrowHead(tip=ls, direction=(dim.angle + 180) % 360, size=ARROW_SIZE_MM)
        self._draw_arrowhead(arrow)
        tp = dim.text_position()
        self.ax.text(tp.x, tp.y, dim.text, ha="center", va="bottom", **TEXT_STYLES["dimension"])

    def _draw_ref_label(self, label: ReferenceLabel):
        self.ax.text(label.position.x, label.position.y, label.text, ha="center", va="center", **TEXT_STYLES["ref_label"])

    def _draw_section_label(self, label: SectionLabel):
        self.ax.text(label.position.x, label.position.y, label.label, ha="center", va="center", **TEXT_STYLES["section_label"])

    def _draw_arrowhead(self, arrow: ArrowHead):
        angle_rad = np.radians(arrow.direction)
        size = arrow.size
        base_cx = arrow.tip.x - np.cos(angle_rad) * size
        base_cy = arrow.tip.y - np.sin(angle_rad) * size
        perp = np.radians(arrow.direction + 90)
        half_w = size * 0.35
        p1 = (base_cx + np.cos(perp)*half_w, base_cy + np.sin(perp)*half_w)
        p2 = (base_cx - np.cos(perp)*half_w, base_cy - np.sin(perp)*half_w)
        tip = (arrow.tip.x, arrow.tip.y)
        triangle = plt.Polygon([tip, p1, p2], closed=True, facecolor=ARROW_COLOR, edgecolor=ARROW_COLOR, linewidth=0.3)
        self.ax.add_patch(triangle)

    def render_title_block(self, component: ParsedComponent):
        tb_x = TITLE_BLOCK_X_MM
        tb_y = 0
        tb_w = A3_WIDTH_MM - tb_x - 5
        tb_h = TITLE_BLOCK_HEIGHT_MM - 5

        patch = mpatches.Rectangle((tb_x, tb_y + 5), tb_w, tb_h, fill=False, **LINE_STYLES["border"])
        self.ax.add_patch(patch)

        mid_y = tb_y + 5 + tb_h/2
        self.ax.plot([tb_x, tb_x+tb_w], [mid_y, mid_y], **LINE_STYLES["thin"])
        mid_x = tb_x + tb_w * 0.4
        self.ax.plot([mid_x, mid_x], [tb_y+5, tb_y+5+tb_h], **LINE_STYLES["thin"])

        from drawing.title_block import build_title_block_text
        fields = build_title_block_text(component)
        for f in fields:
            if f["style"] == "logo":
                self.ax.text(f["x"], f["y"], f["text"], fontsize=18, fontweight="bold", fontfamily="monospace", ha="center", va="center", color="#000000")
            else:
                self.ax.text(f["x"], f["y"], f["text"], **TEXT_STYLES.get(f["style"], TEXT_STYLES["title_block"]))

    def render_border_and_zones(self):
        border = mpatches.Rectangle((5, 5), A3_WIDTH_MM-10, A3_HEIGHT_MM-10, fill=False, **LINE_STYLES["border"])
        self.ax.add_patch(border)
        inner = mpatches.Rectangle((10, 10), A3_WIDTH_MM-20, A3_HEIGHT_MM-20, fill=False, **LINE_STYLES["thin"])
        self.ax.add_patch(inner)

    def save(self, output_path: str):
        self.fig.savefig(output_path, dpi=DPI, bbox_inches="tight", facecolor=CANVAS_BG_COLOR)
        plt.close(self.fig)

    def render(self, component: ParsedComponent, output_path: str = "drawing.png"):
        if not self.fig:
            self.setup_canvas()
        self.render_border_and_zones()
        self.render_geometry(self.layout["front_view"])
        self.render_geometry(self.layout["section_view"])
        self.render_annotations(self.annotations)
        self.render_title_block(component)
        self.save(output_path)
