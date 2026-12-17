"""Günlük dil → mevzuat dili (F14.2).

Öğrenci "vize", "final", "yaz okulu" diye sorar; yönetmelikte "ara sınav", "yarıyıl sonu
sınavı", "yaz öğretimi" yazar. Ne anlamsal arama ne sözcük araması bu farkı tam kapatıyor.
`expand_query` sorunun sonuna resmî karşılığı parantez içinde ekler:
    "Vizeye giremedim" → "Vizeye giremedim (ara sınav)"
Yalnız arama metni değişir; modele giden soru kullanıcının yazdığı gibi kalır.
"""

import re

from app.rag.text import turkish_lower

# (soruda aranan kalıp, eklenecek resmî söyleyiş)
GLOSSARY: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(pattern), formal)
    for pattern, formal in (
        (r"\bvize(?:ye|yi|den|de|ler|m|si|min|nin)?\b", "ara sınav"),
        (r"\bfinal(?!ist)", "yarıyıl sonu sınavı"),
        (r"\bbüt(?:e|ü|te|ten|ler|lere)?\b", "bütünleme sınavı"),
        (r"\byaz okulu", "yaz öğretimi"),
        (r"\bmobb?ing", "psikolojik taciz"),
        (r"\bteknokent", "teknoloji geliştirme bölgesi"),
        (r"\bkul[uü][bp]", "öğrenci kulübü topluluk"),
        (r"\bortalama", "genel not ortalaması GNO"),
        (r"\bokulu? (?:dondur|uzat)", "kayıt dondurma azami süre"),
        (r"\bdoktor öğretim üyesi ol", "doktor öğretim üyesi kadrosuna ilk atama"),
    )
)


def expand_query(question: str) -> str:
    """Sorudaki günlük sözlerin resmî karşılıklarını sona ekler (zaten yazılıysa eklemez)."""
    lowered = turkish_lower(question)
    extra = [
        formal
        for pattern, formal in GLOSSARY
        if pattern.search(lowered) and turkish_lower(formal) not in lowered
    ]
    return f"{question} ({', '.join(extra)})" if extra else question


# Yükseköğretim Kanunu'ndaki (2547, md. 3) personel tanımları. Belgeler "öğretim elemanı" diye
# kural koyar ama kimin öğretim elemanı olduğunu yazmaz; küçük model araştırma görevlisini dışarıda
# sayıp yanlış "hayır" diyordu.
_TERMS: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(pattern), note)
    for pattern, note in (
        (
            r"\baraştırma görevli",
            "Araştırma görevlisi öğretim elemanıdır: “öğretim elemanı” için yazılan kurallar ona "
            "uygulanır, yalnız “öğretim üyesi” için yazılanlar uygulanmaz.",
        ),
        (
            r"\böğretim görevli",
            "Öğretim görevlisi öğretim elemanıdır: “öğretim elemanı” için yazılan kurallar ona "
            "uygulanır, yalnız “öğretim üyesi” için yazılanlar uygulanmaz.",
        ),
        (
            r"\bdoktor öğretim üye|\bdoçent|\bprofesör",
            "Profesör, doçent ve doktor öğretim üyesi öğretim üyesidir; öğretim üyeleri de "
            "öğretim elemanıdır.",
        ),
    )
)


def term_notes(question: str) -> str:
    """Soruda geçen personel unvanlarının tanımı; istemde sorunun üstüne yazılır."""
    lowered = turkish_lower(question)
    notes = [note for pattern, note in _TERMS if pattern.search(lowered)]
    return f"Bilgi notu (kaynak numarası yok): {' '.join(notes)}\n\n" if notes else ""
