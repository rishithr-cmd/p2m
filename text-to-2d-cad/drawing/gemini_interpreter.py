import json
import re

import google.generativeai as genai

from config import GEMINI_API_KEY, GEMINI_MODEL


class GeminiInterpretationError(RuntimeError):
    """Raised when Gemini cannot produce usable CAD JSON."""


if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)


SYSTEM_PROMPT = """
You are a precision mechanical CAD drafter. Return exactly one compact JSON object, no markdown.
Use only these top-level keys: component_type, drawing_number, title, scale, standard, front_view, section_view, isometric_view, dimensions, title_block.
All coordinates are mm on an A3 canvas. Use front origin {x:110,y:155}; section origin {x:305,y:155}.
front_view keys: origin, outline, arcs, circles, centerlines.
section_view keys: origin, rectangles, outline_lines, bore_lines, chamfer_lines, hatch_regions, centerlines.
Optional isometric_view keys: origin, scale, visible.
Line objects use x1,y1,x2,y2,style. Circle objects use cx,cy,r,style,label. Arc objects use cx,cy,r,start_angle,end_angle,style.
Dimension objects use type,view,text,direction,x1,y1,x2,y2,offset. direction is horizontal, vertical, diameter, radius, or chamfer.
Hatch objects use x,y,w,h,angle,spacing,label.
Derive geometry and dimension text only from the user's description and measurements. Do not substitute example parts.
Use ASCII text: DIA, DEG, +/-. Draw visible geometry for all major measured features.
Use coordinates relative to each view origin, not absolute page coordinates. Keep front-view geometry roughly within x -70..70 and y -80..80. Keep section geometry roughly within x -80..80 and y -60..60.
Place dimension points near their related view; do not use page-edge coordinates for dimensions.
"""


def _candidate_model_names() -> list[str]:
    configured = (GEMINI_MODEL or "").strip()
    preferred = [
        configured,
        "gemini-2.5-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-2.0-flash-lite",
        "gemini-2.0-flash-lite-001",
    ]

    seen = set()
    unique = []
    for name in preferred:
        normalized = _normalize_model_name(name)
        if normalized and _is_supported_text_model(normalized) and normalized not in seen:
            seen.add(normalized)
            unique.append(normalized)
    return unique


def _is_supported_text_model(name: str) -> bool:
    allowed_prefixes = (
        "gemini-2.0-flash-lite",
        "gemini-2.5-flash-lite",
        "gemini-flash-lite",
    )
    blocked_terms = (
        "deep-research",
        "robotics",
        "computer-use",
        "image",
        "tts",
        "lyria",
        "preview-tts",
        "customtools",
    )
    return name.startswith(allowed_prefixes) and not any(term in name for term in blocked_terms)


def _normalize_model_name(name: str) -> str:
    if not name:
        return ""
    name = name.strip()
    if name.startswith("models/"):
        return name.split("/", 1)[1]
    return name


def _list_generate_content_models() -> list[str]:
    try:
        models = []
        for model in genai.list_models():
            methods = getattr(model, "supported_generation_methods", None)
            if methods is None:
                methods = getattr(model, "supportedGenerationMethods", [])
            if "generateContent" not in methods:
                continue
            models.append(_normalize_model_name(getattr(model, "name", "")))
        print(f"[Gemini] Available generateContent models: {models}")
        return models
    except Exception as exc:
        print(f"[Gemini] Could not list models for this key: {str(exc)[:180]}")
        return []


def _strip_to_json(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r"^```json\s*", "", raw, flags=re.IGNORECASE | re.MULTILINE)
    raw = re.sub(r"^```\s*", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"\s*```$", "", raw, flags=re.MULTILINE).strip()

    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start < 0 or end <= start:
        raise ValueError("No JSON object found in Gemini response")
    return raw[start:end]


def _ensure_list(parent: dict, key: str) -> None:
    if not isinstance(parent.get(key), list):
        parent[key] = []


def _validate_and_normalize(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("Gemini response was not a JSON object")

    required_top = ["front_view", "section_view", "dimensions", "title_block"]
    missing = [key for key in required_top if key not in data]
    if missing:
        raise ValueError(f"Gemini JSON missing required keys: {', '.join(missing)}")

    for text_key, default in [
        ("component_type", "generated_component"),
        ("drawing_number", "AI-GENERATED"),
        ("title", "AI Generated CAD Drawing"),
        ("scale", "1:1"),
        ("standard", "ISO 2768-m"),
    ]:
        value = data.get(text_key)
        if not isinstance(value, str) or not value.strip():
            data[text_key] = default

    fv = data["front_view"]
    if not isinstance(fv, dict):
        raise ValueError("front_view must be an object")
    if not isinstance(fv.get("origin"), dict):
        fv["origin"] = {"x": 110, "y": 155}
    for key in ["outline", "arcs", "circles", "centerlines"]:
        _ensure_list(fv, key)

    sv = data["section_view"]
    if not isinstance(sv, dict):
        raise ValueError("section_view must be an object")
    if not isinstance(sv.get("origin"), dict):
        sv["origin"] = {"x": 305, "y": 155}
    for key in ["rectangles", "outline_lines", "bore_lines", "chamfer_lines", "hatch_regions", "centerlines"]:
        _ensure_list(sv, key)

    _ensure_list(data, "dimensions")

    tb = data["title_block"]
    if not isinstance(tb, dict):
        tb = {}
        data["title_block"] = tb
    tb.setdefault("drawing_number", data["drawing_number"])
    tb.setdefault("title", data["title"])
    tb.setdefault("scale", data["scale"])
    tb.setdefault("sheet", "A3")
    tb.setdefault("standard", data["standard"])

    if not fv["outline"] and not fv["circles"] and not fv["arcs"]:
        raise ValueError("Gemini JSON contains no front view geometry")

    return data


def _parse_json_response(raw_text: str) -> dict:
    raw_json = _strip_to_json(raw_text)
    return _validate_and_normalize(json.loads(raw_json))


def _build_user_prompt(description: str, measurements: str) -> str:
    return f"""
Generate the CAD drawing JSON for the component below.
The description and measurements are the sole source of truth.
Derive all geometry, dimensions, and labels strictly from the provided description and measurements.

DESCRIPTION:
{description}

MEASUREMENTS:
{measurements}
"""


def interpret_with_gemini(description: str, measurements: str) -> dict:
    print("[INTERP] Starting interpretation")
    print(f"[INTERP] Description preview: {description[:80]}")
    print(f"[INTERP] Measurements preview: {measurements[:80]}")

    if not GEMINI_API_KEY:
        raise GeminiInterpretationError(
            "Gemini API key is missing. Set GEMINI_API_KEY, GOOGLE_API_KEY, "
            "GOOGLE_GENAI_API_KEY, or add text-to-2d-cad/.env."
        )

    errors = []
    user_prompt = _build_user_prompt(description, measurements)

    for model_name in _candidate_model_names():
        print(f"[Gemini] Trying model: {model_name}")
        try:
            model = genai.GenerativeModel(
                model_name=model_name,
                system_instruction=SYSTEM_PROMPT,
            )
            response = model.generate_content(
                user_prompt,
                generation_config={
                    "temperature": 0.1,
                    "max_output_tokens": 8192,
                    "response_mime_type": "application/json",
                },
            )

            raw = (getattr(response, "text", "") or "").strip()
            print(f"[INTERP] Raw response length: {len(raw)} chars")
            print(f"[INTERP] Raw response preview: {raw[:200]}")

            result = _parse_json_response(raw)
            result["_generated_by_ai"] = True
            result["_ai_model"] = model_name

            print(f"[Gemini] Success with {model_name}")
            return result

        except Exception as exc:
            message = str(exc)
            errors.append(f"{model_name}: {message}")
            print(f"[Gemini] {model_name} failed: {message[:180]}")

    error_text = " | ".join(errors[-3:]) if errors else "unknown Gemini error"
    raise GeminiInterpretationError(
        "Gemini could not generate CAD JSON. "
        f"Last errors: {error_text}"
    )