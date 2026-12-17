"""Döngü durdurucu (F14.5): model aynı sözü yineleyip durursa cevap orada kesilir."""

import pytest

from app.rag.generation.postprocess import without_loop


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Yazı şöyle olabilir:\n" + "\n---" * 8, "Yazı şöyle olabilir:"),
        ("Sonuç.\n" + "Öğrenci başvurur [1].\n" * 6, "Sonuç.\nÖğrenci başvurur [1]."),
        ("Öğrenci en çok 3 ders alabilir [1].", "Öğrenci en çok 3 ders alabilir [1]."),
        ("- Ocak: 10\n- Ocak: 10\n- Mart: 10", "- Ocak: 10\n- Ocak: 10\n- Mart: 10"),
        ("Bölüm sonu\n\n\n\n\n\n\n\n\n\n", "Bölüm sonu\n\n\n\n\n\n\n\n\n\n"),
    ],
)
def test_dongu_tek_yinelemeye_iner(text: str, expected: str) -> None:
    assert without_loop(text) == expected
