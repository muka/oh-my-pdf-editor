from pdf_editor.models.objects import BBox


def pdf_to_canvas(bbox: BBox, page_height: float, scale: float) -> BBox:
    """PyMuPDF dict coordinates are top-left origin, same as canvas. Just scale."""
    return BBox(
        x=bbox.x * scale,
        y=bbox.y * scale,
        width=bbox.width * scale,
        height=bbox.height * scale,
    )


def canvas_to_pdf(bbox: BBox, page_height: float, scale: float) -> BBox:
    return BBox(
        x=bbox.x / scale,
        y=bbox.y / scale,
        width=bbox.width / scale,
        height=bbox.height / scale,
    )
