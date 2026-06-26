from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient

from pdf_editor.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def simple_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 72), "Hello World", fontsize=24)
    page.insert_text((72, 120), "Second line of text", fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def multipage_pdf_bytes() -> bytes:
    doc = fitz.open()
    for i in range(5):
        page = doc.new_page(width=612, height=792)
        page.insert_text((72, 72), f"Page {i + 1}", fontsize=24)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def uploaded_session(client, simple_pdf_bytes):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("test.pdf", simple_pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 201
    return response.json()
