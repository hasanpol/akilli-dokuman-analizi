"""SQLite bağlantısı ve şema kurulumu (F1.4).

Tek dosyalık veritabanı: data/app.db. Kurulum gerektirmez. Şema uygulama açılışında
oluşturulur (create_all), şema sürümü meta tablosunda tutulur.

Göç (F10.3): create_all yeni TABLOLARI kurar ama var olan tabloya yeni SÜTUN eklemez.
`_add_missing_columns` eski veritabanındaki tabloya eksik sütunları varsayılanlarıyla ekler;
böylece v2.0'da oluşturulmuş data/app.db açılışta kendiliğinden güncellenir, veri kaybolmaz.
"""

from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

SCHEMA_VERSION = "2"  # 1: v2.0 · 2: F10 (doküman biçimi, analizler)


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
    _add_missing_columns(engine)
    with Session(engine) as session, session.begin():
        session.merge(Meta(key="schema_version", value=SCHEMA_VERSION))


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    # expire_on_commit=False: commit sonrası nesnenin alanları okunabilir kalsın.
    return sessionmaker(bind=engine, expire_on_commit=False)


def _add_missing_columns(engine: Engine) -> None:
    """Modelde olup veritabanında olmayan sütunları ekler (yalnız ekler, hiçbir şey silmez)."""
    inspector = inspect(engine)
    with engine.begin() as connection:
        for table in Base.metadata.sorted_tables:
            if not inspector.has_table(table.name):
                continue
            present = {column["name"] for column in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in present:
                    continue
                kind = column.type.compile(dialect=engine.dialect)
                default = column.server_default
                clause = ""
                if default is not None:
                    value = str(getattr(default, "arg", ""))
                    clause = f" NOT NULL DEFAULT '{value}'"
                connection.execute(
                    text(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {kind}{clause}')
                )
