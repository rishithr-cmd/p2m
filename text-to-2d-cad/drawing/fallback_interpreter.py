import math
import re


class _Description:
    def __init__(self, raw_text: str):
        self.raw_text = raw_text
        self.projection_type = "First Angle" if "first angle" in raw_text.lower() else "Third Angle"
        self.drawing_number = _match_first(
            raw_text,
            [
                r"(?:Drawing No\.?|Part No\.?)\s*[:\.]?\s*([A-Z0-9_.\-]+)",
                r"\b(BM-[A-Z0-9\-]+)\b",
                r"\b([A-Z]{2,}\d*[_-][A-Z0-9_.\-]+)\b",
            ],
            "UNKNOWN",
        )
        self.title = _match_first(raw_text, [r"Title\s*[:\.]?\s*(.+?)(?:\n|$)"], "Untitled Component").strip()
        self.scale = _match_first(raw_text, [r"Scale\s*[:\.]?\s*([\d:]+)"], "1:1")
        self.standard = _match_first(raw_text, [r"(ISO\s*2768-[a-zA-Z])"], "ISO 2768-m")
        self.component_type = _component_type(raw_text)


class _Dimension:
    def __init__(self, feature: str, raw_value: str, tolerance: str = "", critical: str = ""):
        self.feature = feature
        self.dimension_raw = raw_value
        match = re.search(r"[\d.]+", raw_value)
        self.value = float(match.group(0)) if match else 0.0
        self.tolerance = tolerance
        self.critical = bool(critical and critical.strip().lower() not in {"-", "n/a", "no"})


class _Parsed:
    def __init__(self, description: _Description, dimensions: list[_Dimension]):
        self.description = description
        self.dimensions = dimensions


def _match_first(text: str, patterns: list[str], default: str) -> str:
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return default


def _component_type(text: str) -> str:
    lowered = text.lower()
    for direct in ["flange", "bracket", "shaft", "plate", "bushing"]:
        if direct in lowered:
            return direct

    scores = {
        "flange": ["flange", "bore", "bolt hole", "pcd", "pitch circle"],
        "bracket": ["bracket", "l-shape", "angle"],
        "shaft": ["shaft", "keyway", "step"],
        "plate": ["plate", "slot", "cutout"],
        "bushing": ["bushing", "bush", "sleeve"],
    }
    best_type = "generic"
    best_score = 0
    for component_type, needles in scores.items():
        score = sum(1 for needle in needles if needle in lowered)
        if score > best_score:
            best_type = component_type
            best_score = score
    return best_type


def _parse_inputs(description: str, measurements: str) -> _Parsed:
    dims = []
    for raw_line in measurements.strip().splitlines():
        parts = [part.strip() for part in raw_line.split("|")]
        if len(parts) >= 2:
            dims.append(_Dimension(
                parts[0],
                parts[1],
                parts[2] if len(parts) > 2 else "",
                parts[3] if len(parts) > 3 else "",
            ))
    return _Parsed(_Description(description), dims)


def _find_dimension(parsed, *needles: str):
    lowered = [needle.lower() for needle in needles]
    for dim in parsed.dimensions:
        feature = dim.feature.lower()
        if any(needle in feature for needle in lowered):
            return dim
    return None


def _value(parsed, default: float, *needles: str) -> float:
    dim = _find_dimension(parsed, *needles)
    if dim and dim.value > 0:
        return dim.value
    return default


def _dimension_text(label: str, value: float, prefix: str = "") -> str:
    if value == int(value):
        rendered = str(int(value))
    else:
        rendered = f"{value:.2f}".rstrip("0").rstrip(".")
    return f"{prefix}{rendered}" if prefix else f"{label} {rendered}"


def _bolt_holes(count: int, pcd: float, hole_dia: float) -> list[dict]:
    holes = []
    radius = pcd / 2
    for index in range(max(count, 0)):
        angle = (2 * math.pi * index) / count
        holes.append({
            "cx": round(math.cos(angle) * radius, 3),
            "cy": round(math.sin(angle) * radius, 3),
            "r": hole_dia / 2,
            "style": "solid",
            "label": f"{count}x DIA{hole_dia:g}",
        })
    return holes


def interpret_with_fallback(description: str, measurements: str, reason: str = "") -> dict:
    """Build a conservative CAD JSON object when Gemini is unavailable."""
    parsed = _parse_inputs(description, measurements)
    desc = parsed.description

    outer_dia = _value(parsed, 100.0, "outer", "outside", "diameter")
    inner_dia = _value(parsed, outer_dia * 0.4, "inner", "bore", "hole")
    thickness = _value(parsed, max(outer_dia * 0.12, 8.0), "thickness", "width")
    bolt_dia = _value(parsed, max(outer_dia * 0.08, 6.0), "bolt hole", "mounting hole")
    default_bolt_count = 4.0 if desc.component_type == "flange" else 0.0
    bolt_count = int(_value(parsed, default_bolt_count, "bolt hole count", "hole count", "bolt count"))
    pcd = _value(parsed, outer_dia * 0.78, "pitch circle", "pcd")

    outer_r = outer_dia / 2
    inner_r = inner_dia / 2
    half_thickness = thickness / 2
    front_circles = [
        {"cx": 0, "cy": 0, "r": outer_r, "style": "solid", "label": "OD"},
        {"cx": 0, "cy": 0, "r": inner_r, "style": "solid", "label": "BORE"},
    ]
    if "flange" in desc.component_type or bolt_count > 0:
        front_circles.extend(_bolt_holes(max(bolt_count, 1), pcd, bolt_dia))

    section_outer = outer_dia * 0.28
    section_bore = inner_dia / 2
    cad_json = {
        "component_type": desc.component_type,
        "drawing_number": desc.drawing_number,
        "title": desc.title,
        "scale": desc.scale,
        "standard": desc.standard,
        "front_view": {
            "origin": {"x": 110, "y": 155},
            "outline": [],
            "arcs": [],
            "circles": front_circles,
            "centerlines": [
                {"x1": -outer_r * 1.15, "y1": 0, "x2": outer_r * 1.15, "y2": 0, "style": "centerline"},
                {"x1": 0, "y1": -outer_r * 1.15, "x2": 0, "y2": outer_r * 1.15, "style": "centerline"},
            ],
        },
        "section_view": {
            "origin": {"x": 305, "y": 155},
            "rectangles": [
                {"x": -half_thickness, "y": -section_outer, "w": thickness, "h": section_outer - section_bore, "style": "solid"},
                {"x": -half_thickness, "y": section_bore, "w": thickness, "h": section_outer - section_bore, "style": "solid"},
            ],
            "outline_lines": [
                {"x1": -half_thickness, "y1": -section_outer, "x2": half_thickness, "y2": -section_outer, "style": "solid"},
                {"x1": -half_thickness, "y1": section_outer, "x2": half_thickness, "y2": section_outer, "style": "solid"},
            ],
            "bore_lines": [
                {"x1": -half_thickness, "y1": -section_bore, "x2": half_thickness, "y2": -section_bore, "style": "hidden"},
                {"x1": -half_thickness, "y1": section_bore, "x2": half_thickness, "y2": section_bore, "style": "hidden"},
            ],
            "chamfer_lines": [],
            "hatch_regions": [
                {"x": -half_thickness, "y": -section_outer, "w": thickness, "h": section_outer - section_bore, "angle": 45, "spacing": 4, "label": "section"},
                {"x": -half_thickness, "y": section_bore, "w": thickness, "h": section_outer - section_bore, "angle": 45, "spacing": 4, "label": "section"},
            ],
            "centerlines": [
                {"x1": -half_thickness * 1.8, "y1": 0, "x2": half_thickness * 1.8, "y2": 0, "style": "centerline"},
            ],
        },
        "isometric_view": {"origin": {"x": 345, "y": 210}, "scale": 0.75, "visible": True},
        "dimensions": [
            {
                "type": "diameter",
                "view": "front",
                "text": _dimension_text("", outer_dia, "DIA"),
                "direction": "diameter",
                "x1": outer_r,
                "y1": 0,
                "x2": outer_r * 1.25,
                "y2": outer_r * 0.35,
                "offset": 10,
            },
            {
                "type": "diameter",
                "view": "front",
                "text": _dimension_text("", inner_dia, "DIA"),
                "direction": "diameter",
                "x1": inner_r,
                "y1": 0,
                "x2": inner_r * 1.8,
                "y2": -inner_r * 0.8,
                "offset": 10,
            },
            {
                "type": "linear",
                "view": "section",
                "text": _dimension_text("THK", thickness),
                "direction": "horizontal",
                "x1": -half_thickness,
                "y1": -section_outer,
                "x2": half_thickness,
                "y2": -section_outer,
                "offset": -18,
            },
        ],
        "title_block": {
            "drawing_number": desc.drawing_number,
            "title": desc.title,
            "scale": desc.scale,
            "sheet": "A3",
            "standard": desc.standard,
        },
        "_generated_by_ai": False,
        "_ai_model": None,
        "_fallback_reason": reason,
    }
    return cad_json
