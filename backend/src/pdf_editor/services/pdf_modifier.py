from pathlib import Path

import fitz

from pdf_editor.models.objects import BBox
from pdf_editor.models.operations import EditOperation, OperationType
from pdf_editor.services.session_manager import Session


def apply_operations(
    session: Session,
    operations: list[EditOperation],
) -> Path:
    doc = fitz.open(session.pdf_path)

    ops_by_page: dict[int, list[EditOperation]] = {}
    for op in operations:
        ops_by_page.setdefault(op.page_index, []).append(op)

    object_cache = _build_object_cache(doc)

    for page_index, page_ops in ops_by_page.items():
        if page_index >= len(doc):
            continue
        page = doc[page_index]
        _apply_page_operations(page, page_ops, object_cache, session)

    output_path = session.session_dir / f"modified_{session.file_name}"
    doc.save(str(output_path))
    doc.close()

    session.modified_pdf_path = output_path
    session.render_cache.clear()

    return output_path


def _build_object_cache(doc: fitz.Document) -> dict:
    from pdf_editor.services.pdf_extractor import extract_objects
    from pdf_editor.services.session_manager import Session

    cache: dict[str, dict] = {}
    return cache


def _apply_page_operations(
    page: fitz.Page,
    operations: list[EditOperation],
    object_cache: dict,
    session: Session,
) -> None:
    from pdf_editor.services.pdf_extractor import extract_objects

    page_objects = extract_objects(session, page.number)
    obj_map = {obj.id: obj for obj in page_objects}

    redact_ops: list[EditOperation] = []
    insert_ops: list[EditOperation] = []

    for op in operations:
        if op.type == OperationType.DELETE:
            redact_ops.append(op)
        elif op.type in (
            OperationType.MOVE,
            OperationType.EDIT_TEXT,
            OperationType.CHANGE_STYLE,
            OperationType.RESIZE,
        ):
            redact_ops.append(op)
            insert_ops.append(op)
        elif op.type in (OperationType.ADD_TEXT, OperationType.ADD_IMAGE):
            insert_ops.append(op)

    for op in redact_ops:
        if not op.target_id or op.target_id not in obj_map:
            continue
        obj = obj_map[op.target_id]
        rect = fitz.Rect(
            obj.bbox.x,
            obj.bbox.y,
            obj.bbox.x + obj.bbox.width,
            obj.bbox.y + obj.bbox.height,
        )
        page.add_redact_annot(rect)

    if redact_ops:
        page.apply_redactions()

    for op in insert_ops:
        _apply_insert(page, op, obj_map, session)


def _map_font_name(name: str) -> str:
    lower = name.lower()
    if "courier" in lower or "mono" in lower or lower == "cour":
        return "cour"
    if "times" in lower or "serif" in lower or lower == "tiro":
        return "tiro"
    return "helv"


def _apply_insert(page: fitz.Page, op: EditOperation, obj_map: dict, session: Session) -> None:
    params = op.params

    if op.type == OperationType.MOVE:
        obj = obj_map.get(op.target_id or "")
        if not obj or not obj.text:
            return
        new_x = params.get("new_x", obj.bbox.x)
        new_y = params.get("new_y", obj.bbox.y)
        point = fitz.Point(new_x, new_y + obj.bbox.height)
        fontname = _map_font_name(params.get("font_name", obj.text.font_name))
        page.insert_text(
            point,
            obj.text.content,
            fontname=fontname,
            fontsize=obj.text.font_size,
            color=tuple(obj.text.color),
        )

    elif op.type == OperationType.EDIT_TEXT:
        obj = obj_map.get(op.target_id or "")
        if not obj or not obj.text:
            return
        new_content = params.get("new_content", obj.text.content)
        point = fitz.Point(obj.bbox.x, obj.bbox.y + obj.bbox.height)
        fontname = _map_font_name(obj.text.font_name)
        page.insert_text(
            point,
            new_content,
            fontname=fontname,
            fontsize=obj.text.font_size,
            color=tuple(obj.text.color),
        )

    elif op.type == OperationType.CHANGE_STYLE:
        obj = obj_map.get(op.target_id or "")
        if not obj or not obj.text:
            return
        font_size = params.get("font_size", obj.text.font_size)
        color = params.get("color", obj.text.color)
        fontname = _map_font_name(params.get("font_name", obj.text.font_name))
        point = fitz.Point(obj.bbox.x, obj.bbox.y + obj.bbox.height)
        page.insert_text(
            point,
            obj.text.content,
            fontname=fontname,
            fontsize=font_size,
            color=tuple(color),
        )

    elif op.type == OperationType.RESIZE:
        obj = obj_map.get(op.target_id or "")
        if not obj or not obj.text:
            return
        new_bbox = params.get("new_bbox", {})
        x = new_bbox.get("x", obj.bbox.x)
        y = new_bbox.get("y", obj.bbox.y)
        h = new_bbox.get("height", obj.bbox.height)
        point = fitz.Point(x, y + h)
        fontname = _map_font_name(obj.text.font_name)
        page.insert_text(
            point,
            obj.text.content,
            fontname=fontname,
            fontsize=obj.text.font_size,
            color=tuple(obj.text.color),
        )

    elif op.type == OperationType.ADD_TEXT:
        bbox = params.get("bbox", {})
        x = bbox.get("x", 72)
        y = bbox.get("y", 72)
        h = bbox.get("height", 20)
        content = params.get("content", "")
        font_size = params.get("font_size", 12)
        font_name = params.get("font_name", "helv")
        color = params.get("color", [0, 0, 0])
        fontname = _map_font_name(font_name)
        point = fitz.Point(x, y + h)
        page.insert_text(
            point,
            content,
            fontname=fontname,
            fontsize=font_size,
            color=tuple(color),
        )

    elif op.type == OperationType.ADD_IMAGE:
        image_id = params.get("image_id", "")
        bbox = params.get("bbox", {})
        img_path = session.session_dir / f"upload_{image_id}.png"
        if not img_path.exists():
            img_path = session.session_dir / f"upload_{image_id}"
            if not img_path.exists():
                return
        rect = fitz.Rect(
            bbox.get("x", 0),
            bbox.get("y", 0),
            bbox.get("x", 0) + bbox.get("width", 100),
            bbox.get("y", 0) + bbox.get("height", 100),
        )
        page.insert_image(rect, filename=str(img_path))
