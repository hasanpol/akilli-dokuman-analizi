"""SQLite bağlantısı ve şema kurulumu (F1.4).

Tek dosyalık veritabanı: data/app.db. Kurulum gerektirmez. Şema uygulama açılışında
oluşturulur (create_all), şema sürümü meta tablosunda tutulur.
"""

from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

SCHEMA_VERSION = "1"


class Base(DeclarativeBase):
    """Bütün ORM tablolarının atası."""


def create_db_engine(db_path: Path) -> Engine:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        # API, istekleri farklı iş parçacıklarında işleyebilir; her işlem kendi oturumunu açar.
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")  # sohbet silinince mesajları da silinsin
        cursor.execute("PRAGMA journal_mode=WAL")  # okuma ve yazma birbirini daha az bekler
        cursor.close()

    return engine


def init_db(engine: Engine) -> None:
    """Tabloları (yoksa) oluşturur ve şema sürümünü yazar."""
    from app.storage import models  # noqa: F401  (tabloların Base'e kaydolması için)
    from app.storage.models import Meta

    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        session.merge(Meta(key="schema_version", value=SCHEMA_VERSION))


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    # expire_on_commit=False: commit sonrası nesnenin alanları okunabilir kalsın.
    return sessionmaker(bind=engine, expire_on_commit=False)
