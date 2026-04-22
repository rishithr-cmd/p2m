import re
from .models import ComponentDescription

def parse_description(raw_text: str) -> ComponentDescription:
    # Projection type
    projection_type = "Third Angle"
    if "First Angle" in raw_text:
        projection_type = "First Angle"

    # Drawing number
    drawing_number = "UNKNOWN"
    dn_match = re.search(r"(?:Drawing No\.?|Part No\.?|BM-\w+-\d+)\s*[:\.]?\s*([A-Z0-9\-]+)", raw_text, re.IGNORECASE)
    if dn_match:
        drawing_number = dn_match.group(1)
    else:
        dn_match2 = re.search(r"(BM-[A-Z0-9\-]+)", raw_text)
        if dn_match2:
            drawing_number = dn_match2.group(1)

    # Title
    title = "Untitled Component"
    t_match = re.search(r"Title\s*[:\.]?\s*(.+?)(?:\n|$)", raw_text, re.IGNORECASE)
    if t_match:
        title = t_match.group(1).strip()

    # Scale
    scale = "1:1"
    s_match = re.search(r"Scale\s*[:\.]?\s*([\d:]+)", raw_text, re.IGNORECASE)
    if s_match:
        scale = s_match.group(1)

    # Standard
    standard = "ISO 2768-m"
    st_match = re.search(r"(ISO\s*2768-[a-zA-Z])", raw_text)
    if st_match:
        standard = st_match.group(1)

    # Component type
    keywords = {
      "flange":   ["flange", "boss", "bore", "mounting holes"],
      "bracket":  ["bracket", "L-shape", "angle"],
      "shaft":    ["shaft", "keyway", "step"],
      "plate":    ["plate", "slot", "cutout"],
      "bushing":  ["bushing", "bush", "sleeve"],
    }
    
    best_type = "generic"
    max_score = 0
    text_lower = raw_text.lower()
    
    for comp_type, kw_list in keywords.items():
        score = sum(1 for kw in kw_list if kw.lower() in text_lower)
        if score > max_score:
            max_score = score
            best_type = comp_type

    return ComponentDescription(
        raw_text=raw_text,
        projection_type=projection_type,
        drawing_number=drawing_number,
        title=title,
        scale=scale,
        standard=standard,
        component_type=best_type
    )
