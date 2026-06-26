import fitz
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, Response

from pdf_editor.models.objects import PDFObject
from pdf_editor.services.pdf_extractor import extract_objects
from pdf_editor.services.pdf_renderer import render_page, render_thumbnail
from pdf_editor.services.session_manager import session_manager

router = APIRouter()


def _validate_page_index(session_id: str, page_index: int):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    doc = fitz.open(session.pdf_path)
    page_count = len(doc)
    doc.close()

    if page_index < 0 or page_index >= page_count:
        raise HTTPException(404, f"Page {page_index} not found")

    return session


@router.get("/{session_id}/pages/{page_index}/render")
async def get_page_render(
    session_id: str,
    page_index: int,
    scale: float = Query(default=2.0, ge=0.1, le=10.0),
) -> Response:
    session = _validate_page_index(session_id, page_index)
    png_bytes = render_page(session, page_index, scale)
    return Response(content=png_bytes, media_type="image/png")


@router.get("/{session_id}/pages/{page_index}/thumbnail")
async def get_page_thumbnail(
    session_id: str,
    page_index: int,
    max_width: int = Query(default=150, ge=50, le=500),
) -> Response:
    session = _validate_page_index(session_id, page_index)
    png_bytes = render_thumbnail(session, page_index, max_width)
    return Response(content=png_bytes, media_type="image/png")


@router.get("/{session_id}/pages/{page_index}/objects")
async def get_page_objects(
    session_id: str, page_index: int
) -> list[PDFObject]:
    session = _validate_page_index(session_id, page_index)
    return extract_objects(session, page_index)


@router.get("/{session_id}/images/{image_id}")
async def get_extracted_image(session_id: str, image_id: str) -> Response:
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    img_path = session.session_dir / f"img_{image_id}.png"
    if not img_path.exists():
        raise HTTPException(404, "Image not found")

    return FileResponse(img_path, media_type="image/png")
