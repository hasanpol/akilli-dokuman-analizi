"""Sohbeti Markdown (.md) dosyasına çevirir (F4.2, GET /api/conversations/{id}/export)."""

import re
from datetime import datetime

from app.llm.registry import BY_ID
from app.storage.repositories.conversations import ConversationInfo, MessageInfo

STATUS_NOTES = {
    "stopped": "_(cevap yarıda durduruldu)_",
    "error": "_(cevap üretilirken hata oluştu)_",
}


def _local(moment: datetime) -> str:
    return moment.astimezone().strftime("%d.%m.%Y %H:%M")


def _sources_line(message: MessageInfo) -> str:
    """'Kaynaklar: isg.pdf s. 3, 14 · deneme.pdf s. 2' (dosya başına sayfalar, sırayla)."""
    pages: dict[str, list[int]] = {}
    for source in message.sources:
        listed = pages.setdefault(str(source["filename"]), [])
        if source["page"] not in listed:
            listed.append(int(source["page"]))
    parts = [f"{name} s. {', '.join(map(str, sorted(p)))}" for name, p in pages.items()]
    return "Kaynaklar: " + " · ".join(parts) if parts else ""


def to_markdown(conversation: ConversationInfo, messages: list[MessageInfo]) -> str:
    lines = [f"# {conversation.title}", "", f"_{_local(conversation.created_at)}_", ""]
    for message in messages:
        if message.role == "user":
            lines += ["## Soru", "", message.content, ""]
            continue
        model = BY_ID[message.model_id].label if message.model_id in BY_ID else message.model_id
        lines += [f"## Cevap{f' ({model})' if model else ''}", "", message.content, ""]
        if message.status in STATUS_NOTES:
            lines += [STATUS_NOTES[message.status], ""]
        sources = _sources_line(message)
        if sources:
            lines += [f"> {sources}", ""]
    lines.append("---")
    lines.append("Akıllı Doküman Analizi ile dışa aktarıldı.")
    return "\n".join(lines) + "\n"


def export_filename(title: str) -> str:
    """Dosya adı: başlıktaki Windows'ta yasak karakterler atılır, en fazla 60 karakter."""
    safe = re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", title).strip(" .")
    safe = re.sub(r"\s+", " ", safe)[:60].strip()
    return f"{safe or 'sohbet'}.md"
