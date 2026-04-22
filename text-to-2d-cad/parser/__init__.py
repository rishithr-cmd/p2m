from .models import ParsedComponent
from .text_parser import parse_description
from .measurement_parser import parse_measurements

def parse_component(description_text: str, measurements_text: str) -> ParsedComponent:
    desc = parse_description(description_text)
    dims = parse_measurements(measurements_text)
    return ParsedComponent(description=desc, dimensions=dims)
