"""F4.5: sorgu kaydı ve Excel uyumlu CSV dışa aktarımı."""

import csv
import io
from datetime import UTC, datetime

from api_support import ApiEnv, Library

from app.core.errors import OllamaUnavailableError
from app.services.query_log import COLUMNS, cell, sources_text, to_csv


def _ask(api: ApiEnv, conversation_id: str, content: str) -> None:
    response = api.client.post(
        f"/api/conversations/{conversation_id}/messages", json={"content": content}
    )
    assert response.status_code == 200


def _read(api: ApiEnv) -> tuple[bytes, list[dict[str, str]]]:
    response = api.client.get("/api/logs/export.csv")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["content-disposition"].startswith('attachment; filename="sorgu_kaydi_')
    raw = response.content
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"))
    return raw, rows


def test_csv_excel_uyumlu_ve_her_soru_bir_satir(api: ApiEnv, library: Library) -> None:
    conversation = api.client.post("/api/conversations", json={"scope": [library.deneme]}).json()
    _ask(api, conversation["id"], "Risk ne demektir?")
    api.models.fail = OllamaUnavailableError()
    _ask(api, conversation["id"], "Peki ya tehlike?")

    raw, rows = _read(api)
    assert raw.startswith(b"\xef\xbb\xbf")  # UTF-8 BOM: Excel Türkçe karakterleri doğru açar
    header = raw.decode("utf-8-sig").splitlines()[0]
    assert header == ";".join(name for name, _ in COLUMNS)
    assert len(rows) == 2  # bağlamdaki satır sonları tırnak içinde, satır sayısını bozmuyor

    first, second = rows
    assert first["soru"] == "Risk ne demektir?"
    assert first["model"] == "ministral-3b"
    assert first["istem_surumu"] == "rag_chat@v1"
    assert first["durum"] == "answered"
    assert first["cevap"] == "Risk, zarar olasılığıdır [1]."
    assert first["kaynaklar"].startswith("deneme.pdf – s. ")
    assert first["sicaklik"] == "0"
    assert first["durma_nedeni"] == "stop"
    assert first["cevap_token"] == "4"
    assert "," in first["toplam_ms"] or first["toplam_ms"].isdigit()  # ondalık virgül
    assert "." not in first["toplam_ms"]
    assert "[1] deneme.pdf · sayfa" in first["baglam"]
    assert first["tarih_saat"][:4] == str(datetime.now().year)

    assert second["durum"] == "error"
    assert second["hata_kodu"] == "OLLAMA_UNAVAILABLE"
    assert second["arama_sorusu"].startswith("Risk ne demektir?")  # devam sorusu birleşti


def test_silinen_sohbetin_kaydi_kalir(api: ApiEnv) -> None:
    conversation = api.client.post("/api/conversations", json={}).json()
    _ask(api, conversation["id"], "Merhaba")
    api.client.delete(f"/api/conversations/{conversation['id']}")
    _, rows = _read(api)
    assert len(rows) == 1
    assert rows[0]["soru"] == "Merhaba"
    assert rows[0]["sohbet_id"] == ""
    assert rows[0]["mesaj_id"] == ""


def test_bos_kayit_yalniz_baslik() -> None:
    assert to_csv([]).decode("utf-8-sig").strip() == ";".join(n for n, _ in COLUMNS)


def test_hucre_bicimleri() -> None:
    assert cell(0.47) == "0,47"
    assert cell(12.0) == "12"
    assert cell(None) == ""
    assert cell(3) == "3"
    # Excel formül sanmasın:
    assert cell("=HYPERLINK(1)") == " =HYPERLINK(1)"
    assert cell("- madde 1") == " - madde 1"
    assert cell("+90") == " +90"
    assert cell("normal") == "normal"
    local = cell(datetime(2026, 12, 12, 11, 0, 0, tzinfo=UTC))
    assert local == datetime(2026, 12, 12, 11, tzinfo=UTC).astimezone().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def test_kaynak_ozeti() -> None:
    sources = [
        {"filename": "isg.pdf", "page": 14},
        {"filename": "isg.pdf", "page": 3},
        {"filename": "deneme.pdf", "page": 2},
        {"filename": "isg.pdf", "page": 3},
    ]
    assert sources_text(sources) == "isg.pdf – s. 3, 14 | deneme.pdf – s. 2"
