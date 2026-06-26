from enum import Enum

from pydantic import BaseModel

from pdf_editor.models.objects import BBox


class OperationType(str, Enum):
    MOVE = "move"
    RESIZE = "resize"
    EDIT_TEXT = "edit_text"
    CHANGE_STYLE = "change_style"
    ADD_TEXT = "add_text"
    ADD_IMAGE = "add_image"
    DELETE = "delete"


class EditOperation(BaseModel):
    type: OperationType
    target_id: str | None = None
    page_index: int
    params: dict


class SaveRequest(BaseModel):
    operations: list[EditOperation]


class SaveResponse(BaseModel):
    download_url: str
    page_count: int
