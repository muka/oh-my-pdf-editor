from pydantic import BaseModel


class PageInfo(BaseModel):
    index: int
    width: float
    height: float
    rotation: int


class SessionResponse(BaseModel):
    session_id: str
    file_name: str
    page_count: int
    pages: list[PageInfo]
