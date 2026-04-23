from drawing.gemini_renderer import GeminiCADRenderer
from drawing.dwg_exporter import DWGExporter
from parser import parse_component
import os

def run_pipeline(description_text: str,
                 measurements_text: str,
                 output_path: str = "output/drawing.png"):

    os.makedirs("output", exist_ok=True)
    from drawing.gemini_interpreter import interpret_with_gemini

    # Step 1: Use Gemini to interpret inputs → CAD JSON
    print("🤖 Sending to Gemini AI...")
    cad_json = interpret_with_gemini(description_text,
                                      measurements_text)
    print("✅ Gemini returned CAD geometry JSON")

    # Step 2: Render PNG from Gemini JSON
    print("🎨 Rendering PNG...")
    renderer = GeminiCADRenderer(cad_json)
    renderer.render(output_path)
    print(f"✅ PNG saved: {output_path}")

    # Step 3: Export DWG from Gemini JSON
    dwg_path = output_path.replace(".png", ".dwg")
    print("📐 Exporting DWG...")
    try:
        from geometry.primitives import Point
        from geometry.primitives import GeometryCollection
        from drawing.annotations import AnnotationCollection

        # Build minimal parsed component for DWG title block
        parsed = parse_component(description_text,
                                  measurements_text)
        layout = {
            "front_view":   GeometryCollection([],[],[],[],[]),
            "section_view": GeometryCollection([],[],[],[],[]),
            "canvas_width":  420.0,
            "canvas_height": 297.0,
            "front_view_origin":   Point(85, 148),
            "section_view_origin": Point(270, 148),
        }
        empty_annotations = AnnotationCollection(
            [],[],[],[],[],[]
        )
        exporter = DWGExporter()
        exporter.export(layout, empty_annotations,
                        parsed, dwg_path)
        print(f"✅ DWG saved: {dwg_path}")
    except Exception as e:
        print(f"⚠️ DWG export skipped: {e}")
        dwg_path = None

    return cad_json, dwg_path

if __name__ == "__main__":
    from examples.flange_input import DESCRIPTION, MEASUREMENTS
    cad_json, dwg_path = run_pipeline(
        DESCRIPTION, MEASUREMENTS, "output/drawing.png"
    )
    print("🏁 Pipeline complete")
