"""PDF dosya deposu (F1.4): data/documents/<parmak_izi>.pdf

Önizleme ve sayfa metni için yüklenen PDF'in kopyası saklanır.
Kimlik yalnızca 16 karakterlik onaltılık (hex) parmak izi olabilir; böylece dışarıdan gelen
bir kimlikle ("../../x" gibi) klasör dışına dosya yazılamaz.
"""

import re
from pathlib import Path

from app.core.errors import DocumentNotFoundError

_VALID_ID = re.compile(r"[0-9a-f]{16}")


class FileStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, document_id: str) -> Path:
        if not _VALID_ID.fullmatch(document_id):
            raise ValueError(f"Geçersiz doküman kimliği: {document_id!r}")
        return self.root / f"{document_id}.pdf"

    def save(self, document_id: str, data: bytes) -> Path:
        target = self.path(document_id)
        target.write_bytes(data)
        return target

    def read(self, document_id: str) -> bytes:
        target = self.path(document_id)
        if not target.exists():
            raise DocumentNotFoundError(detail=str(target))
        return target.read_bytes()

    def exists(self, document_id: str) -> bool:
        return self.path(document_id).exists()

    def delete(self, document_id: str) -> None:
        self.path(document_id).unlink(missing_ok=True)
