from pydantic import BaseModel


class BBox(BaseModel):
    x: float
    y: float
    width: float
    height: float


class TextProperties(BaseModel):
    content: str
    font_name: str
    font_size: float
    color: list[float]
    bold: bool = False
    italic: bool = False


class ImageProperties(BaseModel):
    image_url: str
    original_width: float
    original_height: float


class PathItem(BaseModel):
    op: str
    points: list[list[float]]


class DrawingProperties(BaseModel):
    items: list[PathItem]
    fill: list[float] | None = None
    stroke: list[float] | None = None
    stroke_width: float = 1.0
    stroke_opacity: float = 1.0
    fill_opacity: float = 1.0
    line_cap: int = 0
    line_join: int = 0
    dashes: str | None = None
    closePath: bool = False


class PDFObject(BaseModel):
    id: str
    type: str
    page_index: int
    bbox: BBox
    seqno: int = 0
    text: TextProperties | None = None
    image: ImageProperties | None = None
    drawing: DrawingProperties | None = None
