from base64 import b64encode
from pathlib import Path
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uuid, os, traceback

from main import run_pipeline

try:
    from google.api_core.exceptions import ResourceExhausted
except Exception:
    ResourceExhausted = Exception

app = FastAPI(title="Text to 2D CAD")

os.makedirs("web/templates", exist_ok=True)
os.makedirs("web/static", exist_ok=True)
os.makedirs("output", exist_ok=True)

templates = Jinja2Templates(directory="web/templates")
app.mount("/static",  StaticFiles(directory="web/static"),  name="static")
app.mount("/outputs", StaticFiles(directory="output"),       name="outputs")


class GenerateRequest(BaseModel):
    description: str
    measurements: str


def _build_inline_svg_from_png(png_path: str) -> str:
    png_bytes = Path(png_path).read_bytes()
    encoded = b64encode(png_bytes).decode("ascii")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 1000" '
        'width="100%" height="100%" preserveAspectRatio="xMidYMid meet">'
        '<rect width="1400" height="1000" fill="#ffffff" />'
        f'<image href="data:image/png;base64,{encoded}" x="0" y="0" width="1400" height="1000" '
        'preserveAspectRatio="xMidYMid meet" />'
        "</svg>"
    )


def _build_info_payload(cad_json: dict) -> dict:
    title_block = cad_json.get("title_block", {})
    return {
        "drawing_number": cad_json.get("drawing_number") or title_block.get("drawing_number") or "unknown",
        "component_type": cad_json.get("component_type", "unknown"),
        "title": cad_json.get("title") or title_block.get("title") or "unknown",
        "standard": cad_json.get("standard") or title_block.get("standard") or "unknown",
    }


def _run_generation(description: str, measurements: str) -> tuple[str, dict, str | None, str]:
    if not description.strip() or not measurements.strip():
        raise ValueError("Both fields are required")

    job_id = str(uuid.uuid4())[:8]
    output_path = f"output/drawing_{job_id}.png"

    cad_json, dwg_path = run_pipeline(description, measurements, output_path)
    return job_id, cad_json, dwg_path, output_path

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={"result": None, "error": None})

@app.post("/generate")
async def generate(
    request: Request,
    description:  str = Form(...),
    measurements: str = Form(...)
):
    import traceback
    print("\n" + "="*60)
    print("[GENERATE] Request received")
    print(f"[GENERATE] Description length: {len(description)}")
    print(f"[GENERATE] Measurements length: {len(measurements)}")
    print("="*60)

    if not description.strip() or not measurements.strip():
        print("[GENERATE] ERROR: Empty fields")
        return JSONResponse(
            {"error": "Both fields are required"},
            status_code=400
        )

    job_id = str(uuid.uuid4())[:8]
    output_path = f"output/drawing_{job_id}.png"
    print(f"[GENERATE] Job ID: {job_id}")
    print(f"[GENERATE] Output path: {output_path}")

    try:
        print("[GENERATE] Step 1: Importing run_pipeline...")
        from main import run_pipeline
        print("[GENERATE] Step 1: Import OK")

        print("[GENERATE] Step 2: Running pipeline...")
        result = run_pipeline(description, measurements, output_path)
        print(f"[GENERATE] Step 2: Pipeline returned: {type(result)}")

        # Handle both return formats
        if isinstance(result, tuple):
            cad_json, dwg_path = result
        else:
            cad_json = result
            dwg_path = output_path.replace(".png", ".dwg")

        print(f"[GENERATE] Step 3: cad_json keys: {list(cad_json.keys()) if cad_json else 'NONE'}")
        print(f"[GENERATE] Step 3: dwg_path: {dwg_path}")

        # Check PNG exists
        import os
        png_exists = os.path.exists(output_path)
        png_size = os.path.getsize(output_path) if png_exists else 0
        print(f"[GENERATE] PNG exists: {png_exists}, size: {png_size} bytes")

        if not png_exists:
            raise FileNotFoundError(f"PNG not created: {output_path}")
        if png_size < 5000:
            print(f"[GENERATE] WARNING: PNG very small ({png_size} bytes) — may be blank")

        dwg_url = None
        if dwg_path and os.path.exists(dwg_path):
            dwg_url = f"/outputs/{os.path.basename(dwg_path)}"
            print(f"[GENERATE] DWG URL: {dwg_url}")

        response_data = {
            "success": True,
            "image_url":      f"/outputs/drawing_{job_id}.png",
            "dwg_url":        dwg_url,
            "job_id":         job_id,
            "part_number":    cad_json.get("drawing_number", "unknown") if cad_json else "unknown",
            "component_type": cad_json.get("component_type", "unknown") if cad_json else "unknown",
            "drawing_number": cad_json.get("drawing_number", "unknown") if cad_json else "unknown",
            "title":          cad_json.get("title", "unknown") if cad_json else "unknown",
            "dimension_count": len(cad_json.get("dimensions", [])) if cad_json else 0,
            "generated_by_ai": cad_json.get("_generated_by_ai", False) if cad_json else False,
            "ai_model":        cad_json.get("_ai_model", None) if cad_json else None,
            "png_size_bytes": png_size,
        }
        print(f"[GENERATE] Returning success: {response_data}")
        return JSONResponse(response_data)

    except Exception as e:
        message = str(e)
        lowered = message.lower()
        if "quota" in lowered or "resource_exhausted" in lowered or "429" in lowered:
            return JSONResponse({
                "success": False,
                "error": "Gemini API quota exceeded. Please wait a minute and retry, or use a different API key/project with available quota.",
                "details": message
            }, status_code=429)
        tb = traceback.format_exc()
        print(f"[GENERATE] EXCEPTION: {e}")
        print(f"[GENERATE] TRACEBACK:\n{tb}")
        return JSONResponse({
            "success":   False,
            "error":     str(e),
            "traceback": tb
        }, status_code=500)


@app.post("/api/generate")
async def api_generate(payload: GenerateRequest):
    try:
        job_id, cad_json, dwg_path, output_path = _run_generation(
            payload.description,
            payload.measurements,
        )

        response = {
            "svg": _build_inline_svg_from_png(output_path),
            "info": _build_info_payload(cad_json),
            "job_id": job_id,
            "image_url": f"/outputs/drawing_{job_id}.png",
            "dwg_url": f"/outputs/{os.path.basename(dwg_path)}" if dwg_path and os.path.exists(dwg_path) else None,
        }
        return JSONResponse(response)

    except ValueError as e:
        message = str(e)
        status_code = 422 if "invalid JSON" in message or "must be a JSON object" in message else 400
        return JSONResponse({"error": message}, status_code=status_code)

    except ResourceExhausted as e:
        return JSONResponse({
            "error": "Gemini API quota exceeded. Please wait a minute and retry, or use a different API key/project with available quota.",
            "details": str(e),
        }, status_code=429)

    except Exception as e:
        message = str(e)
        lowered = message.lower()
        if "quota" in lowered or "resource_exhausted" in lowered or "429" in lowered:
            return JSONResponse({
                "error": "Gemini API quota exceeded. Please wait a minute and retry, or use a different API key/project with available quota.",
                "details": message,
            }, status_code=429)

        return JSONResponse({
            "error": message,
            "traceback": traceback.format_exc(),
        }, status_code=500)

@app.get("/download/{job_id}")
async def download(job_id: str, format: str = "dwg"):
    if format == "dwg":
        path = f"output/drawing_{job_id}.dwg"
        media_type = "application/acad"
        filename = f"cad_drawing_{job_id}.dwg"
    else:
        path = f"output/drawing_{job_id}.png"
        media_type = "image/png"
        filename = f"cad_drawing_{job_id}.png"
        
    if os.path.exists(path):
        return FileResponse(path=path, media_type=media_type, filename=filename)
    return JSONResponse({"error": "File not found"}, status_code=404)

@app.get("/health")
async def health():
    return {"status": "ok", "pipeline": "ready"}
