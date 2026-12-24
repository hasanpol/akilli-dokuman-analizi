"""Tablo deposu (F16.2): data/documents/<parmak_izi>.tables.db

Her Excel/CSV dokümanının satırları kendi küçük SQLite dosyasında durur: t0, t1 … tabloları
(satir, c0, c1 …) ve tabloların adı, sütun türleri, özeti (`tables_info`). Ayrı dosya olduğu için
doküman silinince `FileStore.delete` onu da siler; app.db büyümez, şeması değişmez.
"""

import json
import sqlite3
from collections.abc import Sequence
from contextlib import closing

from app.rag.tables.data import Table, TableInfo
from app.rag.tables.plan import Plan
from app.rag.tables.query import TableAnswer, run_plan
from app.storage.file_store import FileStore


class TableStore:
    def __init__(self, files: FileStore) -> None:
        self.files = files

    def save(self, document_id: str, tables: Sequence[Table]) -> None:
        target = self.files.tables_path(document_id)
        target.unlink(missing_ok=True)
        if not tables:
            return
        with closing(sqlite3.connect(target)) as connection, connection:
            connection.execute("CREATE TABLE tables_info (info TEXT NOT NULL)")
            for table in tables:
                info = table.info
                names = [f"c{i}" for i in range(len(info.columns))]
                connection.execute(f"CREATE TABLE t{info.index} (satir, {', '.join(names)})")
                marks = ", ".join("?" * (len(names) + 1))
                connection.executemany(
                    f"INSERT INTO t{info.index} VALUES ({marks})",
                    ([number, *values] for number, values in table.rows),
                )
                connection.execute(
                    "INSERT INTO tables_info VALUES (?)",
                    (json.dumps(info.to_dict(), ensure_ascii=False),),
                )

    def infos(self, document_id: str) -> list[TableInfo]:
        """Dokümanın sorgulanabilir tabloları; yoksa (PDF, kısa tablo, eski yükleme) boş."""
        if not self.files.tables_path(document_id).exists():
            return []
        with closing(self._open(document_id)) as connection:
            rows = connection.execute("SELECT info FROM tables_info").fetchall()
        return [TableInfo.from_dict(json.loads(r[0])) for r in rows]

    def run(self, document_id: str, plan: Plan) -> TableAnswer:
        with closing(self._open(document_id)) as connection:
            return run_plan(connection, plan)

    def _open(self, document_id: str) -> sqlite3.Connection:
        """Salt okunur bağlantı: soru cevaplanırken veri değiştirilemez."""
        uri = self.files.tables_path(document_id).resolve().as_uri() + "?mode=ro"
        return sqlite3.connect(uri, uri=True)
