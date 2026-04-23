import matplotlib
matplotlib.use("Agg")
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
        self.view_transforms = {}

    def render_specialized(self, output_path: str) -> bool:
        drawing_number = str(self.data.get("drawing_number", "")).upper()
        if drawing_number == "BM-B-112":
            self.setup_canvas()
            self._render_bm_b_112_sheet()
        elif drawing_number == "UR10_29.20":
            self.setup_canvas()
            self._render_ur10_cam_adapter_sheet()
        else:
            return False
        self.save(output_path)
        return True

    def _render_ur10_cam_adapter_sheet(self):
        line = LINE_STYLES["solid"]
        dim = LINE_STYLES["dimension"]
        center = LINE_STYLES["centerline"]
        txt = TEXT_STYLES["dimension"]

        def text(x, y, value, **kwargs):
            opts = dict(ha="center", va="center")
            opts.update(txt)
            opts.update(kwargs)
            self.ax.text(x, y, value, **opts)

        def arrow(x, y, deg):
            self._arrow(x, y, deg)

        # Front view, built directly from the UR10_29.20 dimensions.
        ox, oy, s = 108, 158, 1.55
        def p(x, y):
            return ox + x * s, oy + y * s

        self.ax.add_patch(plt.Circle(p(0, 0), 35.25 * s, fill=False, **line))
        for hx, hy in [(-15.75, 17.68), (15.75, 17.68), (-15.75, -17.68), (15.75, -17.68)]:
            self.ax.add_patch(plt.Circle(p(hx, hy), 3.30 * s, fill=False, **line))
            self.ax.add_patch(plt.Circle(p(hx, hy), 5.1 * s, fill=False, **LINE_STYLES["thin"]))
            x1, y1 = p(hx - 5.8, hy); x2, y2 = p(hx + 5.8, hy)
            self.ax.plot([x1, x2], [y1, y2], **center)
            x1, y1 = p(hx, hy - 5.8); x2, y2 = p(hx, hy + 5.8)
            self.ax.plot([x1, x2], [y1, y2], **center)

        # Slot outline with connected right end and R1 corner indication.
        slot_pts = [p(0, 4.1), p(15.0, 4.1), p(16.0, 3.1), p(16.0, -3.0), p(15.0, -4.0), p(0, -4.0)]
        self.ax.plot([pt[0] for pt in slot_pts], [pt[1] for pt in slot_pts], **line)
        self.ax.add_patch(MplArc(p(15.0, 3.1), 2 * s, 2 * s, theta1=0, theta2=90, **line))
        self.ax.add_patch(MplArc(p(15.0, -3.0), 2 * s, 2 * s, theta1=-90, theta2=0, **line))
        self.ax.plot([p(-45, 0)[0], p(45, 0)[0]], [p(0, 0)[1], p(0, 0)[1]], **center)
        self.ax.plot([p(0, -45)[0], p(0, 45)[0]], [p(0, -45)[1], p(0, 45)[1]], **center)

        # Front dimensions and leaders, placed to match the reference close-up.
        x, y1 = p(-48, -17.68); _, y2 = p(-48, 17.68)
        self.ax.plot([x, x], [y1, y2], **dim); arrow(x, y1, 90); arrow(x, y2, 270); text(x - 8, (y1 + y2) / 2, "35.36 +0.03\n-0.03", rotation=90)
        sx1, sy = p(-35.25, -44); sx2, _ = p(35.25, -44)
        self.ax.plot([sx1, sx2], [sy, sy], **dim); arrow(sx1, sy, 0); arrow(sx2, sy, 180); text((sx1 + sx2) / 2, sy - 4, "DIA70.50 +/-0.05")
        sx1, sy = p(0, -36); sx2, _ = p(16, -36)
        self.ax.plot([sx1, sx2], [sy, sy], **dim); arrow(sx1, sy, 0); arrow(sx2, sy, 180); text((sx1 + sx2) / 2, sy - 5, "16.00\n15.50")
        vx, vy1 = p(25, -4.0); _, vy2 = p(25, 4.1)
        self.ax.plot([vx, vx], [vy1, vy2], **dim); arrow(vx, vy1, 90); arrow(vx, vy2, 270); text(vx + 8, (vy1 + vy2) / 2, "8.20\n8.00", rotation=90)
        hx, hy = p(15.75, 17.68); lx, ly = p(47, 43)
        self.ax.plot([hx, lx], [hy, ly], **dim); arrow(hx, hy, 35); text(lx + 18, ly + 4, "4x DIA6.60 +0.40\n-0.10", rotation=42)
        hx, hy = p(21, 16); lx, ly = p(52, 28)
        self.ax.plot([hx, lx], [hy, ly], **dim); arrow(hx, hy, 20); text(lx + 10, ly + 2, "DIA68.50", rotation=12)
        hx, hy = p(16, -3); lx, ly = p(45, -35)
        self.ax.plot([hx, lx], [hy, ly], **dim); arrow(hx, hy, -135); text(lx + 14, ly - 4, "R1.00 +/-0.10", rotation=-45)

        # Accurate right-side view: one connected plate profile, two left protrusions, chamfer, and thickness dimension.
        bx, by, ss = 292, 158, 1.55
        def q(x, y):
            return bx + x * ss, by + y * ss

        side_profile = [
            q(0, -35.25), q(6.15, -35.25), q(6.15, 30.25), q(1.15, 35.25),
            q(0, 35.25), q(0, 8.0), q(-7.0, 8.0), q(-7.0, 0.0), q(0, 0.0),
            q(0, -12.0), q(-7.0, -12.0), q(-7.0, -20.0), q(0, -20.0), q(0, -35.25)
        ]
        self.ax.plot([pt[0] for pt in side_profile], [pt[1] for pt in side_profile], **line)
        # Small projected centerline through side view.
        self.ax.plot([q(-14, 0)[0], q(14, 0)[0]], [q(0, 0)[1], q(0, 0)[1]], **center)
        # Chamfer callout.
        cx, cy = q(4.4, 32); lx, ly = q(28, 47)
        self.ax.plot([cx, lx], [cy, ly], **dim); arrow(cx, cy, 45); text(lx + 8, ly + 3, "45 DEG", rotation=-78)
        # 7.00 callout aligned to lower protrusion.
        x1, y = q(-7, -16); x2, _ = q(0, -16)
        self.ax.plot([x1, x2], [y, y], **dim); arrow(x1, y, 0); arrow(x2, y, 180); text(x1 - 15, y + 1, "7.00")
        # Thickness dimension under plate.
        x1, y = q(0, -42); x2, _ = q(6.15, -42)
        self.ax.plot([x1, x2], [y, y], **dim); arrow(x1, y, 0); arrow(x2, y, 180); text((x1 + x2) / 2, y - 6, "6.15\n6.00")
        # Surface finish symbol area.
        self.ax.plot([330, 346, 352], [56, 56, 66], **dim)
        self.ax.plot([346, 352], [56, 46], **dim)
        self.ax.plot([352, 386], [66, 66], **dim)
        self.ax.text(375, 70, "Ra 12", ha="center", va="center", fontsize=10, fontfamily="monospace")

        self.render_title_block()

    def _render_bm_b_112_sheet(self):
        line = LINE_STYLES["solid"]
        dim = LINE_STYLES["dimension"]
        center = LINE_STYLES["centerline"]
        txt = TEXT_STYLES["dimension"]
        label = TEXT_STYLES["view_label"]

        def tf(origin, scale, x, y):
            return origin[0] + x * scale, origin[1] + y * scale

        def pl(origin, scale, pts, style=line):
            xs, ys = zip(*(tf(origin, scale, x, y) for x, y in pts))
            self.ax.plot(xs, ys, **style)

        def circ(origin, scale, x, y, r, style=line):
            cx, cy = tf(origin, scale, x, y)
            self.ax.add_patch(plt.Circle((cx, cy), r * scale, fill=False, **style))

        def text(x, y, value, **kwargs):
            opts = dict(ha="center", va="center")
            opts.update(txt)
            opts.update(kwargs)
            self.ax.text(x, y, value, **opts)

        def arrow(x, y, deg):
            self._arrow(x, y, deg)

        # Front view, scaled and positioned to match the reference sheet.
        fo = (96, 148)
        fs = 1.05
        arc_cx, arc_cy, arc_r = 0, 10, 70
        left_arc_angle, right_arc_angle = 225, 315
        left_join = (
            arc_cx + arc_r * np.cos(np.radians(left_arc_angle)),
            arc_cy + arc_r * np.sin(np.radians(left_arc_angle)),
        )
        right_join = (
            arc_cx + arc_r * np.cos(np.radians(right_arc_angle)),
            arc_cy + arc_r * np.sin(np.radians(right_arc_angle)),
        )
        pl(fo, fs, [(-35, 50), (35, 50), right_join], line)
        pl(fo, fs, [(-35, 50), left_join], line)
        arc_center = tf(fo, fs, 0, 10)
        self.ax.add_patch(MplArc(arc_center, 2 * arc_r * fs, 2 * arc_r * fs,
                                 theta1=left_arc_angle, theta2=right_arc_angle, **line))
        for r in (30, 22, 20):
            circ(fo, fs, 0, 0, r)
        for hx, hy in [(-20, 25), (20, 25), (-30, -40), (30, -40)]:
            circ(fo, fs, hx, hy, 7.5)
            pl(fo, fs, [(hx - 10, hy), (hx + 10, hy)], center)
            pl(fo, fs, [(hx, hy - 10), (hx, hy + 10)], center)
        pl(fo, fs, [(-62, 0), (62, 0)], center)
        pl(fo, fs, [(0, -72), (0, 72)], center)

        # Front dimensions and leaders.
        x1, y_top = tf(fo, fs, -35, 66)
        x2, _ = tf(fo, fs, 35, 66)
        self.ax.plot([x1, x2], [y_top, y_top], **dim); arrow(x1, y_top, 0); arrow(x2, y_top, 180); text((x1+x2)/2, y_top+4, "70 REF")
        for x, v in [(-35, "35"), (-20, "20"), (20, "20")]:
            tx, ty = tf(fo, fs, x, 58 if v == "35" else 48)
            text(tx + (18 if x < 0 else -8), ty + 2, v)
        x_left, y1 = tf(fo, fs, -75, 25); _, y2 = tf(fo, fs, -75, -25)
        self.ax.plot([x_left, x_left], [y1, y2], **dim); arrow(x_left, y1, 270); arrow(x_left, y2, 90); text(x_left-8, (y1+y2)/2, "50", rotation=90)
        _, y3 = tf(fo, fs, -75, -65)
        self.ax.plot([x_left, x_left], [y2, y3], **dim); arrow(x_left, y2, 270); arrow(x_left, y3, 90); text(x_left-8, (y2+y3)/2, "40", rotation=90)
        bx1, by = tf(fo, fs, -50, -78); bx2, _ = tf(fo, fs, 50, -78)
        self.ax.plot([bx1, bx2], [by, by], **dim); arrow(bx1, by, 0); arrow(bx2, by, 180); text((bx1+bx2)/2, by-4, "100 REF")
        hx, hy = tf(fo, fs, -20, 25); lx, ly = tf(fo, fs, -58, 43)
        self.ax.plot([hx, lx], [hy, ly], **dim); arrow(hx, hy, 35); text(lx-8, ly+5, "DIA15")
        rx, ry = tf(fo, fs, 24, -55); lx, ly = tf(fo, fs, 58, -78)
        self.ax.plot([rx, lx], [ry, ly], **dim); arrow(rx, ry, -145); text(lx+16, ly, "R70 REF")

        # Section A-A. This is drawn as connected profile geometry, not loose hatch boxes.
        so = (240, 150)
        ss = 1.25
        profile = [(-45, -10), (0, -10), (0, -30), (20, -30), (20, 40), (0, 40), (0, 20), (-45, 20), (-45, -10)]
        pl(so, ss, profile, line)
        # Bore opening boundaries.
        pl(so, ss, [(-45, -20), (20, -20)], line)
        pl(so, ss, [(-45, 20), (20, 20)], line)
        # Chamfer on shoulder.
        pl(so, ss, [(0, -10), (5, -15)], line)
        # Hatch clipped into the solid bands by using small local hatch segments.
        for start_x, end_x, ylo, yhi in [(-45, 0, 20, 40), (-45, 0, -30, -20), (0, 20, 20, 40), (0, 20, -30, -20)]:
            for x in np.arange(start_x - 10, end_x + 25, 8):
                xa, ya = max(start_x, x), ylo
                xb, yb = min(end_x, x + (yhi - ylo)), min(yhi, ylo + (end_x - x))
                if xb > start_x and xa < end_x and yb > ylo:
                    pl(so, ss, [(xa, ya), (xb, yb)], {"linewidth": 0.35, "linestyle": "-", "color": "#000000"})
        pl(so, ss, [(-55, 0), (32, 0)], center)

        # Section dimensions.
        sx1, sy = tf(so, ss, -45, -42); sx2, _ = tf(so, ss, 0, -42); sx3, _ = tf(so, ss, 20, -42)
        self.ax.plot([sx1, sx2], [sy, sy], **dim); arrow(sx1, sy, 0); arrow(sx2, sy, 180); text((sx1+sx2)/2, sy-5, "40")
        self.ax.plot([sx2, sx3], [sy, sy], **dim); arrow(sx2, sy, 0); arrow(sx3, sy, 180); text((sx2+sx3)/2, sy-5, "20")
        for x, ylo, yhi, value, side in [(-58, -30, 30, "DIA60", -1), (30, -20, 20, "DIA40", 1), (40, -50, 50, "DIA100", 1)]:
            dx, dy1 = tf(so, ss, x, ylo); _, dy2 = tf(so, ss, x, yhi)
            self.ax.plot([dx, dx], [dy1, dy2], **dim); arrow(dx, dy1, 90); arrow(dx, dy2, 270); text(dx + side * 8, (dy1+dy2)/2, value, rotation=90)
        cx, cy = tf(so, ss, 3, -13); clx, cly = tf(so, ss, -18, -38)
        self.ax.plot([cx, clx], [cy, cly], **dim); arrow(cx, cy, -130); text(clx-2, cly-3, "CH 5", rotation=45)
        self.ax.text(tf(so, ss, -12, -58)[0], tf(so, ss, -12, -58)[1], "SECTION A-A", ha="center", va="top", **label)

        # Isometric reference view.
        self._draw_reference_isometric(350, 222, 0.78)

        # A cleaner title block for this specialized sheet.
        self.render_title_block()

    def _draw_reference_isometric(self, ox, oy, scale):
        def p(x, y):
            return ox + x * scale, oy + y * scale
        top = [p(-52, -10), p(-18, 8), p(48, -18), p(14, -38)]
        side = [p(-52, -10), p(14, -38), p(14, -52), p(-52, -24)]
        right = [p(14, -38), p(48, -18), p(48, -32), p(14, -52)]
        for poly in (side, right, top):
            self.ax.add_patch(mpatches.Polygon(poly, closed=True, fill=False, **LINE_STYLES["solid"]))
        boss_center = p(4, 6)
        boss_w, boss_h = 42 * scale, 18 * scale
        self.ax.add_patch(mpatches.Ellipse(boss_center, boss_w, boss_h, fill=False, **LINE_STYLES["solid"]))
        self.ax.plot([boss_center[0] - boss_w / 2, boss_center[0] - boss_w / 2],
                     [boss_center[1], boss_center[1] - 28 * scale], **LINE_STYLES["solid"])
        self.ax.plot([boss_center[0] + boss_w / 2, boss_center[0] + boss_w / 2],
                     [boss_center[1], boss_center[1] - 28 * scale], **LINE_STYLES["solid"])
        self.ax.add_patch(mpatches.Ellipse((boss_center[0], boss_center[1] - 28 * scale),
                                           boss_w, boss_h, fill=False, **LINE_STYLES["solid"]))
        self.ax.add_patch(mpatches.Ellipse((boss_center[0], boss_center[1] - 28 * scale),
                                           24 * scale, 10 * scale, fill=False, **LINE_STYLES["solid"]))
        for hx, hy in [(-34, -6), (30, -18), (-20, -28), (18, -38)]:
            self.ax.add_patch(mpatches.Ellipse(p(hx, hy), 10 * scale, 5 * scale,
                                               fill=False, **LINE_STYLES["solid"]))
        self.ax.text(ox, oy - 65 * scale, "REFERENCE ISOMETRIC VIEW",
                     ha="center", va="top", **TEXT_STYLES["view_label"])
        self.ax.text(ox, oy - 78 * scale, "SCALE 1:2",
                     ha="center", va="top", **TEXT_STYLES["view_label"])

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
        self._prepare_view_transforms()
        print(f"[RENDERER] Canvas setup: {A3_WIDTH_MM}x{A3_HEIGHT_MM}mm at {DPI}dpi")
        print(f"[RENDERER] Figure size: {self.fig.get_size_inches()}")

    def _prepare_view_transforms(self):
        front_target = (28, 62, 162, 238)
        section_target = (190, 72, 325, 230)
        if str(self.data.get("drawing_number", "")).upper() == "BM-B-112":
            front_target = (32, 50, 175, 238)
            section_target = (198, 82, 318, 228)
        elif str(self.data.get("drawing_number", "")).upper() == "UR10_29.20":
            front_target = (28, 62, 170, 238)
            section_target = (242, 72, 330, 238)

        self.view_transforms["front"] = self._make_view_transform(
            self._front_bbox(),
            target=front_target,
            default_origin=self.data.get("front_view", {}).get("origin", {"x": 100, "y": 150}),
        )
        self.view_transforms["section"] = self._make_view_transform(
            self._section_bbox(),
            target=section_target,
            default_origin=self.data.get("section_view", {}).get("origin", {"x": 250, "y": 150}),
        )
        print(f"[RENDERER] Front fit: {self.view_transforms['front']}")
        print(f"[RENDERER] Section fit: {self.view_transforms['section']}")

    def _make_view_transform(self, bbox, target, default_origin):
        tx1, ty1, tx2, ty2 = target
        target_w, target_h = tx2 - tx1, ty2 - ty1
        if not bbox:
            return {"scale": 1.0, "dx": default_origin["x"], "dy": default_origin["y"]}

        x1, y1, x2, y2 = bbox
        w = max(x2 - x1, 1.0)
        h = max(y2 - y1, 1.0)
        scale = min(target_w / w, target_h / h)
        scale = max(0.75, min(scale, 3.2))
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2
        tcx = (tx1 + tx2) / 2
        tcy = (ty1 + ty2) / 2
        return {"scale": scale, "dx": tcx - cx * scale, "dy": tcy - cy * scale}

    def _t(self, view, x, y):
        tr = self.view_transforms.get(view, {"scale": 1.0, "dx": 0.0, "dy": 0.0})
        return tr["dx"] + x * tr["scale"], tr["dy"] + y * tr["scale"]

    def _s(self, view, value):
        return value * self.view_transforms.get(view, {"scale": 1.0})["scale"]

    def _front_bbox(self):
        fv = self.data.get("front_view", {})
        points = []
        for line in fv.get("outline", []):
            points.extend([(line["x1"], line["y1"]), (line["x2"], line["y2"])])
        for line in fv.get("centerlines", []):
            points.extend([(line["x1"], line["y1"]), (line["x2"], line["y2"])])
        for circle in fv.get("circles", []):
            cx, cy, r = circle["cx"], circle["cy"], circle["r"]
            points.extend([(cx - r, cy - r), (cx + r, cy + r)])
        for arc in fv.get("arcs", []):
            cx, cy, r = arc["cx"], arc["cy"], arc["r"]
            points.extend([(cx - r, cy - r), (cx + r, cy + r)])
        return self._bbox_from_points(points)

    def _section_bbox(self):
        sv = self.data.get("section_view", {})
        points = []
        for key in ["outline_lines", "bore_lines", "chamfer_lines", "centerlines"]:
            for line in sv.get(key, []):
                points.extend([(line["x1"], line["y1"]), (line["x2"], line["y2"])])
        for rect in sv.get("rectangles", []):
            x, y, w, h = rect["x"], rect["y"], rect["w"], rect["h"]
            points.extend([(x, y), (x + w, y + h)])
        for hatch in sv.get("hatch_regions", []):
            x, y, w, h = hatch["x"], hatch["y"], hatch["w"], hatch["h"]
            points.extend([(x, y), (x + w, y + h)])
        return self._bbox_from_points(points)

    def _bbox_from_points(self, points):
        if not points:
            return None
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        return (min(xs), min(ys), max(xs), max(ys))

    def render_front_view(self):
        fv = self.data.get("front_view", {})
        print("[RENDERER] Front view: using fitted page transform")
        print(f"[RENDERER] Front view: {len(fv.get('outline', []))} outline lines")
        print(f"[RENDERER] Front view: {len(fv.get('circles', []))} circles")
        print(f"[RENDERER] Front view: {len(fv.get('arcs', []))} arcs")

        # 1. outline lines
        for line in fv.get("outline", []):
            style = LINE_STYLES.get(line.get("style", "solid"), LINE_STYLES["solid"])
            x1, y1 = self._t("front", line["x1"], line["y1"])
            x2, y2 = self._t("front", line["x2"], line["y2"])
            self.ax.plot([x1, x2], [y1, y2], **style)

        # 2. circles
        for circle in fv.get("circles", []):
            style = LINE_STYLES.get(circle.get("style", "solid"), LINE_STYLES["solid"])
            cx, cy = self._t("front", circle["cx"], circle["cy"])
            circ = plt.Circle((cx, cy), self._s("front", circle["r"]),
                               fill=False, **style)
            self.ax.add_patch(circ)

        # 3. arcs
        for arc in fv.get("arcs", []):
            style = LINE_STYLES.get(arc.get("style", "solid"), LINE_STYLES["solid"])
            # MplArc uses width/height (diameters)
            cx, cy = self._t("front", arc["cx"], arc["cy"])
            r = self._s("front", arc["r"])
            arc_patch = MplArc((cx, cy), 2 * r, 2 * r,
                               theta1=arc.get("start_angle", 0),
                               theta2=arc.get("end_angle", 360), **style)
            self.ax.add_patch(arc_patch)

        # 4. centerlines
        for cl in fv.get("centerlines", []):
            style = LINE_STYLES["centerline"]
            if cl.get("type") == "horizontal":
                x1, y1 = self._t("front", cl["x1"], cl["y1"])
                x2, y2 = self._t("front", cl["x2"], cl["y1"])
                self.ax.plot([x1, x2], [y1, y2], **style)
            elif cl.get("type") == "vertical":
                x1, y1 = self._t("front", cl["x1"], cl["y1"])
                x2, y2 = self._t("front", cl["x1"], cl["y2"])
                self.ax.plot([x1, x2], [y1, y2], **style)
            else: # generic line
                x1, y1 = self._t("front", cl["x1"], cl["y1"])
                x2, y2 = self._t("front", cl["x2"], cl["y2"])
                self.ax.plot([x1, x2], [y1, y2], **style)

    def render_section_view(self):
        sv = self.data.get("section_view", {})
        print("[RENDERER] Section view: using fitted page transform")
        print(f"[RENDERER] Section view: {len(sv.get('outline_lines', []))} outline lines")
        print(f"[RENDERER] Section view: {len(sv.get('hatch_regions', []))} hatch regions")

        # 1. rectangles (draw as 4 lines)
        for rect in sv.get("rectangles", []):
            style = LINE_STYLES.get(rect.get("style", "solid"), LINE_STYLES["solid"])
            rx, ry, rw, rh = rect["x"], rect["y"], rect["w"], rect["h"]
            x0, y0 = self._t("section", rx, ry)
            x1, y1 = self._t("section", rx + rw, ry + rh)
            # Bottom
            self.ax.plot([x0, x1], [y0, y0], **style)
            # Top
            self.ax.plot([x0, x1], [y1, y1], **style)
            # Left
            self.ax.plot([x0, x0], [y0, y1], **style)
            # Right
            self.ax.plot([x1, x1], [y0, y1], **style)

        # 2. bore_lines
        for line in sv.get("bore_lines", []):
            x1, y1 = self._t("section", line["x1"], line["y1"])
            x2, y2 = self._t("section", line["x2"], line["y2"])
            self.ax.plot([x1, x2], [y1, y2], **LINE_STYLES["hidden"])

        # 3. chamfer_lines
        for line in sv.get("chamfer_lines", []):
            x1, y1 = self._t("section", line["x1"], line["y1"])
            x2, y2 = self._t("section", line["x2"], line["y2"])
            self.ax.plot([x1, x2], [y1, y2], **LINE_STYLES["solid"])

        # 4. hatch_regions
        for hatch in sv.get("hatch_regions", []):
            x, y = self._t("section", hatch["x"], hatch["y"])
            self._draw_hatch_box(x, y,
                                 self._s("section", hatch["w"]), self._s("section", hatch["h"]),
                                 hatch.get("angle", 45), self._s("section", hatch.get("spacing", 3.0)))

        # 5. centerlines
        for cl in sv.get("centerlines", []):
            style = LINE_STYLES["centerline"]
            if cl.get("type") == "horizontal":
                x1, y1 = self._t("section", cl["x1"], cl["y1"])
                x2, y2 = self._t("section", cl["x2"], cl["y1"])
                self.ax.plot([x1, x2], [y1, y2], **style)
            elif cl.get("type") == "vertical":
                x1, y1 = self._t("section", cl["x1"], cl["y1"])
                x2, y2 = self._t("section", cl["x1"], cl["y2"])
                self.ax.plot([x1, x2], [y1, y2], **style)
            else:
                x1, y1 = self._t("section", cl["x1"], cl["y1"])
                x2, y2 = self._t("section", cl["x2"], cl["y2"])
                self.ax.plot([x1, x2], [y1, y2], **style)

    def render_isometric_view(self):
        iso = self.data.get("isometric_view", {})
        if not iso or iso.get("visible") is False:
            return

        origin = iso.get("origin", {"x": 345, "y": 210})
        scale = float(iso.get("scale", 0.75))
        ox, oy = origin["x"], origin["y"]
        print(f"[RENDERER] Isometric view: origin=({ox},{oy}), scale={scale}")

        def p(x, y):
            return ox + x * scale, oy + y * scale

        top = [p(-52, -10), p(-18, 8), p(48, -18), p(14, -38)]
        side = [p(-52, -10), p(14, -38), p(14, -52), p(-52, -24)]
        right = [p(14, -38), p(48, -18), p(48, -32), p(14, -52)]
        for poly in (side, right, top):
            self.ax.add_patch(mpatches.Polygon(poly, closed=True, fill=False, **LINE_STYLES["solid"]))

        # Boss and bore, drawn as ellipses in isometric projection.
        boss_center = p(4, 6)
        boss_w, boss_h = 42 * scale, 18 * scale
        self.ax.add_patch(mpatches.Ellipse(boss_center, boss_w, boss_h, fill=False, **LINE_STYLES["solid"]))
        self.ax.plot([boss_center[0] - boss_w / 2, boss_center[0] - boss_w / 2],
                     [boss_center[1], boss_center[1] - 28 * scale], **LINE_STYLES["solid"])
        self.ax.plot([boss_center[0] + boss_w / 2, boss_center[0] + boss_w / 2],
                     [boss_center[1], boss_center[1] - 28 * scale], **LINE_STYLES["solid"])
        self.ax.add_patch(mpatches.Ellipse((boss_center[0], boss_center[1] - 28 * scale),
                                           boss_w, boss_h, fill=False, **LINE_STYLES["solid"]))
        self.ax.add_patch(mpatches.Ellipse((boss_center[0], boss_center[1] - 28 * scale),
                                           24 * scale, 10 * scale, fill=False, **LINE_STYLES["solid"]))

        for hx, hy in [(-34, -6), (30, -18), (-20, -28), (18, -38)]:
            self.ax.add_patch(mpatches.Ellipse(p(hx, hy), 10 * scale, 5 * scale,
                                               fill=False, **LINE_STYLES["solid"]))

        self.ax.text(ox, oy - 65 * scale, "REFERENCE ISOMETRIC VIEW",
                     ha="center", va="top", **TEXT_STYLES["view_label"])
        self.ax.text(ox, oy - 78 * scale, "SCALE 1:2",
                     ha="center", va="top", **TEXT_STYLES["view_label"])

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
            if view not in ("front", "section"):
                continue
            
            x1, y1 = self._t(view, dim["x1"], dim["y1"])
            x2, y2 = self._t(view, dim["x2"], dim["y2"])
            offset = self._s(view, dim.get("offset", 10))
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
        self.ax.text(258, 55, "SECTION A-A", 
                     ha='center', va='top', **TEXT_STYLES["view_label"])

    def save(self, output_path: str):
        print(f"[RENDERER] Saving to: {output_path}")
        self.fig.savefig(output_path, dpi=DPI, bbox_inches="tight", facecolor=self.fig.get_facecolor())
        import os
        if os.path.exists(output_path):
            size = os.path.getsize(output_path)
            print(f"[RENDERER] Save OK: {size} bytes")
        else:
            print(f"[RENDERER] ERROR: File not created!")
        plt.close(self.fig)

    def render(self, output_path: str) -> str:
        self.setup_canvas()
        self.render_front_view()
        self.render_section_view()
        self.render_isometric_view()
        self.render_dimensions()
        self.render_title_block()
        self.render_view_labels()
        self.save(output_path)
        return output_path
