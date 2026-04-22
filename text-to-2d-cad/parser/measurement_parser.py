import re
import logging
from .models import DimensionEntry

logger = logging.getLogger("text-to-2d-cad.measurement_parser")

def parse_measurements(raw_text: str) -> list[DimensionEntry]:
    entries = []
    lines = raw_text.strip().split("\n")
    for line in lines:
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 4:
            continue
            
        feature = parts[0]
        dimension_raw = parts[1]
        tolerance = parts[2]
        critical_raw = parts[3]
        
        # Extract numeric value
        match = re.search(r"[\d.]+", dimension_raw)
        if match:
            value = float(match.group(0))
        else:
            value = 0.0
            logger.warning(f"No numeric value found in '{dimension_raw}' for feature '{feature}'")
            
        # Detect prefix
        if dimension_raw.startswith("Ø"):
            prefix = "Ø"
        elif dimension_raw.startswith("R"):
            prefix = "R"
        elif dimension_raw.startswith("CH"):
            prefix = "CH"
        else:
            prefix = ""
            
        is_reference = "REF" in dimension_raw.upper()
        
        # Critical
        critical = False if critical_raw == "—" or not critical_raw else True
        
        entries.append(DimensionEntry(
            feature=feature,
            dimension_raw=dimension_raw,
            value=value,
            unit="mm",
            prefix=prefix,
            is_reference=is_reference,
            tolerance=tolerance,
            critical=critical
        ))
    return entries
