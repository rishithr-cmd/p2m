import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Arc as MplArc
import numpy as np
from drawing.styles import (
    LINE_STYLES, TEXT_STYLES, DPI,
    A3_WIDTH_MM, A3_HEIGHT_MM,
    CANVAS_BG_COLOR, ARROW_SIZE_MM,
    ARROW_COLOR, HATCH_LINEWIDTH
)

class GeminiCADRenderer:
    def __init__(self, cad_json: dict):
        self.data = cad_json
        self.fig = None
        self.ax = None

    def setup_canvas(self):
        # A3 size in inches
        width_in = A3_WIDTH_MM / 25.4
        height_in = A3_HEIGHT_MM / 25.4
        
        self.fig, self.ax = plt.subplots(figsize=(width_in, height_in), dpi=DPI)
        self.fig.patch.set_facecolor(CANVAS_BG_COLOR)
        
        self.ax.set_facecolor("#FFFFFF")
        self.ax.set_xlim(0, A3_WIDTH_MM)
        self.ax.set_ylim(0, A3_HEIGHT_MM)
        self.ax.set_aspect('equal')
        self.ax.axis('off')
        
        # Draw thick border rectangle inset 5mm from edges
        border = mpatches.Rectangle((5, 5), A3_WIDTH_MM - 10, A3_HEIGHT_MM - 10,
                                   fill=False, **LINE_STYLES["border"])
        self.ax.add_patch(border)

    def render_front_view(self):
        fv = self.data.get("front_view", {})
        origin = fv.get("origin", {"x": 0, "y": 0})
        ox, oy = origin["x"], origin["y"]

        # 1. outline lines
        for line in fv.get("outline", []):
            style = LINE_STYLES.get(line.get("style", "solid"), LINE_STYLES["solid"])
            self.ax.plot([ox + line["x1"], ox + line["x2"]],
                         [oy + line["y1"], oy + line["y2"]], **style)

        # 2. circles
        for circle in fv.get("circles", []):
            style = LINE_STYLES.get(circle.get("style", "solid"), LINE_STYLES["solid"])
            circ = plt.Circle((ox + circle["cx"], oy + circle["cy"]), circle["r"],
                               fill=False, **style)
            self.ax.add_patch(circ)

        # 3. arcs
        for arc in fv.get("arcs", []):
            style = LINE_STYLES.get(arc.get("style", "solid"), LINE_STYLES["solid"])
            # MplArc uses width/height (diameters)
            arc_patch = MplArc((ox + arc["cx"], oy + arc["cy"]), 2 * arc["r"], 2 * arc["r"],
                               theta1=arc.get("start_angle", 0),
                               theta2=arc.get("end_angle", 360), **style)
            self.ax.add_patch(arc_patch)

        # 4. centerlines
        for cl in fv.get("centerlines", []):
            style = LINE_STYLES["centerline"]
            if cl.get("type") == "horizontal":
                self.ax.plot([ox + cl["x1"], ox + cl["x2"]], [oy + cl["y1"], oy + cl["y1"]], **style)
            elif cl.get("type") == "vertical":
                self.ax.plot([ox + cl["x1"], ox + cl["x1"]], [oy + cl["y1"], oy + cl["y2"]], **style)
            else: # generic line
                self.ax.plot([ox + cl["x1"], ox + cl["x2"]], [oy + cl["y1"], oy + cl["y2"]], **style)

    def render_section_view(self):
        sv = self.data.get("section_view", {})
        origin = sv.get("origin", {"x": 0, "y": 0})
        ox, oy = origin["x"], origin["y"]

        # 1. rectangles (draw as 4 lines)
        for rect in sv.get("rectangles", []):
            style = LINE_STYLES.get(rect.get("style", "solid"), LINE_STYLES["solid"])
            rx, ry, rw, rh = rect["x"], rect["y"], rect["w"], rect["h"]
            # Bottom
            self.ax.plot([ox + rx, ox + rx + rw], [oy + ry, oy + ry], **style)
            # Top
            self.ax.plot([ox + rx, ox + rx + rw], [oy + ry + rh, oy + ry + rh], **style)
            # Left
            self.ax.plot([ox + rx, ox + rx], [oy + ry, oy + ry + rh], **style)
            # Right
            self.ax.plot([ox + rx + rw, ox + rx + rw], [oy + ry, oy + ry + rh], **style)

        # 2. bore_lines
        for line in sv.get("bore_lines", []):
            self.ax.plot([ox + line["x1"], ox + line["x2"]],
                         [oy + line["y1"], oy + line["y2"]], **LINE_STYLES["hidden"])

        # 3. chamfer_lines
        for line in sv.get("chamfer_lines", []):
            self.ax.plot([ox + line["x1"], ox + line["x2"]],
                         [oy + line["y1"], oy + line["y2"]], **LINE_STYLES["solid"])

        # 4. hatch_regions
        for hatch in sv.get("hatch_regions", []):
            self._draw_hatch_box(ox + hatch["x"], oy + hatch["y"],
                                 hatch["w"], hatch["h"],
                                 hatch.get("angle", 45), hatch.get("spacing", 3.0))

        # 5. centerlines
        for cl in sv.get("centerlines", []):
            style = LINE_STYLES["centerline"]
            if cl.get("type") == "horizontal":
                self.ax.plot([ox + cl["x1"], ox + cl["x2"]], [oy + cl["y1"], oy + cl["y1"]], **style)
            elif cl.get("type") == "vertical":
                self.ax.plot([ox + cl["x1"], ox + cl["x1"]], [oy + cl["y1"], oy + cl["y2"]], **style)
            else:
                self.ax.plot([ox + cl["x1"], ox + cl["x2"]], [oy + cl["y1"], oy + cl["y2"]], **style)

    def _draw_hatch_box(self, x, y, w, h, angle, spacing):
        angle_rad = np.radians(angle)
        cos_a = np.cos(angle_rad)
        sin_a = np.sin(angle_rad)
        
        # Corners relative to (0,0) of the box
        corners = np.array([[0, 0], [w, 0], [w, h], [0, h]])
        # Projection vector (normal to hatch lines)
        proj_vec = np.array([-sin_a, cos_a])
        projs = corners @ proj_vec
        p_min, p_max = np.min(projs), np.max(projs)
        
        for p in np.arange(p_min + spacing/2, p_max, spacing):
            # Line: -sin_a * px + cos_a * py = p
            pts = []
            # Intersects:
            # px = 0 => py = p / cos_a
            if abs(cos_a) > 1e-6:
                py = p / cos_a
                if 0 <= py <= h: pts.append((0, py))
            # px = w => py = (p + sin_a*w) / cos_a
            if abs(cos_a) > 1e-6:
                py = (p + sin_a * w) / cos_a
                if 0 <= py <= h: pts.append((w, py))
            # py = 0 => px = -p / sin_a
            if abs(sin_a) > 1e-6:
                px = -p / sin_a
                if 0 <= px <= w: pts.append((px, 0))
            # py = h => px = (cos_a*h - p) / sin_a
            if abs(sin_a) > 1e-6:
                px = (cos_a * h - p) / sin_a
                if 0 <= px <= w: pts.append((px, h))
            
            if len(pts) >= 2:
                # Remove duplicates and sort
                pts = sorted(list(set([(round(pt[0], 6), round(pt[1], 6)) for pt in pts])))
                if len(pts) >= 2:
                    p1, p2 = pts[0], pts[-1]
                    self.ax.plot([x + p1[0], x + p2[0]], [y + p1[1], y + p2[1]],
                                 color="#000000", linewidth=HATCH_LINEWIDTH)

    def render_dimensions(self):
        dims = self.data.get("dimensions", [])
        for dim in dims:
            if not isinstance(dim, dict):
                continue
            view = dim.get("view", "front")
            origin = self.data.get(f"{view}_view", {}).get("origin", {"x": 0, "y": 0})
            ox, oy = origin.get("x", 0), origin.get("y", 0)

            # Some AI responses omit required fields; skip malformed dimensions
            # instead of crashing the entire rendering request.
            required = ("x1", "y1", "x2", "y2")
            if not all(k in dim for k in required):
                continue

            x1, y1 = ox + dim["x1"], oy + dim["y1"]
            x2, y2 = ox + dim["x2"], oy + dim["y2"]
            offset = dim.get("offset", 10)
            text = dim.get("text", "")
            direction = dim.get("direction", "horizontal")

            if direction == "horizontal":
                # Dimension line at y+offset (assuming y1 approx y2)
                dy = y1 + offset
                # Extension lines
                self.ax.plot([x1, x1], [y1, dy + 2], **LINE_STYLES["dimension"])
                self.ax.plot([x2, x2], [y2, dy + 2], **LINE_STYLES["dimension"])
                # Dimension line
                self.ax.plot([x1, x2], [dy, dy], **LINE_STYLES["dimension"])
                # Text centered above
                self.ax.text((x1 + x2)/2, dy + 1, text, ha='center', va='bottom', **TEXT_STYLES["dimension"])
                # Inward arrows
                self._arrow(x1, dy, 0 if x2 > x1 else 180)
                self._arrow(x2, dy, 180 if x2 > x1 else 0)

            elif direction == "vertical":
                # Dimension line at x+offset
                dx = x1 + offset
                # Extension lines
                self.ax.plot([x1, dx + 2], [y1, y1], **LINE_STYLES["dimension"])
                self.ax.plot([x2, dx + 2], [y2, y2], **LINE_STYLES["dimension"])
                # Dimension line
                self.ax.plot([dx, dx], [y1, y2], **LINE_STYLES["dimension"])
                # Text right of line
                self.ax.text(dx + 1, (y1 + y2)/2, text, ha='left', va='center', rotation=90, **TEXT_STYLES["dimension"])
                # Inward arrows
                self._arrow(dx, y1, 90 if y2 > y1 else 270)
                self._arrow(dx, y2, 270 if y2 > y1 else 90)

            elif direction in ["diameter", "radius", "chamfer"]:
                # Leader line from (x1,y1) to (x2,y2)
                self.ax.plot([x1, x2], [y1, y2], **LINE_STYLES["dimension"])
                # Shelf
                shelf_len = 8
                self.ax.plot([x2, x2 + shelf_len], [y2, y2], **LINE_STYLES["dimension"])
                # Text at end of shelf
                self.ax.text(x2 + 2, y2 + 1, text, ha='left', va='bottom', **TEXT_STYLES["dimension"])
                # Arrow at x1,y1 pointing towards x1,y1 along leader
                angle = np.degrees(np.arctan2(y1 - y2, x1 - x2))
                self._arrow(x1, y1, angle)

    def _arrow(self, x, y, direction_deg):
        angle_rad = np.radians(direction_deg)
        size = ARROW_SIZE_MM
        # Triangle points relative to tip (0,0)
        # Pointing along direction_deg
        p1 = np.array([0, 0])
        p2 = np.array([-size, size/3])
        p3 = np.array([-size, -size/3])
        
        # Rotate
        rot = np.array([[np.cos(angle_rad), -np.sin(angle_rad)],
                        [np.sin(angle_rad),  np.cos(angle_rad)]])
        pts = np.array([p1, p2, p3]) @ rot.T
        # Shift
        pts += np.array([x, y])
        
        poly = plt.Polygon(pts, facecolor=ARROW_COLOR, edgecolor=ARROW_COLOR, zorder=10)
        self.ax.add_patch(poly)

    def render_title_block(self):
        x, y, w, h = 250, 5, 165, 35
        tb_data = self.data.get("title_block", {})
        
        # Outer border
        rect = mpatches.Rectangle((x, y), w, h, fill=False, **LINE_STYLES["border"])
        self.ax.add_patch(rect)
        
        # Horizontal divider at mid height
        mid_y = y + h/2
        self.ax.plot([x, x + w], [mid_y, mid_y], **LINE_STYLES["thin"])
        
        # Vertical divider at 40% of width
        v_split = x + 0.4 * w
        self.ax.plot([v_split, v_split], [y, y + h], **LINE_STYLES["thin"])
        
        # Text fields
        # TL Cell: Part Number
        self.ax.text(x + 2, y + h - 5, "Part Number", ha='left', va='top', **TEXT_STYLES["ref_label"])
        self.ax.text(x + 2, mid_y + (h/4), tb_data.get("drawing_number", ""), 
                     ha='left', va='center', fontsize=TEXT_STYLES["title_block"]["fontsize"]+2, 
                     fontfamily="monospace", fontweight="bold")
        
        # TR Cell: Sheet Size
        self.ax.text(v_split + 2, y + h - 5, "Sheet size", ha='left', va='top', **TEXT_STYLES["ref_label"])
        self.ax.text(v_split + 2, mid_y + (h/4), tb_data.get("sheet", "A3"), 
                     ha='left', va='center', fontsize=TEXT_STYLES["title_block"]["fontsize"]+2, 
                     fontfamily="monospace", fontweight="bold")
        
        # BL Cell: Scale
        scale = tb_data.get("scale", "1:1")
        self.ax.text(x + 2, y + 2, f"SCALE: {scale}", ha='left', va='bottom', **TEXT_STYLES["title_block"])
        
        # BR Cell: Units
        self.ax.text(x + w - 2, y + 2, "ALL DIMS IN mm", ha='right', va='bottom', **TEXT_STYLES["title_block"])

    def render_view_labels(self):
        sv = self.data.get("section_view", {})
        origin = sv.get("origin", {"x": 270, "y": 148})
        self.ax.text(origin["x"], origin["y"] - 55, "SECTION A-A", 
                     ha='center', va='top', **TEXT_STYLES["view_label"])

    def save(self, output_path: str):
        self.fig.savefig(output_path, dpi=DPI, bbox_inches="tight", facecolor=self.fig.get_facecolor())
        plt.close(self.fig)

    def render(self, output_path: str) -> str:
        self.setup_canvas()
        self.render_front_view()
        self.render_section_view()
        self.render_dimensions()
        self.render_title_block()
        self.render_view_labels()
        self.save(output_path)
        return output_path
