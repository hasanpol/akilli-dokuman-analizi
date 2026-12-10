import csv
import time
from langchain_ollama import ChatOllama
# RAG motoru arayüzle aynı: Kod/rag.py
from rag import pdf_oku, parcala, vektor_db_olustur, parca_ara, baglam_hazirla, rag_mesajlari

MODELLER = ["ministral-3:3b", "ministral-3:8b"]

# 1) Test setini oku
with open("Veri/test_seti.csv", encoding="utf-8-sig") as dosya:
    okuyucu = csv.DictReader(dosya, delimiter=";")
    sorular = list(okuyucu)
print(f"{len(sorular)} soru okundu.")

# 2) PDF'i sayfa sayfa oku
with open("Veri/deneme.pdf", "rb") as dosya:
    sayfalar = pdf_oku(dosya.read())

# 3) Parçala
parcalar = parcala(sayfalar)
print(f"{len(parcalar)} parça oluşturuldu.")

# 4) Vektör veritabanına koy
vektor_db = vektor_db_olustur(parcalar)

# 5) Retrieval testi ve bağlamın hazırlanması
bulunan_sayisi = 0
olan_soru_sayisi = 0
for s in sorular:
    bulunanlar = parca_ara(vektor_db, s["soru"])
    baglam, getirilen_sayfalar = baglam_hazirla(bulunanlar)
    beklenen = int(s["beklenen_sayfa"])
    if beklenen == 0:
        sonuc = "(dokümanda yok)"
    else:
        olan_soru_sayisi += 1
        if beklenen in getirilen_sayfalar:
            bulunan_sayisi += 1
            sonuc = "BULDU"
        else:
            sonuc = "BULAMADI"
    s["getirilen"] = ", ".join(map(str, getirilen_sayfalar))
    s["retrieval"] = sonuc
    s["baglam"] = baglam
print(f"Retrieval başarısı: {bulunan_sayisi}/{olan_soru_sayisi}")

# 6) Her soruyu iki modele sor
sonuclar = []
for model_adi in MODELLER:
    print(f"\n=== {model_adi} ===")
    model = ChatOllama(model=model_adi, temperature=0)
    model.invoke("Merhaba")
    for s in sorular:
        mesajlar = rag_mesajlari(s["soru"], s["baglam"])

        baslangic = time.perf_counter()
        cevap = model.invoke(mesajlar)
        toplam_sure = time.perf_counter() - baslangic

        token_sayisi = cevap.response_metadata["eval_count"]
        uretim_suresi = cevap.response_metadata["eval_duration"] / 1_000_000_000
        hiz = token_sayisi / uretim_suresi
        cevap_metni = cevap.content.replace("\n", " ")
        if "dokümanda yok" in cevap_metni:
            yok_dedi = "evet"
        else:
            yok_dedi = "hayır"

        print(f"{s['no']}: {toplam_sure:.1f} sn, {hiz:.1f} token/sn")
        sonuclar.append([model_adi, s["no"], s["soru"], s["beklenen_cevap"], s["beklenen_sayfa"],
                         s["getirilen"], s["retrieval"], cevap_metni,
                         str(round(toplam_sure, 2)).replace(".", ","), token_sayisi,
                         str(round(hiz, 1)).replace(".", ","), yok_dedi, "", ""])

# 7) Sonuçları CSV'ye kaydet
with open("Veri/sonuclar.csv", "w", encoding="utf-8-sig", newline="") as dosya:
    yazici = csv.writer(dosya, delimiter=";")
    yazici.writerow(["model", "no", "soru", "beklenen_cevap", "beklenen_sayfa",
                     "getirilen_sayfalar", "retrieval", "cevap", "toplam_sure_sn",
                     "token_sayisi", "token_per_sn", "yok_dedi", "dogruluk", "sadakat"])
    yazici.writerows(sonuclar)
print("\nSonuçlar Veri/sonuclar.csv dosyasına kaydedildi.")