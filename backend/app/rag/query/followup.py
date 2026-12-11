"""Devam soruları: "Peki bunun cezası ne?" gibi sorularda arama metnini kurmak.

v1'in ölçülmüş yöntemi (v1-Faz 4, devam setinde 8/10): modele hiç sormadan, soruda bir
bağlantı kelimesi ("bu", "peki"...) varsa kullanıcının son 2 sorusu yeni sorunun önüne
eklenir ve arama bu birleşik metinle yapılır. Modele giden soru değişmez; birleşik metin
yalnız aramada kullanılır. Konu değişince (bağlantı kelimesi yoksa) soru aynen aranır.

F2.3: v1 ile birebir (eşdeğerlik ölçümü için). F2.7'de genişletilecek (PLAN §5.3).
"""

import re
from collections.abc import Sequence

# v1 BAGLANTI_KELIMELERI, birebir.
V1_CONNECTIVES = frozenset(
    {
        "bu", "bunu", "bunun", "buna", "bunda", "bundan", "bunlar", "bunları", "bunların",
        "şu", "şunu", "şunun", "o", "onu", "onun", "ona", "onda", "ondan", "onlar", "onları",
        "peki", "neden", "niye", "niçin", "ayrıca", "ikincisi", "diğeri",
    }
)  # fmt: skip


def is_followup(question: str, connectives: frozenset[str] = V1_CONNECTIVES) -> bool:
    """Soruda bağlantı kelimesi varsa devam sorusudur (v1 `devam_sorusu_mu`)."""
    words = re.findall(r"\w+", question.lower())
    return any(w in connectives for w in words)


def build_search_query(previous_questions: Sequence[str], question: str, n: int = 2) -> str:
    """Arama metni: devam sorusuysa son n kullanıcı sorusu + soru, değilse soru (v1 birebir).

    previous_questions: sohbetteki önceki KULLANICI soruları, eskiden yeniye.
    """
    if not is_followup(question):
        return question
    return " ".join([*list(previous_questions)[-n:], question]) if n > 0 else question
