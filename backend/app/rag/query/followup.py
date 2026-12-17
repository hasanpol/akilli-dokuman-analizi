"""Devam soruları: "Peki bunun cezası ne?" gibi sorularda arama metnini kurmak.

v1'in ölçülmüş yöntemi (v1-Faz 4, devam setinde 8/10): modele hiç sormadan, soruda bir
bağlantı kelimesi ("bu", "peki"...) varsa kullanıcının son 2 sorusu yeni sorunun önüne
eklenir ve arama bu birleşik metinle yapılır. Modele giden soru değişmez; birleşik metin
yalnız aramada kullanılır. Konu değişince (bağlantı kelimesi yoksa) soru aynen aranır.

F2.7: kural bir değer nesnesi (`FollowupRule`) oldu; PLAN §5.3'teki genişletmeler
(`V2_RULE`: ek bağlantı kelimeleri + "kısa soru" kuralı) aynı kodla ölçülür.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

# v1 BAGLANTI_KELIMELERI, birebir.
V1_CONNECTIVES = frozenset(
    {
        "bu", "bunu", "bunun", "buna", "bunda", "bundan", "bunlar", "bunları", "bunların",
        "şu", "şunu", "şunun", "o", "onu", "onun", "ona", "onda", "ondan", "onlar", "onları",
        "peki", "neden", "niye", "niçin", "ayrıca", "ikincisi", "diğeri",
    }
)  # fmt: skip

# PLAN §5.3 adayları: konuşma dilindeki bağlayıcılar ve "bu"/"o" çekimlerinin eksikleri.
V2_EXTRA_CONNECTIVES = frozenset(
    {
        "ya", "hani", "bununla", "onunla", "bunlarla", "onlarla", "bunlara", "onlara",
        "bunlarda", "onlarda", "bunlardan", "onlardan", "onların", "şunlar", "şuna", "şunda",
        "burada", "orada", "buradaki", "oradaki", "böyle", "öyle", "yani",
    }
)  # fmt: skip


@dataclass(frozen=True)
class FollowupRule:
    """Bir soru ne zaman devam sorusu sayılır ve kaç önceki soruyla birleştirilir?

    connectives: bağlantı kelimeleri (biri soruda geçerse devam sorusu).
    short_question_max_words: > 0 ise, en çok bu kadar kelimelik soru da (geçmiş varsa)
        devam sorusu sayılır ("Neden?", "Kaç gün?"). 0 = kapalı (v1).
    n: arama metnine eklenecek önceki kullanıcı sorusu sayısı.
    """

    name: str
    connectives: frozenset[str]
    short_question_max_words: int = 0
    n: int = 2


V1_RULE = FollowupRule("v1", V1_CONNECTIVES)
V2A_RULE = FollowupRule("v2a", V1_CONNECTIVES | V2_EXTRA_CONNECTIVES)  # yalnız ek kelimeler
V2_RULE = FollowupRule("v2", V1_CONNECTIVES | V2_EXTRA_CONNECTIVES, short_question_max_words=3)
RULES = {rule.name: rule for rule in (V1_RULE, V2A_RULE, V2_RULE)}


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.replace("I", "ı").replace("İ", "i").lower())


def is_followup(question: str, rule: FollowupRule = V1_RULE) -> bool:
    """Soru bir önceki konuya mı bağlanıyor? (v1 `devam_sorusu_mu` + kural genişletmeleri)"""
    words = _words(question)
    if any(w in rule.connectives for w in words):
        return True
    return 0 < len(words) <= rule.short_question_max_words


def build_search_query(
    previous_questions: Sequence[str], question: str, rule: FollowupRule = V1_RULE
) -> str:
    """Arama metni: devam sorusuysa son n kullanıcı sorusu + soru, değilse soru.

    previous_questions: sohbetteki önceki KULLANICI soruları, eskiden yeniye. Boşsa
    (sohbetin ilk sorusu) soru her zaman aynen aranır.
    """
    if not previous_questions or rule.n <= 0 or not is_followup(question, rule):
        return question
    return " ".join([*list(previous_questions)[-rule.n :], question])


# ---- F14.4: "both" kuralı ----
JOINED_QUESTIONS = 3


def search_queries(previous_questions: Sequence[str], question: str) -> list[str]:
    """Sohbette aranacak metinler: önce önceki sözlerle birleşik soru, gerekirse yalnız soru.

    Kullanıcı bilgisini parça parça verir: "Makine ikinci sınıftayım, ortalamam 2,85." →
    "Endüstriye geçmek istiyorum." → "Merkezi puanımla başvurursam?" Bağlantı kelimesi arayan
    kural bunların çoğunu kaçırıyordu. Burada önceki üç söz hep eklenir. Soru kendi başına da
    anlamlı olabilir (konu değişmiş olabilir); açık bir bağlantı yoksa tek başına da aranır ve
    iki sonuç birleştirilir.
    """
    if not previous_questions:
        return [question]
    joined = " ".join([*list(previous_questions)[-JOINED_QUESTIONS:], question])
    standalone = "?" in question and not is_followup(question, V2_RULE)
    return [joined, question] if standalone else [joined]


def search_texts(rule: str, previous_questions: Sequence[str], question: str) -> list[str]:
    """`followup_rule` ayarına göre aranacak metinler; ilki kayda geçer."""
    if rule == "both":
        return search_queries(previous_questions, question)
    return [build_search_query(previous_questions, question, RULES[rule])]
