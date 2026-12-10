# ------------------------------------------------------------------
# sohbetler.py: Sohbetleri diske kaydetme (Faz 4).
# Her sohbet Veri/sohbetler klasöründe bir JSON dosyası olur:
#     Veri/sohbetler/20261210_214500.json
# Dosya adı sohbetin kimliğidir (başladığı tarih ve saat).
# JSON: veriyi metin dosyasında düzenli (anahtar: değer) saklama biçimi.
# Uygulama kapanıp açılınca eski sohbetler buradan okunur.
# arayuz.py bu dosyayı şöyle kullanır:
#     from sohbetler import sohbet_kaydet, sohbet_listesi, ...
# ------------------------------------------------------------------
import json
import os
from datetime import datetime

SOHBET_KLASORU = "Veri/sohbetler"


def yeni_kimlik():
    """Yeni sohbet için tarih-saatten bir kimlik üretir, ör. "20261210_214500"."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def sohbet_kaydet(kimlik, mesajlar):
    """Sohbetin bütün mesajlarını JSON dosyasına yazar (dosya varsa üzerine yazar).
    Başlık, ilk sorunun ilk 40 karakteridir."""
    ilk_soru = next((m["content"] for m in mesajlar if m["role"] == "user"), "Yeni sohbet")
    baslik = ilk_soru[:40] + ("..." if len(ilk_soru) > 40 else "")
    veri = {"kimlik": kimlik, "baslik": baslik, "mesajlar": mesajlar}
    os.makedirs(SOHBET_KLASORU, exist_ok=True)
    with open(f"{SOHBET_KLASORU}/{kimlik}.json", "w", encoding="utf-8") as dosya:
        # ensure_ascii=False: Türkçe harfler dosyada "ü" gibi değil, "ü" olarak görünsün.
        json.dump(veri, dosya, ensure_ascii=False, indent=2)


def sohbet_listesi():
    """Kayıtlı sohbetleri en yeniden en eskiye sıralı döndürür: [{"kimlik": ..., "baslik": ...}, ...]."""
    if not os.path.exists(SOHBET_KLASORU):
        return []
    liste = []
    for dosya_adi in sorted(os.listdir(SOHBET_KLASORU), reverse=True):
        if dosya_adi.endswith(".json"):
            with open(f"{SOHBET_KLASORU}/{dosya_adi}", encoding="utf-8") as dosya:
                veri = json.load(dosya)
            liste.append({"kimlik": veri["kimlik"], "baslik": veri["baslik"]})
    return liste


def sohbet_ac(kimlik):
    """Kayıtlı bir sohbetin mesajlarını döndürür."""
    with open(f"{SOHBET_KLASORU}/{kimlik}.json", encoding="utf-8") as dosya:
        return json.load(dosya)["mesajlar"]


def sohbet_sil(kimlik):
    """Sohbetin JSON dosyasını siler."""
    yol = f"{SOHBET_KLASORU}/{kimlik}.json"
    if os.path.exists(yol):
        os.remove(yol)


def sohbeti_metne_cevir(mesajlar):
    """Sohbeti indirilebilir bir Markdown (.md) metnine çevirir: her soru, cevap ve kaynağı."""
    metin = "# Sohbet – Akıllı Doküman Analizi\n\n"
    for m in mesajlar:
        if m["role"] == "user":
            metin += f"**Soru:** {m['content']}\n\n"
        else:
            metin += f"**Cevap:** {m['content']}\n\n"
            if m.get("kaynaklar"):
                metin += f"_{m['kaynaklar']}_\n\n"
            metin += "---\n\n"
    return metin
