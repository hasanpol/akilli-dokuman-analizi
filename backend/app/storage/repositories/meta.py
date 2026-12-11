"""Anahtar-değer deposu (F1.4): schema_version, index_version gibi tekil değerler."""

from sqlalchemy.orm import Session, sessionmaker

from app.storage.models import Meta


class MetaRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def get(self, key: str) -> str | None:
        with self._sessions() as session:
            row = session.get(Meta, key)
            return row.value if row else None

    def set(self, key: str, value: str) -> None:
        with self._sessions() as session, session.begin():
            session.merge(Meta(key=key, value=value))
