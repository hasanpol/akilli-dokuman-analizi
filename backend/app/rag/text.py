"""Türkçe metin yardımcıları (arama ve sorgu katmanlarının ortak kullandığı)."""


def turkish_lower(text: str) -> str:
    """Python'un lower()'ı "I" → "i" ve "İ" → "i̇" yapar; Türkçede I → ı, İ → i olmalı."""
    return text.replace("I", "ı").replace("İ", "i").lower()
