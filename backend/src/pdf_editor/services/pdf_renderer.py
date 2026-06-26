import fitz

from pdf_editor.services.session_manager import Session


def render_page(session: Session, page_index: int, scale: float = 2.0) -> bytes:
    cache_key = f"{page_index}:{scale}"
    if cache_key in session.render_cache:
        return session.render_cache[cache_key]

    doc = fitz.open(session.pdf_path)
    try:
        page = doc[page_index]
        mat = fitz.Matrix(scale, scale)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        png_bytes = pix.tobytes("png")
    finally:
        doc.close()

    session.render_cache[cache_key] = png_bytes
    return png_bytes


def render_thumbnail(
    session: Session, page_index: int, max_width: int = 150
) -> bytes:
    doc = fitz.open(session.pdf_path)
    try:
        page = doc[page_index]
        scale = max_width / page.rect.width
        mat = fitz.Matrix(scale, scale)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        return pix.tobytes("png")
    finally:
        doc.close()
