import pytest
import os
import ezdxf
from main import run_pipeline
from examples.flange_input import DESCRIPTION, MEASUREMENTS
from fastapi.testclient import TestClient
from web.app import app

client = TestClient(app)

@pytest.fixture(scope="module")
def dwg_file():
    output_path = "output/drawing_test.png"
    if os.path.exists(output_path):
        os.remove(output_path)
    dwg_path = output_path.replace(".png", ".dwg")
    if os.path.exists(dwg_path):
        os.remove(dwg_path)
        
    parsed, generated_dwg_path = run_pipeline(DESCRIPTION, MEASUREMENTS, output_path)
    return generated_dwg_path

def test_dwg_file_created(dwg_file):
    assert os.path.exists(dwg_file)
    assert os.path.getsize(dwg_file) > 10000

def test_dwg_opens_with_ezdxf(dwg_file):
    doc = ezdxf.readfile(dwg_file)
    assert doc is not None

def test_dwg_has_correct_layers(dwg_file):
    doc = ezdxf.readfile(dwg_file)
    layers = [layer.dxf.name for layer in doc.layers]
    assert "VISIBLE" in layers
    assert "CENTER" in layers
    assert "DIMENSION" in layers
    assert "HATCH" in layers
    assert "TITLE_BLOCK" in layers

def test_dwg_has_entities(dwg_file):
    doc = ezdxf.readfile(dwg_file)
    msp = doc.modelspace()
    assert len(list(msp)) > 50

def test_dwg_has_text_entities(dwg_file):
    doc = ezdxf.readfile(dwg_file)
    msp = doc.modelspace()
    has_text = any(e.dxftype() == "TEXT" for e in msp)
    assert has_text

def test_dwg_has_hatch_entities(dwg_file):
    doc = ezdxf.readfile(dwg_file)
    msp = doc.modelspace()
    has_hatch = any(e.dxftype() == "HATCH" for e in msp)
    assert has_hatch

def test_download_dwg_endpoint():
    resp = client.post("/generate", data={
        "description": DESCRIPTION,
        "measurements": MEASUREMENTS
    })
    job_id = resp.json()["job_id"]
    
    response = client.get(f"/download/{job_id}?format=dwg")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/acad"
