from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from pdf_editor.config import settings
from pdf_editor.routers import documents, operations, pages
from pdf_editor.services.session_manager import session_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    yield
    session_manager.cleanup_all()


app = FastAPI(title="PDF Editor", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router, prefix="/api/documents")
app.include_router(pages.router, prefix="/api/documents")
app.include_router(operations.router, prefix="/api/documents")
