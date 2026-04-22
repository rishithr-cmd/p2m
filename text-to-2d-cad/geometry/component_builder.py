from parser.models import ParsedComponent
from .views import build_layout

def build_component(parsed: ParsedComponent) -> dict:
    return build_layout(parsed)
