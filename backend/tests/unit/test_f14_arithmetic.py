"""F14.3: modelin yazdığı hesapların denetimi."""

import pytest

from app.rag.generation.arithmetic import corrections, to_number


@pytest.mark.parametrize(
    ("text", "value"),
    [("0,4", 0.4), ("2.75", 2.75), ("1.250", 1250), ("1.250,5", 1250.5), ("%40", 0.4)],
)
def test_turkce_sayi(text: str, value: float) -> None:
    assert to_number(text) == pytest.approx(value)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hesap: (40×0,4) + (75×0,6) = **69**.", ["(40×0,4) + (75×0,6) = 61"]),
        ("40 x %40 + 75 x %60 = 61", []),
        ("Bedel 20 × 2 = 40 TL eder.", []),
        ("Puan 90 / 2 = 40 olur.", ["90 / 2 = 45"]),
        ("100 / 3 = 33,3", []),  # yuvarlama hata değildir
        ("2,60 ≥ 2,50 sağlanır; 2,60 < 2,50 değil", ["2,60 > 2,50"]),
        ("1,98 < 2,00", []),
        ("3,00 < 3,00", ["3,00 = 3,00"]),
        ("2025-2026 yılında en az 30 gün = bir ay", []),
        ("MADDE 5 - (1) = ...", []),
        ("5 / 0 = 3", []),
    ],
)
def test_yanlis_hesap_bulunur(text: str, expected: list[str]) -> None:
    assert corrections(text) == expected
