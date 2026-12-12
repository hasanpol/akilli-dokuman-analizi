"""F4.4: v1 verisinin taşınması (migrate-v1); sonuç API'den görünüyor mu."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from api_support import ApiEnv, parse_sse

from app import cli
from app.core.config import PROJECT_ROOT
from app.rag.ingestion import fingerprint
from app.services.migration import MigrationReport, migrate_v1, read_v1_filenames

STAMP = "20261211_221610"


def _make_v1(root: Path, pdf: bytes, with_chroma: bool = True) -> Path:
    """v1 klasör düzeninin küçük bir kopyası: dokumanlar/, vektor_db/, sohbetler/."""
    source = root / "Veri"
    (source / "dokumanlar").mkdir(parents=True)
    (source / "sohbetler").mkdir()
    fp = fingerprint(pdf)
    (source / "dokumanlar" / f"{fp}.pdf").write_bytes(pdf)
    if with_chroma:
        (source / "vektor_db").mkdir()
        db = sqlite3.connect(source / "vektor_db" / "chroma.sqlite3")
        db.execute("CREATE TABLE embedding_metadata (id INTEGER, key TEXT, string_value TEXT)")
        for chunk in (1, 2):  # v1'de etiketler her parçada tekrarlanır
            db.execute("INSERT INTO embedding_metadata VALUES (?, 'parmak_izi', ?)", (chunk, fp))
            db.execute("INSERT INTO embedding_metadata VALUES (?, 'dosya', 'deneme.pdf')", (chunk,))
        db.commit()
        db.close()
    part = {"dosya": "deneme.pdf", "sayfa": 2, "metin": "Risk, zarar olasılığıdır."}
    gone = {"dosya": "silinmis.pdf", "sayfa": 5, "metin": "eski"}
    chat = {
        "kimlik": STAMP,
        "baslik": "Risk nedir ",
        "mesajlar": [
            {"role": "user", "content": "Risk nedir "},
            {
                "role": "assistant",
                "content": "Risk, zarar olasılığıdır.",
                "kaynaklar": "Kaynak: deneme.pdf – s. 2",
                "parcalar": [part, gone],
                "arama_sorusu": "",
            },
            {"role": "user", "content": "Ankara'nın nüfusu?"},
            {
                "role": "assistant",
                "content": "Bu bilgi dokümanda yok.",
                "kaynaklar": "",
                "parcalar": [part],
                "arama_sorusu": "Risk nedir Ankara'nın nüfusu?",
            },
        ],
    }
    (source / "sohbetler" / f"{STAMP}.json").write_text(
        json.dumps(chat, ensure_ascii=False), encoding="utf-8"
    )
    return source


def _migrate(api: ApiEnv, source: Path) -> MigrationReport:
    s = api.services
    return migrate_v1(source, s.ingestion, s.conversations, s.settings.default_model)


def test_v1_sohbet_ve_dokumani_api_de_gorunur(
    api: ApiEnv, tmp_path: Path, deneme_pdf: bytes
) -> None:
    source = _make_v1(tmp_path, deneme_pdf)
    report = _migrate(api, source)
    assert report.documents_added == ["deneme.pdf"]
    assert (report.conversations_added, report.messages_added) == (1, 4)

    documents = api.client.get("/api/documents").json()
    assert [(d["filename"], d["chunk_count"]) for d in documents] == [("deneme.pdf", 18)]
    document_id = documents[0]["id"]

    conversations = api.client.get("/api/conversations").json()
    assert [c["id"] for c in conversations] == [f"v1_{STAMP}"]
    detail = api.client.get(f"/api/conversations/v1_{STAMP}").json()
    assert detail["title"] == "Risk nedir"
    assert detail["scope"] == [document_id]  # silinmiş doküman kapsama girmez
    created = datetime.fromisoformat(detail["created_at"]).astimezone()
    assert created.strftime("%Y%m%d_%H%M%S") == STAMP  # v1 zamanı korunur

    messages = detail["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user", "assistant"]
    assert [m["status"] for m in messages[1::2]] == ["answered", "not_found"]
    first = messages[1]
    assert first["prompt_version"] == "v1"
    assert [s["document_id"] for s in first["sources"]] == [document_id, ""]
    assert first["sources"][0]["score"] is None
    assert messages[3]["search_query"] == "Risk nedir Ankara'nın nüfusu?"

    # Taşınan sohbette konuşma sürüyor ve dışa aktarılabiliyor.
    events = parse_sse(
        api.client.post(
            f"/api/conversations/v1_{STAMP}/messages", json={"content": "Peki ya kaza?"}
        ).text
    )
    assert events[-1][0] == "done"
    export = api.client.get(f"/api/conversations/v1_{STAMP}/export").text
    assert "> Kaynaklar: deneme.pdf s. 2 · silinmis.pdf s. 5" in export


def test_tekrar_calistirmak_bir_sey_eklemez(api: ApiEnv, tmp_path: Path, deneme_pdf: bytes) -> None:
    source = _make_v1(tmp_path, deneme_pdf)
    _migrate(api, source)
    again = _migrate(api, source)
    assert again.documents_added == []
    assert again.documents_skipped == ["deneme.pdf"]
    assert (again.conversations_added, again.conversations_skipped) == (0, 1)
    assert len(api.client.get("/api/conversations").json()) == 1


def test_v1_kutuphanesi_yoksa_parmak_izi_adi_kullanilir(
    api: ApiEnv, tmp_path: Path, deneme_pdf: bytes
) -> None:
    source = _make_v1(tmp_path, deneme_pdf, with_chroma=False)
    lines: list[str] = []
    s = api.services
    migrate_v1(source, s.ingestion, s.conversations, "ministral-3b", lines.append)
    assert lines[0].startswith("Uyarı")
    documents = api.client.get("/api/documents").json()
    assert documents[0]["filename"] == f"{fingerprint(deneme_pdf)}.pdf"
    # Ad eşleşmediği için kaynaklar dokümana bağlanamaz; sohbet yine taşınır (kapsamsız).
    detail = api.client.get(f"/api/conversations/v1_{STAMP}").json()
    assert detail["scope"] == []


def test_gercek_v1_kutuphanesi_salt_okunur_okunur() -> None:
    # F9.3: v1 verisi Veri/ → data/v1-arsiv/ taşındı (git dışı). Yalnız okunur, yazılmaz.
    chroma = PROJECT_ROOT / "data" / "v1-arsiv" / "vektor_db" / "chroma.sqlite3"
    if not chroma.is_file():
        pytest.skip("v1 arşivi bu makinede yok (temiz kurulum)")
    before = (chroma.stat().st_mtime_ns, chroma.stat().st_size)
    names = read_v1_filenames(chroma)
    assert names  # en az bir doküman
    assert all(len(fp) == 16 and name.endswith(".pdf") for fp, name in names.items())
    assert (chroma.stat().st_mtime_ns, chroma.stat().st_size) == before  # dosyaya dokunulmadı


def test_cli_olmayan_v1_klasoru(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["migrate-v1", "--source", str(tmp_path / "yok")]) == 1
    assert "bulunamadı" in capsys.readouterr().err
