# ------------------------------------------------------------------
# kayit.py: Kayıt (log) sistemi.
# Arayüzde sorulan her soru, Veri\kayit.csv dosyasına bir satır
# olarak yazılır. Kötü bir cevabı sonradan Excel'de açıp
# "arama mı bozuldu, üretim mi?" diye incelemek için.
# arayuz.py bu dosyayı şöyle kullanır:
#     from kayit import kayit_yaz
# ------------------------------------------------------------------
import csv
import os
from datetime import datetime

KAYIT_DOSYASI = "Veri/kayit.csv"

# CSV'nin ilk satırı (sütun başlıkları).
SUTUNLAR = ["tarih_saat", "model", "sicaklik", "pdf", "soru", "arama_sorusu", "kaynak_sayfalar",
            "parcalar", "cevap", "sure_sn", "istem_token", "cevap_token"]


def kayit_yaz(model, sicaklik, pdf, soru, arama_sorusu, kaynak_sayfalar, parcalar, cevap, sure_sn, istem_token, cevap_token):
    """Bir soru-cevabı kayit.csv'ye yeni satır olarak ekler. Yazabilirse True, yazamazsa False döndürür.
    kaynak_sayfalar: hazır metin, ör. "deneme.pdf – s. 1, 3; kanun.pdf – s. 5" (Faz 3).
    arama_sorusu: aramada kullanılan metin; devam sorusunda önceki 2 soruyla birleşik (Faz 4; genel sohbette boş)."""
    dosya_yeni = not os.path.exists(KAYIT_DOSYASI)
    satir = [
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        model,
        str(sicaklik).replace(".", ","),
        pdf,
        soru,
        arama_sorusu,
        kaynak_sayfalar,
        parcalar,
        cevap,
        f"{sure_sn:.2f}".replace(".", ","),
        istem_token,
        cevap_token,
    ]
    try:
        with open(KAYIT_DOSYASI, "a", newline="", encoding="utf-8-sig") as dosya:
            yazici = csv.writer(dosya, delimiter=";")
            if dosya_yeni:
                yazici.writerow(SUTUNLAR)
            yazici.writerow(satir)
        return True
    except PermissionError:
        # Windows, Excel'de açık olan bir dosyaya yazmaya izin vermez.
        return False
