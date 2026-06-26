def test_upload_pdf(client, simple_pdf_bytes):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("test.pdf", simple_pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["file_name"] == "test.pdf"
    assert data["page_count"] == 1
    assert len(data["pages"]) == 1
    assert data["pages"][0]["width"] == 612.0
    assert data["pages"][0]["height"] == 792.0


def test_upload_rejects_non_pdf(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("test.txt", b"not a pdf", "text/plain")},
    )
    assert response.status_code == 400


def test_get_document(client, uploaded_session):
    sid = uploaded_session["session_id"]
    response = client.get(f"/api/documents/{sid}")
    assert response.status_code == 200
    assert response.json()["page_count"] == 1


def test_get_document_not_found(client):
    response = client.get("/api/documents/nonexistent")
    assert response.status_code == 404


def test_render_page(client, uploaded_session):
    sid = uploaded_session["session_id"]
    response = client.get(f"/api/documents/{sid}/pages/0/render?scale=1.0")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert len(response.content) > 100


def test_render_page_invalid_index(client, uploaded_session):
    sid = uploaded_session["session_id"]
    response = client.get(f"/api/documents/{sid}/pages/5/render")
    assert response.status_code == 404


def test_thumbnail(client, uploaded_session):
    sid = uploaded_session["session_id"]
    response = client.get(f"/api/documents/{sid}/pages/0/thumbnail?max_width=100")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"


def test_extract_objects(client, uploaded_session):
    sid = uploaded_session["session_id"]
    response = client.get(f"/api/documents/{sid}/pages/0/objects")
    assert response.status_code == 200
    objects = response.json()
    assert len(objects) >= 2
    texts = [o for o in objects if o["type"] == "text"]
    assert any("Hello World" in t["text"]["content"] for t in texts)
    assert any("Second line" in t["text"]["content"] for t in texts)


def test_multipage_upload(client, multipage_pdf_bytes):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("multi.pdf", multipage_pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["page_count"] == 5
    assert len(data["pages"]) == 5


def test_delete_session(client, uploaded_session):
    sid = uploaded_session["session_id"]
    response = client.delete(f"/api/documents/{sid}")
    assert response.status_code == 204
    response = client.get(f"/api/documents/{sid}")
    assert response.status_code == 404


def test_download(client, uploaded_session):
    sid = uploaded_session["session_id"]
    response = client.get(f"/api/documents/{sid}/download")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert len(response.content) > 100
