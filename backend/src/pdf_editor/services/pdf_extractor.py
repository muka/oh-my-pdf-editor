import re
import uuid

import fitz

from pdf_editor.models.objects import (
    BBox,
    DrawingProperties,
    ImageProperties,
    PDFObject,
    PathItem,
    TextProperties,
)
from pdf_editor.services.session_manager import Session


def extract_objects(session: Session, page_index: int) -> list[PDFObject]:
    if page_index in session.objects_cache:
        return session.objects_cache[page_index]

    doc = fitz.open(session.pdf_path)
    try:
        page = doc[page_index]
        ref_pix = _compute_effective_opacity(page)
        objects: list[PDFObject] = []
        objects.extend(_extract_drawings(page, page_index, ref_pix))
        objects.extend(_extract_images(doc, page, page_index, session))
        objects.extend(_extract_text_spans(page, page_index))
        objects.sort(key=lambda o: o.seqno)
        session.objects_cache[page_index] = objects
        return objects
    finally:
        doc.close()


def _compute_effective_opacity(page: fitz.Page) -> "fitz.Pixmap":
    """Render page at 1x for pixel-sampling opacity computation."""
    return page.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False)


def _infer_opacity_from_pixel(
    pix: "fitz.Pixmap",
    fill_rgb: list[float],
    bbox: "fitz.Rect",
) -> float:
    """Infer effective opacity by sampling a 3x3 grid and taking the median.

    Median is robust to both dark overlapping content (inflates opacity)
    and white shapes on top (deflates opacity).
    """
    fill_255 = [c * 255.0 for c in fill_rgb]
    w, h = bbox.width, bbox.height
    alphas: list[float] = []

    for fx in (0.2, 0.5, 0.8):
        for fy in (0.2, 0.5, 0.8):
            sx = int(bbox.x0 + w * fx)
            sy = int(bbox.y0 + h * fy)
            if not (0 <= sx < pix.width and 0 <= sy < pix.height):
                continue
            actual = pix.pixel(sx, sy)
            diffs = []
            for ch in range(3):
                delta = fill_255[ch] - 255.0
                if abs(delta) < 5:
                    continue
                a = (actual[ch] - 255.0) / delta
                diffs.append(max(0.0, min(1.0, a)))
            if diffs:
                alphas.append(sum(diffs) / len(diffs))

    if not alphas:
        return 1.0

    alphas.sort()
    median = alphas[len(alphas) // 2]
    return max(0.0, min(1.0, round(median * 20) / 20))


def _extract_drawings(
    page: fitz.Page, page_index: int, ref_pix: "fitz.Pixmap"
) -> list[PDFObject]:
    objects: list[PDFObject] = []

    for drawing in page.get_drawings():
        items = drawing.get("items", [])
        if not items:
            continue

        rect = drawing.get("rect")
        if rect is None:
            continue
        rect = fitz.Rect(rect)
        if rect.is_empty or rect.is_infinite:
            continue

        path_items: list[PathItem] = []
        for item in items:
            op = item[0]
            if op == "re":
                r = fitz.Rect(item[1])
                path_items.append(PathItem(
                    op="re",
                    points=[[r.x0, r.y0, r.width, r.height]],
                ))
            elif op == "l":
                path_items.append(PathItem(
                    op="l",
                    points=[[p.x, p.y] for p in item[1:]],
                ))
            elif op == "c":
                path_items.append(PathItem(
                    op="c",
                    points=[[p.x, p.y] for p in item[1:]],
                ))
            elif op == "qu":
                q = item[1]
                path_items.append(PathItem(
                    op="qu",
                    points=[[q.ul.x, q.ul.y], [q.ur.x, q.ur.y],
                            [q.lr.x, q.lr.y], [q.ll.x, q.ll.y]],
                ))

        if not path_items:
            continue

        fill_color = _color_tuple(drawing.get("fill"))
        stroke_color = _color_tuple(drawing.get("color"))
        close_path = drawing.get("closePath")
        if not isinstance(close_path, bool):
            close_path = fill_color is not None

        seqno = drawing.get("seqno", 0)
        fill_opacity = _safe_float(drawing.get("fill_opacity"), 1.0)
        stroke_opacity = _safe_float(drawing.get("stroke_opacity"), 1.0)

        if fill_color and rect.width > 3 and rect.height > 3:
            inferred = _infer_opacity_from_pixel(ref_pix, fill_color, rect)
            if inferred < fill_opacity:
                fill_opacity = inferred
                stroke_opacity = min(stroke_opacity, inferred)

        objects.append(PDFObject(
            id=uuid.uuid4().hex[:12],
            type="drawing",
            page_index=page_index,
            bbox=BBox(x=rect.x0, y=rect.y0, width=rect.width, height=rect.height),
            seqno=seqno,
            drawing=DrawingProperties(
                items=path_items,
                fill=fill_color,
                stroke=stroke_color,
                stroke_width=_safe_float(drawing.get("width"), 0),
                fill_opacity=fill_opacity,
                stroke_opacity=stroke_opacity,
                line_cap=_safe_int(drawing.get("lineCap")),
                line_join=_safe_int(drawing.get("lineJoin")),
                dashes=str(drawing.get("dashes")) if drawing.get("dashes") else None,
                closePath=close_path,
            ),
        ))

    return objects


def _extract_text_spans(page: fitz.Page, page_index: int) -> list[PDFObject]:
    objects: list[PDFObject] = []
    text_dict = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
    seq = 100000

    for block in text_dict.get("blocks", []):
        if block.get("type") != 0:
            continue

        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text = span.get("text", "").strip()
                if not text:
                    continue

                bbox_raw = span["bbox"]
                flags = span.get("flags", 0)
                seq += 1

                objects.append(
                    PDFObject(
                        id=uuid.uuid4().hex[:12],
                        type="text",
                        page_index=page_index,
                        bbox=BBox(
                            x=bbox_raw[0],
                            y=bbox_raw[1],
                            width=bbox_raw[2] - bbox_raw[0],
                            height=bbox_raw[3] - bbox_raw[1],
                        ),
                        seqno=seq,
                        text=TextProperties(
                            content=text,
                            font_name=span.get("font", "helv"),
                            font_size=span.get("size", 12.0),
                            color=_int_to_rgb(span.get("color", 0)),
                            bold=bool(flags & 2**4),
                            italic=bool(flags & 2**1),
                        ),
                    )
                )

    return objects


def _extract_images(
    doc: fitz.Document, page: fitz.Page, page_index: int, session: Session
) -> list[PDFObject]:
    objects: list[PDFObject] = []

    for img_info in page.get_images(full=True):
        xref = img_info[0]
        try:
            img_bbox = page.get_image_bbox(img_info)
        except Exception:
            continue

        if img_bbox.is_empty or img_bbox.is_infinite:
            continue

        obj_id = uuid.uuid4().hex[:12]

        try:
            pix = fitz.Pixmap(doc, xref)
            if pix.alpha:
                pix = fitz.Pixmap(fitz.csRGB, pix)
            img_bytes = pix.tobytes("png")
            img_path = session.session_dir / f"img_{obj_id}.png"
            img_path.write_bytes(img_bytes)
        except Exception:
            continue

        objects.append(
            PDFObject(
                id=obj_id,
                type="image",
                page_index=page_index,
                bbox=BBox(
                    x=img_bbox.x0,
                    y=img_bbox.y0,
                    width=img_bbox.width,
                    height=img_bbox.height,
                ),
                seqno=50000,
                image=ImageProperties(
                    image_url=f"/api/documents/{session.session_id}/images/{obj_id}",
                    original_width=img_bbox.width,
                    original_height=img_bbox.height,
                ),
            )
        )

    return objects


def _int_to_rgb(color_int: int) -> list[float]:
    r = ((color_int >> 16) & 0xFF) / 255.0
    g = ((color_int >> 8) & 0xFF) / 255.0
    b = (color_int & 0xFF) / 255.0
    return [r, g, b]


def _color_tuple(color) -> list[float] | None:
    if color is None:
        return None
    if isinstance(color, (list, tuple)):
        return [float(c) for c in color]
    return None


def _safe_int(val, default: int = 0) -> int:
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        return int(val)
    if isinstance(val, (list, tuple)):
        return int(val[0]) if val else default
    return default


def _safe_float(val, default: float = 0.0) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, (list, tuple)):
        return float(val[0]) if val else default
    return default
