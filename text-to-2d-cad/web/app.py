from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uuid, os, traceback

from main import run_pipeline

app = FastAPI(title="Text to 2D CAD")

os.makedirs("web/templates", exist_ok=True)
os.makedirs("web/static", exist_ok=True)
os.makedirs("output", exist_ok=True)

templates = Jinja2Templates(directory="web/templates")
app.mount("/static",  StaticFiles(directory="web/static"),  name="static")
app.mount("/outputs", StaticFiles(directory="output"),       name="outputs")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={"result": None, "error": None})

@app.post("/generate")
async def generate(
    request: Request,
    description:  str = Form(...),
    measurements: str = Form(...)
):
    if not description.strip() or not measurements.strip():
        return JSONResponse(
            {"error": "Both fields are required"},
            status_code=400
        )

    job_id = str(uuid.uuid4())[:8]
    output_path = f"output/drawing_{job_id}.png"

    try:
        from main import run_pipeline
        cad_json, dwg_path = run_pipeline(
            description, measurements, output_path
        )

        dwg_url = None
        if dwg_path and os.path.exists(dwg_path):
            dwg_filename = os.path.basename(dwg_path)
            dwg_url = f"/outputs/{dwg_filename}"

        return JSONResponse({
            "success": True,
            "image_url":      f"/outputs/drawing_{job_id}.png",
            "dwg_url":        dwg_url,
            "job_id":         job_id,
            "component_type": cad_json.get("component_type","unknown"),
            "drawing_number": cad_json.get("drawing_number","unknown"),
            "title":          cad_json.get("title","unknown"),
        })

    except Exception as e:
        import traceback
        return JSONResponse({
            "success": False,
            "error":     str(e),
            "traceback": traceback.format_exc()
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
