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


def test_api_generate_returns_svg_contract(monkeypatch, tmp_path):
    png_path = tmp_path / "drawing_mock.png"
    png_path.write_bytes(b"mock-png-bytes")

    def fake_run_generation(description, measurements):
        assert description == "desc"
        assert measurements == "meas"
        return (
            "abc12345",
            {
                "drawing_number": "BM-B-112",
                "component_type": "flange",
                "title": "Reference Flange",
                "standard": "ISO 2768-m",
            },
            None,
            str(png_path),
        )

    monkeypatch.setattr("web.app._run_generation", fake_run_generation)

    response = client.post("/api/generate", json={"description": "desc", "measurements": "meas"})

    assert response.status_code == 200
    data = response.json()
    assert data["svg"].startswith("<svg")
    assert "data:image/png;base64," in data["svg"]
    assert data["info"]["drawing_number"] == "BM-B-112"
    assert data["info"]["component_type"] == "flange"


def test_api_generate_empty_inputs_returns_400():
    response = client.post("/api/generate", json={"description": "", "measurements": ""})
    assert response.status_code == 400
    assert response.json()["error"] == "Both fields are required"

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
