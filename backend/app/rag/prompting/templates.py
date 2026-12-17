"""Şablon dosyalarını okur (F3.4). Kodda istem metni yazılmaz (PLAN §5.2).

Bir şablon `templates/<id>@<sürüm>.md` dosyasıdır:
    ---
    id: rag_chat            (ön bilgi: anahtar: değer; liste/metin değerleri JSON yazılır)
    version: v2a
    family: chat            (chat: mesaj listesi · base: düz metin, Base model)
    ---
    ## system               (chat) ya da ## prompt (base)
    ...
    ## user
    ... {{sources}} ... {{question}} ...
Bölüm başlıkları tam olarak "## system", "## user", "## prompt" satırlarıdır; şablonun içindeki
"### Kaynaklar" gibi başlıklar bölüm sayılmaz.

Sohbet şablonunda örnek soru-cevap da bulunabilir (F14.3): "## example user" ve hemen ardından
"## example assistant". Örnekler modele önceki konuşma gibi gider ve her soruda aynıdır; sunucu
onları önbellekten okur, süre eklemezler. `grammar: "ad"` → `templates/ad.gbnf` çıktı biçimini
zorlar (yalnız llama-server).
"""

import json
import re
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

TEMPLATES_DIR = Path(__file__).parent / "templates"
_SECTION = re.compile(r"^## (system|user|prompt|example user|example assistant)$", re.MULTILINE)


@dataclass(frozen=True)
class PromptTemplate:
    id: str
    version: str
    family: str  # "chat" | "base"
    sections: dict[str, str]
    examples: tuple[tuple[str, str], ...] = ()  # (kullanıcı, asistan) çiftleri
    sources_format: str = "numbered"  # "numbered" | "grouped" | "v1"
    stop: tuple[str, ...] = ()
    max_tokens: int | None = None
    max_source_chars: int | None = None  # kaynakların toplam uzunluğu (bağlam bütçesinin altında)
    has_sections: bool = False  # cevap HÜKÜM / DEĞERLENDİRME / CEVAP bölümlü (F14.3)
    grammar: str | None = None  # GBNF metni
    end: str = ""  # base: istemin sonuna eklenecek metin (ör. "\n")
    description: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def key(self) -> str:
        """Kayıtlara yazılan sürüm adı, ör. "rag_chat@v2a"."""
        return f"{self.id}@{self.version}"


def _value(raw: str) -> Any:
    raw = raw.strip()
    if raw.startswith(("[", '"')) or raw.isdigit():
        return json.loads(raw)
    return raw


def _grammar(name: str | None) -> str | None:
    return (TEMPLATES_DIR / f"{name}.gbnf").read_text(encoding="utf-8") if name else None


def parse_template(text: str) -> PromptTemplate:
    if not text.startswith("---\n"):
        raise ValueError("Şablon '---' ön bilgisiyle başlamalı.")
    header, body = text[4:].split("\n---\n", 1)
    meta: dict[str, Any] = {}
    for line in header.splitlines():
        if line.strip():
            key, _, raw = line.partition(":")
            meta[key.strip()] = _value(raw)
    parts = _SECTION.split(body)
    blocks = [
        (name, content.removeprefix("\n").rstrip("\n"))
        for name, content in zip(parts[1::2], parts[2::2], strict=True)
    ]
    sections = {name: content for name, content in blocks if not name.startswith("example")}
    asked = [content for name, content in blocks if name == "example user"]
    answered = [content for name, content in blocks if name == "example assistant"]
    if len(asked) != len(answered):
        raise ValueError(f"{meta.get('id')}: her örnek sorunun bir örnek cevabı olmalı")
    family = str(meta["family"])
    expected = {"chat": {"system", "user"}, "base": {"prompt"}}[family]
    if set(sections) != expected:
        raise ValueError(
            f"{meta.get('id')}: {family} şablonunda bölümler {sorted(expected)} olmalı"
        )
    return PromptTemplate(
        id=str(meta["id"]),
        version=str(meta["version"]),
        family=family,
        sections=sections,
        examples=tuple(zip(asked, answered, strict=True)),
        sources_format=str(meta.get("sources_format", "numbered")),
        stop=tuple(meta.get("stop", ())),
        max_tokens=meta.get("max_tokens"),
        max_source_chars=meta.get("max_source_chars"),
        has_sections=bool(meta.get("sections")),
        grammar=_grammar(meta.get("grammar")),
        end=str(meta.get("end", "")),
        description=str(meta.get("description", "")),
        meta=meta,
    )


@cache
def _all() -> dict[str, PromptTemplate]:
    templates = {}
    for path in sorted(TEMPLATES_DIR.glob("*.md")):
        template = parse_template(path.read_text(encoding="utf-8"))
        if path.stem != template.key:
            raise ValueError(f"{path.name}: dosya adı {template.key}.md olmalı")
        templates[template.key] = template
    return templates


def get_template(key: str) -> PromptTemplate:
    """key: "rag_chat@v2a" gibi."""
    try:
        return _all()[key]
    except KeyError:
        raise ValueError(f"Bilinmeyen şablon: {key}. Var olanlar: {sorted(_all())}") from None


def list_templates() -> list[str]:
    return sorted(_all())
