import fitz
from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import Response

from pdf_editor.config import settings
from pdf_editor.models.document import PageInfo, SessionResponse
from pdf_editor.services.session_manager import session_manager

router = APIRouter()


@router.post("/upload", status_code=201)
async def upload_document(file: UploadFile) -> SessionResponse:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "File must be a PDF")

    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(413, "File too large")

    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception:
        raise HTTPException(400, "Invalid PDF file")

    pages = []
    for i in range(len(doc)):
        page = doc[i]
        pages.append(
            PageInfo(
                index=i,
                width=page.rect.width,
                height=page.rect.height,
                rotation=page.rotation,
            )
        )
    doc.close()

    session = session_manager.create_session(file.filename, content)

    return SessionResponse(
        session_id=session.session_id,
        file_name=session.file_name,
        page_count=len(pages),
        pages=pages,
    )


@router.get("/{session_id}")
async def get_document(session_id: str) -> SessionResponse:
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    doc = fitz.open(session.pdf_path)
    pages = []
    for i in range(len(doc)):
        page = doc[i]
        pages.append(
            PageInfo(
                index=i,
                width=page.rect.width,
                height=page.rect.height,
                rotation=page.rotation,
            )
        )
    doc.close()

    return SessionResponse(
        session_id=session.session_id,
        file_name=session.file_name,
        page_count=len(pages),
        pages=pages,
    )


@router.delete("/{session_id}", status_code=204)
async def delete_document(session_id: str) -> None:
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    session_manager.delete_session(session_id)


@router.get("/{session_id}/download")
async def download_document(session_id: str) -> Response:
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    pdf_path = session.modified_pdf_path or session.pdf_path
    return Response(
        content=pdf_path.read_bytes(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="edited_{session.file_name}"'
        },
    )
