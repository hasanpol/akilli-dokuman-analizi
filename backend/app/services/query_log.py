"""Sorgu kaydının CSV dışa aktarımı (F4.5): v1'deki kayit.csv'nin yerine.

Her soru için bir satır: ne soruldu, nasıl arandı, hangi model ve istem sürümü, cevap ve
durumu, süreler, token'lar, modele giden bağlam. Kayıtlar SQLite'ta (query_logs) durur;
CSV yalnız dışa aktarımda üretilir. Böylece v1'deki "Excel açıkken kayıt yazılamıyor"
sorunu da kalmadı.

Excel (Türkçe bölge ayarı) uyumu:
  - ayraç ";" (Türkçe Excel'de liste ayracı), kodlama UTF-8 + BOM (Türkçe karakterler),
  - ondalık virgül (0,47), tarih yerel saatle "2026-12-12 14:03:21",
  - "=", "+", "-", "@" ile başlayan hücrenin başına boşluk eklenir: Excel bunları formül
    sanıp bozmasın (ör. "- madde 1" diye başlayan cevaplar).
"""

import csv
import io
from collections.abc import Sequence
from datetime import datetime
from typing import Any

COLUMNS: tuple[tuple[str, str], ...] = (
    # (CSV başlığı, kaynak)  kaynak: "row.<alan>", "settings.<alan>", "metrics.<alan>"
    ("tarih_saat", "row.created_at"),
    ("sohbet_id", "row.conversation_id"),
    ("mesaj_id", "row.message_id"),
    ("model", "settings.model_id"),
    ("istem_surumu", "settings.prompt_version"),
    ("sicaklik", "settings.temperature"),
    ("arama_yontemi", "settings.retriever"),
    ("k", "settings.top_k"),
    ("devam_kurali", "settings.followup_rule"),
    ("soru", "settings.question"),
    ("arama_sorusu", "settings.search_query"),
    ("kaynaklar", "row.sources"),
    ("durum", "row.status"),
    ("cevap", "row.answer"),
    ("arama_ms", "metrics.retrieval_ms"),
    ("ilk_token_ms", "metrics.ttft_ms"),
    ("model_ilk_token_ms", "metrics.llm_ttft_ms"),
    ("uretim_ms", "metrics.generation_ms"),
    ("toplam_ms", "metrics.total_ms"),
    ("istem_token", "metrics.prompt_tokens"),
    ("cevap_token", "metrics.completion_tokens"),
    ("durma_nedeni", "metrics.stop_reason"),
    ("indeks_surumu", "metrics.index_version"),
    ("hata_kodu", "metrics.error_code"),
    ("baglam", "row.context"),
)

_FORMULA_START = ("=", "+", "-", "@")


def sources_text(sources: Sequence[dict[str, Any]]) -> str:
    """'isg.pdf – s. 3, 14 | deneme.pdf – s. 2' (v1 kayıt biçimine yakın)."""
    pages: dict[str, list[int]] = {}
    for source in sources:
        listed = pages.setdefault(str(source.get("filename", "")), [])
        page = int(source.get("page", 0))
        if page not in listed:
            listed.append(page)
    return " | ".join(f"{name} – s. {', '.join(map(str, sorted(p)))}" for name, p in pages.items())


def cell(value: Any) -> str:
    """Bir değeri Excel'in Türkçe ayarlarıyla doğru okuyacağı metne çevirir."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "evet" if value else "hayır"
    if isinstance(value, float):
        return f"{value:g}".replace(".", ",")
    if isinstance(value, datetime):
        return value.astimezone().strftime("%Y-%m-%d %H:%M:%S")
    text = str(value)
    return " " + text if text.startswith(_FORMULA_START) else text


def _pick(row: dict[str, Any], source: str) -> Any:
    group, name = source.split(".", 1)
    if group == "row":
        value = row.get(name)
        return sources_text(value or []) if name == "sources" else value
    return row.get(group, {}).get(name)


def to_csv(rows: Sequence[dict[str, Any]]) -> bytes:
    """Kayıt satırlarından Excel uyumlu CSV baytları (UTF-8 BOM ile)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow([header for header, _ in COLUMNS])
    for row in rows:
        writer.writerow([cell(_pick(row, source)) for _, source in COLUMNS])
    return buffer.getvalue().encode("utf-8-sig")
