import google.generativeai as genai
import json
import re
from config import GEMINI_API_KEY, GEMINI_MODEL

# Configure Gemini once at module load
genai.configure(api_key=GEMINI_API_KEY)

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
    raw = response.text.strip()

    # Strip accidental markdown fences
    raw = re.sub(r"^```json\s*", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"^```\s*",     "", raw, flags=re.MULTILINE)
    raw = re.sub(r"\s*```$",     "", raw, flags=re.MULTILINE)
    raw = raw.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Gemini returned invalid JSON.\n"
            f"Error: {e}\n"
            f"Raw response (first 500 chars):\n{raw[:500]}"
        )
