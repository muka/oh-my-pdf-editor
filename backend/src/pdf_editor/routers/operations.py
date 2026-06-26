import uuid

from fastapi import APIRouter, HTTPException, UploadFile

from pdf_editor.models.operations import SaveRequest, SaveResponse
from pdf_editor.services.pdf_modifier import apply_operations
from pdf_editor.services.session_manager import session_manager

router = APIRouter()


@router.post("/{session_id}/save")
async def save_document(session_id: str, request: SaveRequest) -> SaveResponse:
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    try:
        apply_operations(session, request.operations)
    except Exception as e:
        raise HTTPException(500, f"Failed to apply operations: {e}")

    import fitz

    doc = fitz.open(session.modified_pdf_path)
    page_count = len(doc)
    doc.close()

    return SaveResponse(
        download_url=f"/api/documents/{session_id}/download",
        page_count=page_count,
    )


@router.post("/{session_id}/images", status_code=201)
async def upload_image(session_id: str, file: UploadFile) -> dict:
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "File must be an image")

    content = await file.read()
    image_id = uuid.uuid4().hex[:12]

    ext = ""
    if file.filename:
        ext = "." + file.filename.rsplit(".", 1)[-1] if "." in file.filename else ""
    img_path = session.session_dir / f"upload_{image_id}{ext}"
    img_path.write_bytes(content)

    also_path = session.session_dir / f"upload_{image_id}"
    if not also_path.exists():
        also_path.write_bytes(content)

    return {
        "image_id": image_id,
        "image_url": f"/api/documents/{session_id}/uploads/{image_id}",
    }


@router.get("/{session_id}/uploads/{image_id}")
async def get_uploaded_image(session_id: str, image_id: str):
    from fastapi.responses import FileResponse

    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    for path in session.session_dir.iterdir():
        if path.name.startswith(f"upload_{image_id}"):
            return FileResponse(path)

    raise HTTPException(404, "Image not found")
