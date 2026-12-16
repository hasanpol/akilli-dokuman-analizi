"""F3.4: istem şablonları, kaynak kurucu ve istem kurucu."""

from dataclasses import replace

import pytest

from app.llm.base import ChatPrompt, CompletionPrompt, GenerationParams, Message, as_dicts
from app.rag.prompting import (
    build_prompt,
    build_sources,
    estimate_tokens,
    get_template,
    list_templates,
)
from app.rag.prompting.templates import parse_template
from app.rag.types import ScoredChunk, StoredChunk

# v1 (Kod/rag.py) istem metni, birebir kopya. Legacy koda bağımlılık olmasın diye burada.
V1_SYSTEM = """Sen bir doküman analiz asistanısın.
Kullanıcıya her zaman düzgün ve doğal Türkçe ile cevap ver.
Cevaplarını kısa ve net tut.
Emin olmadığın bir şeyi uydurma, bilmiyorsan bilmediğini söyle."""


def v1_rag_mesajlari(
    soru: str, sayfa_metinleri: list[tuple[int, str]], gecmis: list[dict[str, str]] | None = None
) -> list[dict[str, str]]:
    baglam = "".join(f"[Sayfa {sayfa}]\n{metin}\n\n" for sayfa, metin in sayfa_metinleri)
    rag_istemi = "Aşağıda bir dokümandan alınmış parçalar var.\n"
    rag_istemi += "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
    rag_istemi += "Cevap parçalarda açıkça ya da farklı kelimelerle geçiyorsa onu kısaca yaz.\n"
    rag_istemi += (
        "Sadece parçaların hiçbiri soruyu cevaplamıyorsa şu cümleyi yaz: "
        "Bu bilgi dokümanda yok.\n\n"
    )
    rag_istemi += f"Doküman parçaları:\n\n{baglam}Soru: {soru}"
    mesajlar = [{"role": "system", "content": V1_SYSTEM}]
    if gecmis:
        mesajlar += gecmis
    mesajlar.append({"role": "user", "content": rag_istemi})
    return mesajlar


def hit(page: int, text: str, filename: str = "isg.pdf", score: float = 0.5) -> ScoredChunk:
    chunk = StoredChunk(f"d_{page}", "d", filename, page, page, text)
    return ScoredChunk(chunk, score)


HITS = [hit(3, "İşveren eğitim verir."), hit(1, "Kanunun amacı."), hit(7, "Ceza 1000 TL.")]


def test_all_templates_load() -> None:
    keys = list_templates()
    assert {"rag_chat@v1", "rag_chat@v2a", "rag_chat@v2b", "rag_chat@v2c", "rag_base@v1"} <= set(
        keys
    )
    for key in keys:
        template = get_template(key)
        assert template.key == key
        text = "".join(template.sections.values())
        if key.startswith("rag_"):
            assert "{{sources}}" in text
        assert "{{question}}" in text


def test_unknown_template() -> None:
    with pytest.raises(ValueError, match="Bilinmeyen şablon"):
        get_template("yok@v9")


def test_parse_rejects_wrong_sections() -> None:
    with pytest.raises(ValueError, match="bölümler"):
        parse_template("---\nid: x\nversion: v1\nfamily: chat\n---\n## prompt\nmetin\n")


def test_parse_ignores_deeper_headings() -> None:
    template = parse_template(
        '---\nid: x\nversion: v1\nfamily: base\nstop: ["\\n\\n"]\nmax_tokens: 50\n---\n'
        "## prompt\n### Kaynaklar\n{{sources}}\n### Soru\n{{question}}\n"
    )
    assert template.sections == {"prompt": "### Kaynaklar\n{{sources}}\n### Soru\n{{question}}"}
    assert template.stop == ("\n\n",)
    assert template.max_tokens == 50


@pytest.mark.parametrize("with_history", [False, True])
def test_rag_chat_v1_matches_v1_exactly(with_history: bool) -> None:
    history = (
        [Message("user", "Önceki soru"), Message("assistant", "Önceki cevap")]
        if with_history
        else []
    )
    built = build_prompt(get_template("rag_chat@v1"), "Ceza ne kadar?", HITS, history)
    expected = v1_rag_mesajlari(
        "Ceza ne kadar?",
        [(3, "İşveren eğitim verir."), (1, "Kanunun amacı."), (7, "Ceza 1000 TL.")],
        as_dicts(history) if with_history else None,
    )
    assert isinstance(built.prompt, ChatPrompt)
    assert as_dicts(built.prompt.messages) == expected
    assert built.template_key == "rag_chat@v1"
    assert [ref.number for ref in built.sources] == [1, 2, 3]


def test_numbered_sources_format() -> None:
    text, refs = build_sources(HITS[:2], "numbered")
    assert (
        text
        == "[1] isg.pdf · sayfa 3\nİşveren eğitim verir.\n\n[2] isg.pdf · sayfa 1\nKanunun amacı."
    )
    assert [(r.number, r.chunk.page) for r in refs] == [(1, 3), (2, 1)]


def test_budget_drops_lowest_ranked() -> None:
    hits = [hit(i, "x" * 250) for i in range(1, 6)]  # her biri ~110 token
    one = estimate_tokens(build_sources(hits[:1], "numbered")[0] + "\n\n")
    _, refs = build_sources(hits, "numbered", token_budget=one * 2 + 1)
    assert [r.chunk.page for r in refs] == [1, 2]
    _, refs = build_sources(hits, "numbered", token_budget=0)
    assert [r.chunk.page for r in refs] == [1]  # ilk kaynak her zaman girer


def test_prompt_budget_trims_long_context() -> None:
    hits = [hit(i, "a" * 2000) for i in range(1, 11)]  # 10 × ~800 token, 4096'ya sığmaz
    built = build_prompt(get_template("rag_chat@v2a"), "Soru?", hits)
    assert 1 <= len(built.sources) < 10
    assert isinstance(built.prompt, ChatPrompt)
    total = sum(estimate_tokens(m.content) for m in built.prompt.messages)
    assert total <= 4096 - 512


def test_v2_templates_use_numbered_sources() -> None:
    built = build_prompt(get_template("rag_chat@v2b"), "Ceza ne kadar?", HITS)
    assert isinstance(built.prompt, ChatPrompt)
    user = built.prompt.messages[-1].content
    assert "<kaynaklar>\n[1] isg.pdf · sayfa 3\n" in user
    assert user.endswith("Soru: Ceza ne kadar?")
    assert "{{" not in user


def test_base_template_is_completion_without_history() -> None:
    history = [Message("user", "eski"), Message("assistant", "eski cevap")]
    built = build_prompt(get_template("rag_base@v1"), "Ceza ne kadar?", HITS, history)
    assert isinstance(built.prompt, CompletionPrompt)
    text = built.prompt.text
    assert text.endswith(
        "### Kaynaklar\n[1] isg.pdf · sayfa 3\nİşveren eğitim verir.\n\n"
        "[2] isg.pdf · sayfa 1\nKanunun amacı.\n\n[3] isg.pdf · sayfa 7\n"
        "Ceza 1000 TL.\n### Soru\nCeza ne kadar?\n### Cevap\n"
    )
    assert "eski cevap" not in text
    params = built.params(GenerationParams(max_tokens=999, seed=7))
    assert params.stop == ("\n\n", "\n[", "###")
    assert params.max_tokens == 160
    assert params.seed == 7


def test_chat_params_keep_defaults() -> None:
    built = build_prompt(get_template("rag_chat@v1"), "S?", HITS)
    params = built.params(GenerationParams(max_tokens=400, stop=("x",)))
    assert params.max_tokens == 400
    assert params.stop == ("x",)


def test_general_templates() -> None:
    chat = build_prompt(get_template("general_chat@v1"), "Merhaba?")
    assert isinstance(chat.prompt, ChatPrompt)
    assert chat.prompt.messages[-1] == Message("user", "Merhaba?")
    assert chat.sources == []
    base = build_prompt(get_template("general_base@v1"), "Merhaba?")
    assert isinstance(base.prompt, CompletionPrompt)
    assert base.prompt.text.endswith("Soru: Merhaba?\nCevap:")


def test_madde_basligi_kaynak_satirinda_yazar() -> None:
    plain = hit(2, "Metin.")
    with_heading = ScoredChunk(replace(plain.chunk, heading="MADDE 6 – Dersler"), 0.9)
    text, _ = build_sources([with_heading, plain], "numbered")
    assert text.splitlines()[0] == "[1] isg.pdf · MADDE 6 – Dersler · sayfa 2"
    assert "[2] isg.pdf · sayfa 2" in text
