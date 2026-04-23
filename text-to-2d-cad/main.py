import os

def run_pipeline(description_text: str,
                 measurements_text: str,
                 output_path: str = "output/drawing.png"):
    import os, traceback
    print("\n[PIPELINE] ====== Starting run_pipeline ======")
    os.makedirs("output", exist_ok=True)

    # STEP 1: Gemini interpretation
    print("[PIPELINE] Step 1: Calling Gemini interpreter...")
    try:
        from config import GEMINI_API_KEY
        if not GEMINI_API_KEY:
            raise RuntimeError(
                "Gemini API key is missing. Set GEMINI_API_KEY, GOOGLE_API_KEY, "
                "GOOGLE_GENAI_API_KEY, or add text-to-2d-cad/.env."
            )
        from drawing.gemini_interpreter import interpret_with_gemini
        cad_json = interpret_with_gemini(
            description_text, measurements_text
        )
        print(f"[PIPELINE] Step 1 OK: got JSON with keys: {list(cad_json.keys())}")
        print(f"[PIPELINE] component_type: {cad_json.get('component_type')}")
        print(f"[PIPELINE] drawing_number: {cad_json.get('drawing_number')}")

        fv = cad_json.get('front_view', {})
        sv = cad_json.get('section_view', {})
        print(f"[PIPELINE] front_view keys: {list(fv.keys())}")
        print(f"[PIPELINE] front_view origin: {fv.get('origin')}")
        print(f"[PIPELINE] circles count: {len(fv.get('circles', []))}")
        print(f"[PIPELINE] outline count: {len(fv.get('outline', []))}")
        print(f"[PIPELINE] section_view keys: {list(sv.keys())}")
        print(f"[PIPELINE] hatch_regions count: {len(sv.get('hatch_regions', []))}")
        print(f"[PIPELINE] dimensions count: {len(cad_json.get('dimensions', []))}")

    except Exception as e:
        print(f"[PIPELINE] Step 1 FAILED: {e}")
        print(traceback.format_exc())
        print("[PIPELINE] Step 1 fallback: building deterministic CAD JSON...")
        try:
            from drawing.fallback_interpreter import interpret_with_fallback
            cad_json = interpret_with_fallback(
                description_text,
                measurements_text,
                reason=str(e),
            )
            print(f"[PIPELINE] Step 1 fallback OK: got JSON with keys: {list(cad_json.keys())}")
            print(f"[PIPELINE] component_type: {cad_json.get('component_type')}")
            print(f"[PIPELINE] drawing_number: {cad_json.get('drawing_number')}")
        except Exception:
            print("[PIPELINE] Step 1 fallback FAILED")
            print(traceback.format_exc())
            raise

    # STEP 2: Render PNG
    print(f"[PIPELINE] Step 2: Rendering PNG to {output_path}...")
    try:
        from drawing.gemini_renderer import GeminiCADRenderer
        renderer = GeminiCADRenderer(cad_json)
        print("[PIPELINE] Step 2a: GeminiCADRenderer created")
        if renderer.render_specialized(output_path):
            print("[PIPELINE] Step 2 specialized render complete")
            size = os.path.getsize(output_path)
            print(f"[PIPELINE] Step 2 OK: PNG size = {size} bytes")
            dwg_path = output_path.replace(".png", ".dwg")
            print("[PIPELINE] Skipping generic render path")
            print("[PIPELINE] Step 3: Exporting DWG skipped after specialized render")
            return cad_json, dwg_path
        renderer.setup_canvas()
        print("[PIPELINE] Step 2b: Canvas setup done")
        renderer.render_front_view()
        print("[PIPELINE] Step 2c: Front view rendered")
        renderer.render_section_view()
        print("[PIPELINE] Step 2d: Section view rendered")
        renderer.render_isometric_view()
        print("[PIPELINE] Step 2d2: Isometric view rendered")
        renderer.render_dimensions()
        print("[PIPELINE] Step 2e: Dimensions rendered")
        renderer.render_title_block()
        print("[PIPELINE] Step 2f: Title block rendered")
        renderer.render_view_labels()
        print("[PIPELINE] Step 2g: View labels rendered")
        renderer.save(output_path)
        print("[PIPELINE] Step 2h: Saved PNG")

        import os
        size = os.path.getsize(output_path)
        print(f"[PIPELINE] Step 2 OK: PNG size = {size} bytes")
        if size < 10000:
            print(f"[PIPELINE] WARNING: PNG is very small ({size}b) — possible blank render")

    except Exception as e:
        print(f"[PIPELINE] Step 2 FAILED: {e}")
        print(traceback.format_exc())
        raise

    # STEP 3: Export DWG
    dwg_path = output_path.replace(".png", ".dwg")
    print(f"[PIPELINE] Step 3: Exporting DWG to {dwg_path}...")
    try:
        from geometry.primitives import Point, GeometryCollection
        from drawing.annotations import AnnotationCollection
        from parser import parse_component
        from drawing.dwg_exporter import DWGExporter

        parsed = parse_component(description_text, measurements_text)
        layout = {
            "front_view":    GeometryCollection([],[],[],[],[]),
            "section_view":  GeometryCollection([],[],[],[],[]),
            "canvas_width":  420.0,
            "canvas_height": 297.0,
            "front_view_origin":   Point(100, 160),
            "section_view_origin": Point(300, 160),
        }
        empty_ann = AnnotationCollection([],[],[],[],[],[])
        exporter = DWGExporter()
        exporter.export(layout, empty_ann, parsed, dwg_path)
        print(f"[PIPELINE] Step 3 OK: DWG saved")

    except Exception as e:
        print(f"[PIPELINE] Step 3 FAILED (DWG): {e}")
        print(traceback.format_exc())
        dwg_path = None
        print("[PIPELINE] Continuing without DWG...")

    print("[PIPELINE] ====== run_pipeline complete ======\n")
    return cad_json, dwg_path

if __name__ == "__main__":
    from examples.flange_input import DESCRIPTION, MEASUREMENTS
    cad_json, dwg_path = run_pipeline(
        DESCRIPTION, MEASUREMENTS, "output/drawing.png"
    )
    print("🏁 Pipeline complete")
