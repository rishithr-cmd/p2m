from fastapi.testclient import TestClient
from web.app import app
import os

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "pipeline": "ready"}

def test_home_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "TEXT TO 2D CAD" in response.text

def test_generate_empty_inputs_returns_400():
    response = client.post("/generate", data={"description": "", "measurements": ""})
    assert response.status_code == 400

def test_generate_with_flange_input():
    from examples.flange_input import DESCRIPTION, MEASUREMENTS
    response = client.post("/generate", data={
        "description": DESCRIPTION,
        "measurements": MEASUREMENTS
    })
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert ".png" in data["image_url"]
    job_id = data["job_id"]
    
    file_path = f"output/drawing_{job_id}.png"
    assert os.path.exists(file_path)

def test_download_endpoint():
    from examples.flange_input import DESCRIPTION, MEASUREMENTS
    resp = client.post("/generate", data={
        "description": DESCRIPTION,
        "measurements": MEASUREMENTS
    })
    job_id = resp.json()["job_id"]
    
    response = client.get(f"/download/{job_id}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
