# ------------------------------------------------------------------
# devam_testi.py: Devam soruları testi (Faz 4).
# Veri/devam_test_seti.csv'deki soru zincirlerini sırayla sorar.
# Her zincirin ilk sorusu (sira 0) konuyu açar, sonraki sorular
# "bunu", "bu eğitimin" gibi önceki soruya dayanan devam sorularıdır.
#
# Yöntemler (YONTEMLER listesinden seçilir):
#   once          : Faz 3'teki hâl. Arama ham soruyla, modele geçmiş gitmez.
#   yeniden_yaz   : Soru yeniden yazılır, arama onunla yapılır; modele geçmiş gitmez.
#   yeniden_gecmis: Soru yeniden yazılır, modele son 3 soru-cevap da gider (arayüzdeki hâl).
#   yeniden_gecmis_8b: Aynısı, ama soruyu 8B yeniden yazar (cevabı yine 3B verir).
#                   "Sorun küçük modelin zayıflığı mı?" sorusuna cevap için.
#   birlestir_gecmis: Model kullanmadan, son 2 soru yeni sorunun önüne eklenip aranır
#                   (sadece "bu", "peki" gibi bağlantı kelimesi olan sorularda);
#                   modele orijinal soru ve son 3 soru-cevap gider.
#
# Arama, arayüzle aynı kalıcı kütüphanede (Veri/vektor_db), bütün dokümanlarda yapılır.
# Sonuçlar Veri/devam_sonuclari.csv'ye yazılır; doğru/yanlış elle puanlanır.
# Çalıştırma (VS Code terminali, C:\Bitirmeprojesi klasöründe):
#     python Kod\devam_testi.py
# ------------------------------------------------------------------
import csv
import time
from langchain_ollama import ChatOllama
from rag import (kutuphaneyi_ac, kutuphane_listesi, kutuphanede_ara, baglam_hazirla, kaynaklari_yaz,
                 rag_mesajlari, gecmisi_kisalt, soruyu_yeniden_yaz, arama_sorusu_birlestir, NUM_CTX)

MODEL_ADI = "ministral-3:3b"
YONTEMLER = ["once", "birlestir_gecmis"]

# 1) Test setini oku
with open("Veri/devam_test_seti.csv", encoding="utf-8-sig") as dosya:
    sorular = list(csv.DictReader(dosya, delimiter=";"))
print(f"{len(sorular)} soru okundu.")

# 2) Kütüphaneyi aç, bütün dokümanları aramaya kat
kutuphane = kutuphaneyi_ac()
butun_izler = [d["parmak_izi"] for d in kutuphane_listesi(kutuphane)]
print(f"Kütüphanede {len(butun_izler)} doküman var.")

model = ChatOllama(model=MODEL_ADI, temperature=0, num_ctx=NUM_CTX)
model.invoke("Merhaba")  # modeli belleğe yükle, ilk sorunun süresi şişmesin
model_8b = ChatOllama(model="ministral-3:8b", temperature=0, num_ctx=NUM_CTX)

# 3) Her yöntem için bütün zincirleri sor
sonuclar = []
for yontem in YONTEMLER:
    print(f"\n=== {yontem} ===")
    sohbet = []          # o anki zincirin mesajları (arayüzdeki st.session_state.mesajlar gibi)
    onceki_zincir = None
    for s in sorular:
        if s["zincir"] != onceki_zincir:   # yeni zincir = yeni sohbet
            sohbet = []
            onceki_zincir = s["zincir"]
        soru = s["soru"]
        gecmis = gecmisi_kisalt(sohbet)

        baslangic = time.perf_counter()
        if yontem == "once":
            arama_sorusu = soru
        elif yontem == "birlestir_gecmis":
            arama_sorusu = arama_sorusu_birlestir(gecmis, soru)
        elif yontem == "yeniden_gecmis_8b":
            arama_sorusu = soruyu_yeniden_yaz(model_8b, gecmis, soru)
        else:
            arama_sorusu = soruyu_yeniden_yaz(model, gecmis, soru)
        bulunanlar = kutuphanede_ara(kutuphane, arama_sorusu, butun_izler)
        baglam, _ = baglam_hazirla(bulunanlar)
        if yontem == "birlestir_gecmis":
            mesajlar = rag_mesajlari(soru, baglam, gecmis)   # birleşik metin sadece aramada
        elif yontem in ["yeniden_gecmis", "yeniden_gecmis_8b"]:
            mesajlar = rag_mesajlari(arama_sorusu, baglam, gecmis)
        else:
            mesajlar = rag_mesajlari(arama_sorusu, baglam)
        cevap = model.invoke(mesajlar).content.strip()
        sure = time.perf_counter() - baslangic

        sohbet.append({"role": "user", "content": soru})
        sohbet.append({"role": "assistant", "content": cevap})
        print(f"{s['zincir']}.{s['sira']}: {arama_sorusu}  ({sure:.1f} sn)")
        sonuclar.append([yontem, s["zincir"], s["sira"], soru, arama_sorusu, kaynaklari_yaz(bulunanlar),
                         cevap.replace("\n", " "), s["beklenen_cevap"],
                         f"{sure:.2f}".replace(".", ","), ""])

# 4) Sonuçları kaydet ("dogru" sütunu elle doldurulur: 1 doğru, 0 yanlış)
with open("Veri/devam_sonuclari.csv", "w", encoding="utf-8-sig", newline="") as dosya:
    yazici = csv.writer(dosya, delimiter=";")
    yazici.writerow(["yontem", "zincir", "sira", "soru", "arama_sorusu", "kaynak", "cevap",
                     "beklenen_cevap", "sure_sn", "dogru"])
    yazici.writerows(sonuclar)
print("\nSonuçlar Veri/devam_sonuclari.csv dosyasına kaydedildi.")
