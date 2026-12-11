
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app


def test_application_loads():
    assert app is not None


def test_openapi_schema_contains_documentation():
    schema = app.openapi()
    assert "paths" in schema
    assert "openapi" in schema


def test_required_api_routes_are_registered():
    paths = app.openapi()["paths"]

    assert any("syllabus" in path for path in paths)
    assert any("pyq" in path for path in paths)
    assert any("academics" in path for path in paths)
