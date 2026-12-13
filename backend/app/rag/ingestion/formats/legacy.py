"""Eski ve açık belge biçimleri (F10.2): .doc .rtf .odt → .docx, .ppt .odp → .pptx,
.xls .ods → .xlsx. Çeviriyi LibreOffice yapar (başsız, pencere açmadan).

LibreOffice isteğe bağlıdır (~350 MB). Kurulu değilse kullanıcıya iki yol söylenir: dosyayı
kendi programında yeni biçimle kaydetmek ya da LibreOffice'i kurmak. Çeviri geçici bir
klasörde, geçici bir LibreOffice profiliyle yapılır; böylece kullanıcının açık LibreOffice
penceresi varsa ona karışmaz.
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from app.core.errors import DocumentUnreadableError, LegacyFormatError

# eski uzantı → (çevrilecek biçim, kullanıcıya önerilecek ad)
LEGACY_TARGETS: dict[str, tuple[str, str]] = {
    ".doc": ("docx", "Word Belgesi (.docx)"),
    ".rtf": ("docx", "Word Belgesi (.docx)"),
    ".odt": ("docx", "Word Belgesi (.docx)"),
    ".ppt": ("pptx", "PowerPoint Sunusu (.pptx)"),
    ".odp": ("pptx", "PowerPoint Sunusu (.pptx)"),
    ".xls": ("xlsx", "Excel Çalışma Kitabı (.xlsx)"),
    ".ods": ("xlsx", "Excel Çalışma Kitabı (.xlsx)"),
}
TIMEOUT_SECONDS = 180


def find_soffice(configured: Path | None) -> Path | None:
    if configured is not None:
        return configured if configured.is_file() else None
    candidates = [
        Path(os.environ.get(var, "")) / "LibreOffice" / "program" / "soffice.exe"
        for var in ("ProgramFiles", "ProgramFiles(x86)")
        if os.environ.get(var)
    ]
    found = shutil.which("soffice")
    if found:
        candidates.append(Path(found))
    return next((c for c in candidates if c.is_file()), None)


def convert_legacy(data: bytes, extension: str, soffice_path: Path | None) -> tuple[bytes, str]:
    """Eski dosyayı yeni biçime çevirir. Dönen: (yeni dosyanın baytları, yeni uzantı)."""
    target, modern = LEGACY_TARGETS[extension]
    soffice = find_soffice(soffice_path)
    if soffice is None:
        raise LegacyFormatError(extension, modern, detail="soffice bulunamadı")
    with tempfile.TemporaryDirectory(prefix="ada-lo-") as tmp:
        folder = Path(tmp)
        source = folder / f"belge{extension}"
        source.write_bytes(data)
        profile = (folder / "profil").as_uri()
        command = [
            str(soffice),
            "--headless",
            "--norestore",
            "--nologo",
            f"-env:UserInstallation={profile}",
            "--convert-to",
            target,
            "--outdir",
            str(folder / "cikti"),
            str(source),
        ]
        try:
            subprocess.run(command, capture_output=True, timeout=TIMEOUT_SECONDS, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DocumentUnreadableError(detail=f"LibreOffice: {exc}") from exc
        result = folder / "cikti" / f"belge.{target}"
        if not result.is_file():
            raise DocumentUnreadableError(detail=f"LibreOffice {extension} → {target} çeviremedi")
        return result.read_bytes(), f".{target}"
