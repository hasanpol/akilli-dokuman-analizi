"""ÇÜ mevzuat belgeleri (Faz 13): indirme ve okunabilirlik denetimi.

Hocanın 116 senaryoluk testi Çukurova Üniversitesi mevzuatı üzerinde yapılır. Bu betik o
belgeleri hazırlar:

  download  Genel Sekreterlik'in personel ve öğrenci mevzuatı sayfalarındaki PDF'leri
            eval/datasets/mevzuat/ altına indirir. Dosya adı belgenin başlığıdır; uygulama
            kaynak gösterirken bu adı yazar. Adres, özet (SHA-256) ve tarih manifest.csv'ye
            yazılır. PDF'ler git'e girmez, bu listeyle yeniden indirilir.
  check     Her PDF'i uygulamanın kendi okuma hattından (convert) geçirir: kaç sayfa, kaçı
            OCR ile okundu, kaç karakter, kaç "Madde". Sonuç okunabilirlik.csv'ye yazılır.

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.mevzuat download
  backend\\.venv\\Scripts\\python -m eval.runners.mevzuat check
"""

import argparse
import hashlib
import re
import sys
from collections.abc import Sequence
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import httpx

from app.core.config import Settings
from app.core.errors import AppError
from app.rag.ingestion.formats import convert
from app.services.ingestion import convert_options
from eval.common import DATASETS_DIR, read_csv, write_csv

MEVZUAT_DIR = DATASETS_DIR / "mevzuat"
MANIFEST = MEVZUAT_DIR / "manifest.csv"
READABILITY = MEVZUAT_DIR / "okunabilirlik.csv"
HOST = "genelsekreterlik.cu.edu.tr"
INDEX_URL = f"https://{HOST}/cu/mevzuat/universitemiz-mevzuati/"
INDEXES = {"personel": "personel-mevzuati", "ogrenci": "ogrenci-mevzuati"}
MENU_FILE = "Kurulu%C5%9F%20Kanunu.pdf"  # her sayfanın menüsünde duran bağlantı, listeye ait değil
MANIFEST_HEADER = ("alan", "dosya", "baslik", "adres", "bayt", "sha256", "indirme_tarihi", "durum")
MAX_NAME = 120  # Windows yol sınırına takılmamak için
LOW_TEXT = 200  # sayfa başına bundan az karakter: muhtemelen okunamamış


class _Links(HTMLParser):
    """Sayfadaki (adres, metin) bağlantılarını toplar."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._text).split())))
            self._href = None


def document_links(html: str) -> list[tuple[str, str]]:
    """Dizin sayfasındaki mevzuat belgeleri: (adres, başlık); menü ve tekrarlar hariç."""
    parser = _Links()
    parser.feed(html)
    found: dict[str, str] = {}
    for href, title in parser.links:
        url = urljoin(INDEX_URL, href)
        parts = urlsplit(url)
        if parts.hostname != HOST or "/storage/" not in parts.path or not title:
            continue
        if parts.path.endswith(MENU_FILE):
            continue
        found.setdefault(parts._replace(scheme="https").geturl(), title)
    return list(found.items())


def file_name(title: str) -> str:
    """Başlıktan dosya adı: üniversite adı ve dosya adında olamayacak karakterler atılır."""
    name = re.sub(r"^Çuku(?:ro|o)va Üniversitesi\s+", "", title)
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", name)
    name = " ".join(name.split())
    if len(name) > MAX_NAME:
        name = name[:MAX_NAME].rsplit(" ", 1)[0]
    return name.strip(" .") + ".pdf"


def download() -> int:
    MEVZUAT_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[list[str]] = []
    used: set[str] = set()
    failed = 0
    headers = {"User-Agent": "Mozilla/5.0"}
    with httpx.Client(follow_redirects=True, timeout=60, headers=headers) as client:
        for area, slug in INDEXES.items():
            page = client.get(INDEX_URL + slug)
            page.raise_for_status()
            for url, title in document_links(page.text):
                name = file_name(title)
                if name.casefold() in used:
                    name = f"{name[:-4]} ({len(used)}).pdf"
                used.add(name.casefold())
                data = b""
                try:
                    response = client.get(url)
                    response.raise_for_status()
                    data = response.content
                    status = "tamam" if data.startswith(b"%PDF-") else "PDF değil"
                except httpx.HTTPError as exc:
                    status = f"indirilemedi: {type(exc).__name__}"
                    if isinstance(exc, httpx.HTTPStatusError):
                        status = f"indirilemedi: HTTP {exc.response.status_code}"
                if status == "tamam":
                    (MEVZUAT_DIR / name).write_bytes(data)
                else:
                    failed += 1
                digest = hashlib.sha256(data).hexdigest() if data else ""
                today = date.today().isoformat()
                rows.append([area, name, title, url, str(len(data)), digest, today, status])
                print(f"{status:<10} {area:<9} {len(data) / 1024:8.0f} KB  {name}")
    write_csv(MANIFEST, MANIFEST_HEADER, rows)
    print(f"\n{len(rows)} belge, {failed} sorunlu → {MANIFEST}")
    return 1 if failed else 0


def check() -> int:
    options = convert_options(Settings())
    rows: list[list[str]] = []
    problems = 0
    for item in read_csv(MANIFEST):
        if item["durum"] != "tamam":
            continue
        name = item["dosya"]
        try:
            converted = convert((MEVZUAT_DIR / name).read_bytes(), name, options)
        except AppError as exc:
            problems += 1
            rows.append([item["alan"], name, "", "", "", "", "", f"okunamadı: {exc.code}"])
            print(f"OKUNAMADI  {name}: {exc.user_message}")
            continue
        texts = [page.text for page in converted.pages]
        chars = sum(len(text) for text in texts)
        low = [str(i) for i, text in enumerate(texts, start=1) if len(text.strip()) < LOW_TEXT]
        articles = len(re.findall(r"\bmadde\s*\d+", " ".join(texts), re.IGNORECASE))
        ocr = len(converted.ocr_pages)
        status = "OCR" if ocr else "metin"
        row = [len(texts), ocr, chars, articles, " ".join(low), status]
        rows.append([item["alan"], name, *map(str, row)])
        print(
            f"{status:<6} {len(texts):3d} s. (OCR {ocr:2d}) {chars:7d} kr. {articles:3d} madde"
            f"  az metinli: {','.join(low) or '-':<8} {name}",
            flush=True,
        )
    header = ("alan", "dosya", "sayfa", "ocr_sayfa", "karakter", "madde", "az_metinli", "durum")
    write_csv(READABILITY, header, rows)
    print(f"\n{len(rows)} belge, {problems} okunamadı → {READABILITY}")
    return 1 if problems else 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ÇÜ mevzuat belgeleri (F13)")
    parser.add_argument("command", choices=("download", "check"))
    args = parser.parse_args(argv)
    return download() if args.command == "download" else check()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    raise SystemExit(main())
