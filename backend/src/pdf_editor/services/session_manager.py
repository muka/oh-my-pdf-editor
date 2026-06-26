import shutil
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from pdf_editor.config import settings


@dataclass
class Session:
    session_id: str
    file_name: str
    pdf_path: Path
    created_at: float
    session_dir: Path
    modified_pdf_path: Path | None = None
    render_cache: dict[str, bytes] = field(default_factory=dict)
    objects_cache: dict[int, list] = field(default_factory=dict)


class SessionManager:
    def __init__(self):
        self._sessions: dict[str, Session] = {}

    def create_session(self, file_name: str, pdf_bytes: bytes) -> Session:
        session_id = uuid.uuid4().hex[:12]
        session_dir = settings.upload_dir / session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        pdf_path = session_dir / file_name
        pdf_path.write_bytes(pdf_bytes)

        session = Session(
            session_id=session_id,
            file_name=file_name,
            pdf_path=pdf_path,
            created_at=time.time(),
            session_dir=session_dir,
        )
        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Session | None:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        if time.time() - session.created_at > settings.session_ttl_seconds:
            self.delete_session(session_id)
            return None
        return session

    def delete_session(self, session_id: str) -> None:
        session = self._sessions.pop(session_id, None)
        if session and session.session_dir.exists():
            shutil.rmtree(session.session_dir, ignore_errors=True)

    def cleanup_expired(self) -> None:
        now = time.time()
        expired = [
            sid
            for sid, s in self._sessions.items()
            if now - s.created_at > settings.session_ttl_seconds
        ]
        for sid in expired:
            self.delete_session(sid)

    def cleanup_all(self) -> None:
        for sid in list(self._sessions):
            self.delete_session(sid)


session_manager = SessionManager()
