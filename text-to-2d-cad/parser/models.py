from pydantic import BaseModel
from typing import List, Optional

class DimensionEntry(BaseModel):
    feature: str
    dimension_raw: str
    value: float
    unit: str
    prefix: str
    is_reference: bool
    tolerance: str
    critical: bool

class ComponentDescription(BaseModel):
    raw_text: str
    projection_type: str
    drawing_number: str
    title: str
    scale: str
    standard: str
    component_type: str

class ParsedComponent(BaseModel):
    description: ComponentDescription
    dimensions: List[DimensionEntry]

    def get_by_feature(self, name: str) -> Optional[DimensionEntry]:
        for dim in self.dimensions:
            if dim.feature == name:
                return dim
        return None

    def get_diameter(self, name: str) -> Optional[float]:
        dim = self.get_by_feature(name)
        if dim and dim.prefix == "Ø":
            return dim.value
        return None

    def get_all_diameters(self) -> List[DimensionEntry]:
        return [dim for dim in self.dimensions if dim.prefix == "Ø"]

    def get_all_references(self) -> List[DimensionEntry]:
        return [dim for dim in self.dimensions if dim.is_reference]
