from pathlib import Path
from tempfile import gettempdir

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    upload_dir: Path = Path(gettempdir()) / "pdf-editor-uploads"
    session_ttl_seconds: int = 3600
    max_upload_size_mb: int = 100
    cors_origins: list[str] = ["http://localhost:5173"]

    model_config = {"env_prefix": "PDF_EDITOR_"}


settings = Settings()
