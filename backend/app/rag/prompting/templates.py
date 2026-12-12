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
"""

import json
import re
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

TEMPLATES_DIR = Path(__file__).parent / "templates"
_SECTION = re.compile(r"^## (system|user|prompt)$", re.MULTILINE)


@dataclass(frozen=True)
class PromptTemplate:
    id: str
    version: str
    family: str  # "chat" | "base"
    sections: dict[str, str]
    sources_format: str = "numbered"  # "numbered" | "v1"
    stop: tuple[str, ...] = ()
    max_tokens: int | None = None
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
    sections = {
        name: content.removeprefix("\n").rstrip("\n")
        for name, content in zip(parts[1::2], parts[2::2], strict=True)
    }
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
        sources_format=str(meta.get("sources_format", "numbered")),
        stop=tuple(meta.get("stop", ())),
        max_tokens=meta.get("max_tokens"),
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
