import fitz
import pytest
from fastapi.testclient import TestClient

from pdf_editor.main import app
from pdf_editor.models.operations import EditOperation, OperationType
from pdf_editor.services.pdf_extractor import extract_objects
from pdf_editor.services.pdf_modifier import apply_operations
from pdf_editor.services.session_manager import session_manager


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def text_session():
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 100), "Original Text", fontsize=16)
    page.insert_text((72, 150), "Second Block", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    session = session_manager.create_session("test.pdf", pdf_bytes)
    yield session
    session_manager.delete_session(session.session_id)


def test_delete_operation(text_session):
    objects = extract_objects(text_session, 0)
    target = [o for o in objects if o.text and "Original" in o.text.content][0]

    ops = [
        EditOperation(
            type=OperationType.DELETE,
            target_id=target.id,
            page_index=0,
            params={},
        )
    ]

    output_path = apply_operations(text_session, ops)
    doc = fitz.open(output_path)
    text = doc[0].get_text()
    doc.close()

    assert "Original" not in text
    assert "Second" in text


def test_add_text_operation(text_session):
    ops = [
        EditOperation(
            type=OperationType.ADD_TEXT,
            target_id=None,
            page_index=0,
            params={
                "content": "Added Text",
                "bbox": {"x": 72, "y": 200, "width": 200, "height": 20},
                "font_size": 14,
                "font_name": "helv",
                "color": [0, 0, 0],
            },
        )
    ]

    output_path = apply_operations(text_session, ops)
    doc = fitz.open(output_path)
    text = doc[0].get_text()
    doc.close()

    assert "Added Text" in text
    assert "Original" in text


def test_edit_text_operation(text_session):
    objects = extract_objects(text_session, 0)
    target = [o for o in objects if o.text and "Original" in o.text.content][0]

    ops = [
        EditOperation(
            type=OperationType.EDIT_TEXT,
            target_id=target.id,
            page_index=0,
            params={"new_content": "Modified Text"},
        )
    ]

    output_path = apply_operations(text_session, ops)
    doc = fitz.open(output_path)
    text = doc[0].get_text()
    doc.close()

    assert "Modified Text" in text
    assert "Original" not in text


def test_save_endpoint(client):
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 100), "Test Content", fontsize=16)
    pdf_bytes = doc.tobytes()
    doc.close()

    upload_resp = client.post(
        "/api/documents/upload",
        files={"file": ("test.pdf", pdf_bytes, "application/pdf")},
    )
    sid = upload_resp.json()["session_id"]

    objects_resp = client.get(f"/api/documents/{sid}/pages/0/objects")
    objects = objects_resp.json()

    save_resp = client.post(
        f"/api/documents/{sid}/save",
        json={
            "operations": [
                {
                    "type": "add_text",
                    "target_id": None,
                    "page_index": 0,
                    "params": {
                        "content": "New Content",
                        "bbox": {"x": 72, "y": 300, "width": 200, "height": 20},
                        "font_size": 12,
                        "font_name": "helv",
                        "color": [0, 0, 0],
                    },
                }
            ]
        },
    )
    assert save_resp.status_code == 200
    data = save_resp.json()
    assert "download_url" in data

    download_resp = client.get(f"/api/documents/{sid}/download")
    assert download_resp.status_code == 200
    assert download_resp.headers["content-type"] == "application/pdf"

    result_doc = fitz.open(stream=download_resp.content, filetype="pdf")
    text = result_doc[0].get_text()
    result_doc.close()

    assert "Test Content" in text
    assert "New Content" in text
