import json
import re
from config import GEMINI_API_KEY, GEMINI_MODEL

SYSTEM_PROMPT = """
You are an expert mechanical engineering CAD assistant.
Your ONLY job is to read a component description and measurements
table, then output a precise JSON object describing how to draw
a standard 2D engineering drawing in Third Angle Projection.

OUTPUT RULES — CRITICAL:
- Output ONLY a raw JSON object
- No explanation text
- No markdown
- No code fences like ```json
- No comments
- Just the JSON object starting with { and ending with }

COORDINATE SYSTEM:
- Canvas is A3 size: 420mm wide x 297mm tall
- Origin (0,0) is bottom-left of canvas
- Front view center: x=85, y=148
- Section view center: x=270, y=148
- All values are in mm
- All coordinates in "outline", "circles" etc are
  RELATIVE to their view origin

JSON SCHEMA TO FOLLOW EXACTLY:

{
  "component_type": "flange",
  "drawing_number": "BM-B-112",
  "title": "Reference Flange",
  "scale": "1:1",
  "standard": "ISO 2768-m",

  "front_view": {
    "origin": {"x": 85, "y": 148},

    "outline": [
      {
        "type": "line",
        "x1": -50, "y1": -50,
        "x2":  50, "y2": -50,
        "style": "solid"
      }
    ],

    "circles": [
      {
        "cx": 0, "cy": 0,
        "r": 30,
        "style": "solid",
        "label": "boss"
      },
      {
        "cx": 0, "cy": 0,
        "r": 20,
        "style": "solid",
        "label": "bore"
      },
      {
        "cx": -20, "cy": 25,
        "r": 7.5,
        "style": "solid",
        "label": "hole"
      },
      {
        "cx": 20, "cy": 25,
        "r": 7.5,
        "style": "solid",
        "label": "hole"
      },
      {
        "cx": -30, "cy": -20,
        "r": 7.5,
        "style": "solid",
        "label": "hole"
      },
      {
        "cx": 30, "cy": -20,
        "r": 7.5,
        "style": "solid",
        "label": "hole"
      }
    ],

    "arcs": [
      {
        "cx": 0, "cy": 0,
        "r": 5,
        "start_angle": 0,
        "end_angle": 90,
        "style": "solid"
      }
    ],

    "centerlines": [
      {
        "type": "horizontal",
        "x1": -60, "y1": 0,
        "x2":  60, "y2": 0
      },
      {
        "type": "vertical",
        "x1": 0, "y1": -65,
        "x2": 0, "y2":  65
      }
    ]
  },

  "section_view": {
    "origin": {"x": 270, "y": 148},

    "rectangles": [
      {
        "x": -30, "y": -20,
        "w": 60,  "h": 20,
        "style": "solid",
        "label": "base"
      },
      {
        "x": -30, "y": 0,
        "w": 60,  "h": 40,
        "style": "solid",
        "label": "boss"
      }
    ],

    "bore_lines": [
      {
        "x1": -20, "y1": -20,
        "x2": -20, "y2":  40,
        "style": "hidden"
      },
      {
        "x1":  20, "y1": -20,
        "x2":  20, "y2":  40,
        "style": "hidden"
      }
    ],

    "chamfer_lines": [
      {
        "x1":  30, "y1": 40,
        "x2":  25, "y2": 45,
        "style": "solid"
      },
      {
        "x1": -30, "y1": 40,
        "x2": -25, "y2": 45,
        "style": "solid"
      }
    ],

    "hatch_regions": [
      {
        "x": -30, "y": -20,
        "w":  10,  "h": 60,
        "angle": 45,
        "spacing": 3.0,
        "label": "left_wall"
      },
      {
        "x":  20, "y": -20,
        "w":  10,  "h": 60,
        "angle": 45,
        "spacing": 3.0,
        "label": "right_wall"
      }
    ],

    "centerlines": [
      {
        "type": "vertical",
        "x1": 0, "y1": -25,
        "x2": 0, "y2":  50
      }
    ]
  },

  "dimensions": [
    {
      "type": "linear",
      "view": "front",
      "text": "70 REF",
      "direction": "horizontal",
      "x1": -35, "y1": 55,
      "x2":  35, "y2": 55,
      "offset": 8
    },
    {
      "type": "linear",
      "view": "front",
      "text": "100 REF",
      "direction": "horizontal",
      "x1": -50, "y1": -60,
      "x2":  50, "y2": -60,
      "offset": 8
    },
    {
      "type": "linear",
      "view": "front",
      "text": "20",
      "direction": "horizontal",
      "x1": -20, "y1": 60,
      "x2":   0, "y2": 60,
      "offset": 5
    },
    {
      "type": "linear",
      "view": "front",
      "text": "20",
      "direction": "horizontal",
      "x1":  0,  "y1": 60,
      "x2": 20,  "y2": 60,
      "offset": 5
    },
    {
      "type": "linear",
      "view": "front",
      "text": "30",
      "direction": "horizontal",
      "x1": -30, "y1": -65,
      "x2":   0, "y2": -65,
      "offset": 5
    },
    {
      "type": "linear",
      "view": "front",
      "text": "30",
      "direction": "horizontal",
      "x1":   0, "y1": -65,
      "x2":  30, "y2": -65,
      "offset": 5
    },
    {
      "type": "linear",
      "view": "front",
      "text": "50",
      "direction": "vertical",
      "x1": -65, "y1":  25,
      "x2": -65, "y2": -25,
      "offset": 5
    },
    {
      "type": "linear",
      "view": "front",
      "text": "40",
      "direction": "vertical",
      "x1": -65, "y1": -25,
      "x2": -65, "y2": -55,
      "offset": 5
    },
    {
      "type": "diameter",
      "view": "front",
      "text": "Ø15",
      "direction": "diameter",
      "x1": -27, "y1": 32,
      "x2": -40, "y2": 42,
      "offset": 0
    },
    {
      "type": "linear",
      "view": "section",
      "text": "40",
      "direction": "horizontal",
      "x1": -30, "y1": -25,
      "x2":   0, "y2": -25,
      "offset": 8
    },
    {
      "type": "linear",
      "view": "section",
      "text": "20",
      "direction": "horizontal",
      "x1":   0, "y1": -25,
      "x2":  30, "y2": -25,
      "offset": 8
    },
    {
      "type": "linear",
      "view": "section",
      "text": "Ø60",
      "direction": "vertical",
      "x1":  35, "y1": -20,
      "x2":  35, "y2":  40,
      "offset": 10
    },
    {
      "type": "linear",
      "view": "section",
      "text": "Ø40",
      "direction": "vertical",
      "x1":  25, "y1": -20,
      "x2":  25, "y2":  40,
      "offset": 5
    },
    {
      "type": "chamfer",
      "view": "section",
      "text": "CH 5",
      "direction": "diameter",
      "x1":  25, "y1": 38,
      "x2":  38, "y2": 50,
      "offset": 0
    },
    {
      "type": "radius",
      "view": "front",
      "text": "R70 REF",
      "direction": "radius",
      "x1":  20, "y1": -45,
      "x2":  45, "y2": -55,
      "offset": 0
    }
  ],

  "title_block": {
    "drawing_number": "BM-B-112",
    "title": "Reference Flange",
    "scale": "1:1",
    "sheet": "A3",
    "standard": "ISO 2768-m"
  }
}

IMPORTANT REMINDERS:
- Study the measurements table carefully
- Extract EVERY dimension and add it to the dimensions array
- Mounting holes must all have identical radius
- Bore diameter is the inner through-hole
- Boss is the outer raised cylinder
- Section view shows the cut profile — walls + bore + chamfer
- Hatch ONLY the solid wall regions (not the bore/air gap)
- All coordinates relative to view origin
- Output ONLY JSON — nothing else at all
"""

def interpret_with_gemini(description: str,
                           measurements: str) -> dict:
    try:
        import google.generativeai as genai
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "The 'google-generativeai' package is not installed in the active Python environment. "
            "Install it with 'pip install google-generativeai' and restart the server."
        ) from exc

    genai.configure(api_key=GEMINI_API_KEY)

    model = genai.GenerativeModel(
        model_name=GEMINI_MODEL,
        system_instruction=SYSTEM_PROMPT
    )

    user_prompt = f"""
Generate the CAD drawing JSON for this component:

=== DESCRIPTION ===
{description}

=== MEASUREMENTS ===
{measurements}

Output ONLY the JSON object. Nothing else.
"""

    response = model.generate_content(user_prompt)
    raw = (response.text or "").strip()

    if not raw:
      raise ValueError("Gemini returned an empty response.")

    # Strip accidental markdown fences
    raw = re.sub(r"^```json\s*", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"^```\s*",     "", raw, flags=re.MULTILINE)
    raw = re.sub(r"\s*```$",     "", raw, flags=re.MULTILINE)
    raw = raw.strip()

    parsed = _parse_gemini_json(raw)

    if not isinstance(parsed, dict):
      raise ValueError("Gemini response must be a JSON object.")

    # Normalize optional sections so downstream rendering can be fault-tolerant.
    parsed.setdefault("front_view", {})
    parsed.setdefault("section_view", {})
    parsed.setdefault("dimensions", [])
    parsed.setdefault("title_block", {})

    parsed["front_view"].setdefault("origin", {"x": 85, "y": 148})
    parsed["front_view"].setdefault("outline", [])
    parsed["front_view"].setdefault("circles", [])
    parsed["front_view"].setdefault("arcs", [])
    parsed["front_view"].setdefault("centerlines", [])

    parsed["section_view"].setdefault("origin", {"x": 270, "y": 148})
    parsed["section_view"].setdefault("rectangles", [])
    parsed["section_view"].setdefault("bore_lines", [])
    parsed["section_view"].setdefault("chamfer_lines", [])
    parsed["section_view"].setdefault("hatch_regions", [])
    parsed["section_view"].setdefault("centerlines", [])

    return parsed


def _parse_gemini_json(raw: str) -> dict:
    """Parse model output robustly by trying extraction and light repair."""
    candidates = []

    extracted = _extract_first_json_object(raw)
    cleaned_raw = _cleanup_json_text(raw)
    cleaned_extracted = _cleanup_json_text(extracted) if extracted else None

    for candidate in (raw, extracted, cleaned_raw, cleaned_extracted):
        if candidate and candidate not in candidates:
            candidates.append(candidate)

    last_error = None
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as e:
            last_error = e

    raise ValueError(
        "Gemini returned invalid JSON after extraction/cleanup attempts.\n"
        f"Last parse error: {last_error}\n"
        f"Raw response (first 500 chars):\n{raw[:500]}"
    )


def _extract_first_json_object(text: str) -> str | None:
    """Extract the first balanced JSON object from text, ignoring braces in strings."""
    start = text.find("{")
    if start == -1:
        return None

    depth = 0
    in_string = False
    escaped = False

    for i, ch in enumerate(text[start:], start=start):
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue

        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]

    return None


def _cleanup_json_text(text: str) -> str:
    """Apply conservative cleanup for common model JSON mistakes."""
    cleaned = text.strip()
    # Normalize smart quotes that break JSON decoding.
    cleaned = cleaned.replace("\u201c", '"').replace("\u201d", '"')
    cleaned = cleaned.replace("\u2018", "'").replace("\u2019", "'")
    # Insert missing commas between adjacent objects/arrays.
    cleaned = re.sub(r"}\s*{", "},{", cleaned)
    cleaned = re.sub(r"]\s*\[", "],[", cleaned)
    # Insert missing commas between key/value pairs in objects.
    cleaned = re.sub(r"(\"[^\"]+\"\s*:\s*\"[^\"]*\")\s*(\"[^\"]+\"\s*:)", r"\1, \2", cleaned)
    cleaned = re.sub(r"(\"[^\"]+\"\s*:\s*(?:-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null))\s*(\"[^\"]+\"\s*:)", r"\1, \2", cleaned)
    cleaned = re.sub(r"(\"[^\"]+\"\s*:\s*[}\]])\s*(\"[^\"]+\"\s*:)", r"\1, \2", cleaned)
    # Remove trailing commas before closing braces/brackets.
    cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)
    return cleaned
