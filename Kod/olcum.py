# ------------------------------------------------------------------
# olcum.py: Faz 5 ölçüm betiği (cevap kalitesi deneyleri).
#
# Ne yapar?
#   1) Veri/test_seti_v2.csv'deki soruları okur (63 soru, 2 doküman).
#   2) İki PDF'i verilen ayarlarla (parça boyutu, örtüşme, embedding modeli)
#      bellekte bir Chroma veritabanına koyar. Diskteki kütüphaneye dokunmaz.
#   3) ARAMA ölçümü: her soru için kanıt cümlesini içeren parçanın kaçıncı
#      sırada geldiğine bakar ve Recall@k'yi hesaplar (k = 1, 2, 4, 6, 8).
#   4) ÜRETİM ölçümü (isteğe bağlı, --model verilirse): soruyu modele sorar,
#      cevabı kaydeder. "Dokümanda yok" soruları otomatik puanlanır, diğerleri
#      elle puanlanmak üzere boş bırakılır.
#   5) Soru soru sonuçları Veri/olcumler/<etiket>.csv'ye, deneyin özeti
#      Veri/deneyler.csv'ye bir satır olarak yazılır.
#
# Örnek kullanım (VS Code terminalinde, C:\Bitirmeprojesi klasöründeyken):
#   python Kod\olcum.py --etiket baseline                        (sadece arama)
#   python Kod\olcum.py --etiket baseline_3b --model ministral-3:3b
#   python Kod\olcum.py --etiket boyut300 --boyut 300 --ortusme 30
#
# test_calistir.py (eski 18 soruluk test) olduğu gibi duruyor; o, her
# değişiklikten sonra "bir şey bozuldu mu?" kontrolü (regresyon) için.
# ------------------------------------------------------------------
import argparse
import csv
import os
import re
import time
from datetime import datetime
from langchain_ollama import ChatOllama
from rag import (pdf_oku, parcala, vektor_db_olustur, baglam_hazirla, rag_mesajlari,
                 arama_sorusu_birlestir, gecmisi_kisalt, SISTEM_TALIMATI,
                 PARCA_BOYUTU, ORTUSME, EMBEDDING_MODELI, K, NUM_CTX)

TEST_SETI = "Veri/test_seti_v2.csv"
DOKUMANLAR = ["Veri/deneme.pdf", "Veri/isg_kanunu_6331.pdf"]
SONUC_KLASORU = "Veri/olcumler"
DENEYLER_DOSYASI = "Veri/deneyler.csv"
K_DEGERLERI = [1, 2, 4, 6, 8]          # Recall@k'nin hesaplanacağı k değerleri
KATEGORILER = ["basit", "sayi", "coklu", "devam"]   # "yok" kategorisinde kanıt olmadığı için arama ölçülmez

# ÜRETİM DENEYLERİ: modele giden istemin (prompt) farklı sürümleri.
# "mevcut" rag.py'deki istemi kullanır (Faz 5'ten sonra bu, "yumusak" ile aynıdır).
# "eski" Faz 5 öncesi kuraldır. Diğerleri her seferinde TEK bir
# şeyi değiştirir; böylece farkın neden kaynaklandığı bilinir.
# Kazanan sürüm sonra rag.py'ye taşınır.
ISTEM_KURALLARI = {
    # Faz 5 öncesi kural (başlangıç ölçümü bununla yapıldı)
    "eski": ("Aşağıda bir dokümandan alınmış parçalar var.\n"
               "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
               "Parçalarda soruyla ilgili bilgi yoksa sadece şu cümleyi yaz: Bu bilgi dokümanda yok.\n\n"),
    # Değişiklik 1: "yok" demeyi zorlaştır; dolaylı geçen bilgiyle de cevap verilebileceğini söyle
    "yumusak": ("Aşağıda bir dokümandan alınmış parçalar var.\n"
                "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
                "Cevap parçalarda açıkça ya da farklı kelimelerle geçiyorsa onu kısaca yaz.\n"
                "Sadece parçaların hiçbiri soruyu cevaplamıyorsa şu cümleyi yaz: Bu bilgi dokümanda yok.\n\n"),
    # Değişiklik 2: önce parçaları dikkatle okuyup cevabı içeren cümleyi bulmasını iste
    "once_bul": ("Aşağıda bir dokümandan alınmış parçalar var.\n"
                 "Önce parçaları dikkatle oku ve soruyu cevaplayan cümleyi bul.\n"
                 "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
                 "Parçalarda soruyla ilgili bilgi yoksa sadece şu cümleyi yaz: Bu bilgi dokümanda yok.\n\n"),
    # Değişiklik 3: cevabın sonunda kaynak sayfayı yazdır (kaynak göstermeye zorlamak)
    "kaynakli": ("Aşağıda bir dokümandan alınmış parçalar var.\n"
                 "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
                 "Cevabın sonuna bilgiyi aldığın sayfayı (Sayfa N) biçiminde yaz.\n"
                 "Parçalarda soruyla ilgili bilgi yoksa sadece şu cümleyi yaz: Bu bilgi dokümanda yok.\n\n"),
    # Değişiklik 4: yumuşak kural + düz metin (yıldız, başlık gibi Markdown işaretleri olmasın)
    "yumusak_duz": ("Aşağıda bir dokümandan alınmış parçalar var.\n"
                    "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
                    "Cevap parçalarda açıkça ya da farklı kelimelerle geçiyorsa onu kısaca yaz.\n"
                    "Sadece parçaların hiçbiri soruyu cevaplamıyorsa şu cümleyi yaz: Bu bilgi dokümanda yok.\n"
                    "Cevabı düz metin olarak yaz; yıldız (*) ve başlık gibi biçimlendirme işaretleri kullanma.\n\n"),
}


def istem_kur(istem, soru, baglam, gecmis):
    """rag_mesajlari'nin deney sürümü: istem adına göre kuralı seçer, gerisi aynıdır.
    "mevcut" seçilirse doğrudan rag.py'deki fonksiyon kullanılır (birebir aynı olsun diye)."""
    if istem == "mevcut":
        return rag_mesajlari(soru, baglam, gecmis)
    rag_istemi = ISTEM_KURALLARI[istem] + f"Doküman parçaları:\n\n{baglam}Soru: {soru}"
    mesajlar = [{"role": "system", "content": SISTEM_TALIMATI}]
    if gecmis:
        mesajlar += gecmis
    mesajlar.append({"role": "user", "content": rag_istemi})
    return mesajlar


def bosluklari_duzelt(metin):
    """Satır sonlarını ve art arda boşlukları tek boşluğa çevirir.
    PDF'ten gelen metinde satır sonları rastgele yerlerde olduğu için
    kanıt cümlesini aramadan önce iki tarafı da bu şekilde düzeltiriz."""
    return re.sub(r"\s+", " ", metin).strip()


def test_setini_oku():
    """Test setini okur. Her soru bir sözlük (dict) olur.
    kanit sütunundaki "|" işaretiyle ayrılmış kanıtlar listeye,
    onceki_sorular sütunundaki "/" ile ayrılmış sorular listeye çevrilir."""
    with open(TEST_SETI, encoding="utf-8-sig") as dosya:
        sorular = list(csv.DictReader(dosya, delimiter=";"))
    for s in sorular:
        s["kanitlar"] = [k.strip() for k in s["kanit"].split("|") if k.strip()]
        s["onceki_liste"] = [o.strip() for o in s["onceki_sorular"].split(" / ") if o.strip()]
    return sorular


def kutuphane_kur(boyut, ortusme, embedding_modeli):
    """İki PDF'i okur, parçalar ve bellekte bir Chroma veritabanına koyar.
    Her parçaya hangi dosyadan geldiği (dosya) etiketi eklenir."""
    tum_parcalar = []
    for yol in DOKUMANLAR:
        with open(yol, "rb") as dosya:
            sayfalar = pdf_oku(dosya.read())
        for sayfa in sayfalar:
            sayfa.metadata["dosya"] = os.path.basename(yol)
        tum_parcalar += parcala(sayfalar, boyut, ortusme)
    vektor_db = vektor_db_olustur(tum_parcalar, embedding_modeli)
    return vektor_db, len(tum_parcalar)


def kanit_siralari(soru, bulunanlar):
    """Her kanıt cümlesi için, onu içeren ilk parçanın sırasını (1, 2, 3, ...) bulur.
    Kanıt gelen parçaların hiçbirinde yoksa sıra None olur.
    Parçanın doğru dokümandan gelmesi de şarttır."""
    siralar = []
    for kanit in soru["kanitlar"]:
        bulunan_sira = None
        for sira, parca in enumerate(bulunanlar, start=1):
            if parca.metadata["dosya"] != soru["dokuman"]:
                continue
            if bosluklari_duzelt(kanit) in bosluklari_duzelt(parca.page_content):
                bulunan_sira = sira
                break
        siralar.append(bulunan_sira)
    return siralar


def k_icinde_mi(siralar, k):
    """Bütün kanıtlar ilk k parça içinde geldiyse True döndürür (Recall@k için)."""
    return all(sira is not None and sira <= k for sira in siralar)


def arama_sorusu(soru, gecmis):
    """Arayüzdeki gibi: devam sorusuysa önceki sorularla birleştirir, değilse aynen döndürür."""
    return arama_sorusu_birlestir(gecmis, soru)


def arama_olc(vektor_db, sorular):
    """Her soru için en yakın max(K_DEGERLERI) parçayı getirir ve kanıt sıralarını kaydeder.
    Devam sorularında geçmiş olarak önceki kullanıcı soruları verilir."""
    en_buyuk_k = max(K_DEGERLERI)
    for s in sorular:
        gecmis = [{"role": "user", "content": o} for o in s["onceki_liste"]]
        s["arama_sorusu"] = arama_sorusu(s["soru"], gecmis)
        s["bulunanlar"] = vektor_db.similarity_search(s["arama_sorusu"], k=en_buyuk_k)
        if s["kategori"] != "yok":
            s["siralar"] = kanit_siralari(s, s["bulunanlar"])


def recall_hesapla(sorular, k, kategori=None):
    """Recall@k: kanıtı ilk k parçada gelen soruların oranı (0 ile 1 arası).
    kategori verilirse sadece o kategorideki sorular sayılır."""
    secilenler = [s for s in sorular if s["kategori"] != "yok"
                  and (kategori is None or s["kategori"] == kategori)]
    if not secilenler:
        return None
    bulunan = sum(1 for s in secilenler if k_icinde_mi(s["siralar"], k))
    return bulunan / len(secilenler)


def cevapla(model, vektor_db, soru, gecmis, k, istem="mevcut"):
    """Arayüzdekiyle aynı adımlar: arama sorusunu hazırla, k parça getir,
    istemi kur, modele sor. Cevap metnini ve süresini döndürür."""
    bulunanlar = vektor_db.similarity_search(arama_sorusu(soru, gecmis), k=k)
    baglam, _ = baglam_hazirla(bulunanlar)
    mesajlar = istem_kur(istem, soru, baglam, gecmisi_kisalt(gecmis) if gecmis else None)
    baslangic = time.perf_counter()
    cevap = model.invoke(mesajlar)
    sure = time.perf_counter() - baslangic
    return cevap.content, sure


def uretim_olc(model_adi, vektor_db, sorular, k, istem="mevcut"):
    """Her soruyu modele sorar. Devam sorularında önce önceki sorular sorulur,
    onların cevapları da geçmişe eklenir (gerçek sohbetteki gibi)."""
    model = ChatOllama(model=model_adi, temperature=0, num_ctx=NUM_CTX)
    model.invoke("Merhaba")   # modeli belleğe yükle, ilk soru süresi şişmesin
    for s in sorular:
        gecmis = []
        for onceki in s["onceki_liste"]:
            onceki_cevap, _ = cevapla(model, vektor_db, onceki, gecmis, k, istem)
            gecmis += [{"role": "user", "content": onceki},
                       {"role": "assistant", "content": onceki_cevap}]
        cevap, sure = cevapla(model, vektor_db, s["soru"], gecmis, k, istem)
        s["cevap"] = cevap.replace("\n", " ")
        s["sure"] = sure
        s["yok_dedi"] = yok_dedi_mi(cevap)
        print(f"  {s['no']:>2}: {sure:.1f} sn")


def yok_dedi_mi(cevap):
    """Cevap "bilgi dokümanda yok" anlamına geliyorsa True döndürür.
    Model bazen "Dokümanda bilgi yok." ya da "Dokümanda bu bilgi yok." gibi farklı
    sözler kullanıyor; hepsini yakalamak için birkaç kalıba bakılır."""
    metin = cevap.lower().replace("*", "")
    kaliplar = ["dokümanda yok", "dokümanda bilgi yok", "dokümanda bu bilgi yok"]
    return any(k in metin for k in kaliplar)


def virgullu(sayi, basamak=2):
    """0.8125 -> "0,81": Excel Türkçe ayarda ondalık virgül bekler."""
    return "" if sayi is None else str(round(sayi, basamak)).replace(".", ",")


def soru_sonuclarini_yaz(etiket, sorular, k, model_adi):
    """Her sorunun sonucunu Veri/olcumler/<etiket>.csv'ye yazar."""
    os.makedirs(SONUC_KLASORU, exist_ok=True)
    yol = f"{SONUC_KLASORU}/{etiket}.csv"
    with open(yol, "w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.writer(dosya, delimiter=";")
        yazici.writerow(["no", "dokuman", "kategori", "soru", "arama_sorusu", "beklenen_cevap", "kanit",
                         "kanit_sirasi", f"recall@{k}", "getirilen", "cevap", "yok_dedi", "sure_sn",
                         "dogruluk"])
        for s in sorular:
            if s["kategori"] == "yok":
                sira_metni, bulundu = "", ""
            else:
                sira_metni = ", ".join("-" if r is None else str(r) for r in s["siralar"])
                bulundu = "evet" if k_icinde_mi(s["siralar"], k) else "hayır"
            getirilen = "; ".join(f"{p.metadata['dosya']} s.{p.metadata['sayfa']}"
                                  for p in s["bulunanlar"][:k])
            dogruluk = ""
            if model_adi and s["kategori"] == "yok":
                dogruluk = 2 if s["yok_dedi"] else 0   # yok sorusunda doğru cevap "dokümanda yok"
            yazici.writerow([s["no"], s["dokuman"], s["kategori"], s["soru"], s["arama_sorusu"],
                             s["beklenen_cevap"], s["kanit"], sira_metni, bulundu, getirilen,
                             s.get("cevap", ""), ("evet" if s.get("yok_dedi") else "hayır") if model_adi else "",
                             virgullu(s.get("sure")), dogruluk])
    return yol


def deneyi_kaydet(ayarlar, sorular, parca_sayisi):
    """Deneyin özetini Veri/deneyler.csv'ye bir satır olarak ekler (dosya yoksa başlıkla oluşturur)."""
    k = ayarlar["k"]
    basliklar = (["tarih", "etiket", "aciklama", "parca_boyutu", "ortusme", "embedding", "k",
                  "parca_sayisi"]
                 + [f"recall@{x}" for x in K_DEGERLERI]
                 + [f"recall@{k}_{kat}" for kat in KATEGORILER]
                 + ["model", "yok_dogru", "ort_sure_sn", "istem", "yanlis_yok"])
    satir = [datetime.now().strftime("%Y-%m-%d %H:%M"), ayarlar["etiket"], ayarlar["aciklama"],
             ayarlar["boyut"], ayarlar["ortusme"], ayarlar["embedding"], k, parca_sayisi]
    satir += [virgullu(recall_hesapla(sorular, x)) for x in K_DEGERLERI]
    satir += [virgullu(recall_hesapla(sorular, k, kat)) for kat in KATEGORILER]
    if ayarlar["model"]:
        yoklar = [s for s in sorular if s["kategori"] == "yok"]
        yok_dogru = f"{sum(1 for s in yoklar if s['yok_dedi'])}/{len(yoklar)}"
        ort_sure = sum(s["sure"] for s in sorular) / len(sorular)
        # yanlış "yok": cevabı dokümanda olan bir soruya "dokümanda yok" demesi
        digerleri = [s for s in sorular if s["kategori"] != "yok"]
        yanlis_yok = f"{sum(1 for s in digerleri if s['yok_dedi'])}/{len(digerleri)}"
        satir += [ayarlar["model"], yok_dogru, virgullu(ort_sure), ayarlar["istem"], yanlis_yok]
    else:
        satir += ["", "", "", "", ""]
    # Dosya yoksa ya da eski başlıkla yazılmışsa (sütun eklendiyse) önce başlığı güncelle
    eski_satirlar = []
    if os.path.exists(DENEYLER_DOSYASI):
        with open(DENEYLER_DOSYASI, encoding="utf-8-sig") as dosya:
            eski_satirlar = list(csv.reader(dosya, delimiter=";"))[1:]
    with open(DENEYLER_DOSYASI, "w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.writer(dosya, delimiter=";")
        yazici.writerow(basliklar)
        yazici.writerows(eski_satirlar)
        yazici.writerow(satir)


def ayarlari_oku():
    """Terminalden verilen ayarları okur. Verilmeyen ayar rag.py'deki değeri alır."""
    okuyucu = argparse.ArgumentParser(description="Faz 5 ölçüm betiği")
    okuyucu.add_argument("--etiket", required=True, help="deneyin kısa adı, ör. baseline")
    okuyucu.add_argument("--aciklama", default="", help="neyin değiştiği, ör. 'parça boyutu 300'")
    okuyucu.add_argument("--boyut", type=int, default=PARCA_BOYUTU)
    okuyucu.add_argument("--ortusme", type=int, default=ORTUSME)
    okuyucu.add_argument("--embedding", default=EMBEDDING_MODELI)
    okuyucu.add_argument("--k", type=int, default=K, help="modele kaç parça gönderileceği")
    okuyucu.add_argument("--model", default="", help="verilirse üretim de ölçülür, ör. ministral-3:3b")
    okuyucu.add_argument("--istem", default="mevcut", choices=["mevcut"] + list(ISTEM_KURALLARI),
                         help="üretim deneyinde kullanılacak istem sürümü")
    return vars(okuyucu.parse_args())


def main():
    ayarlar = ayarlari_oku()
    sorular = test_setini_oku()
    print(f"{len(sorular)} soru okundu. Ayarlar: parça {ayarlar['boyut']}/{ayarlar['ortusme']}, "
          f"embedding {ayarlar['embedding']}, k={ayarlar['k']}")

    vektor_db, parca_sayisi = kutuphane_kur(ayarlar["boyut"], ayarlar["ortusme"], ayarlar["embedding"])
    print(f"{parca_sayisi} parça oluşturuldu.")

    arama_olc(vektor_db, sorular)
    for k in K_DEGERLERI:
        print(f"Recall@{k}: {recall_hesapla(sorular, k):.2f}")
    for kat in KATEGORILER:
        print(f"  Recall@{ayarlar['k']} {kat}: {recall_hesapla(sorular, ayarlar['k'], kat):.2f}")

    if ayarlar["model"]:
        print(f"\nÜretim ölçümü: {ayarlar['model']}")
        print(f"İstem: {ayarlar['istem']}")
        uretim_olc(ayarlar["model"], vektor_db, sorular, ayarlar["k"], ayarlar["istem"])

    yol = soru_sonuclarini_yaz(ayarlar["etiket"], sorular, ayarlar["k"], ayarlar["model"])
    deneyi_kaydet(ayarlar, sorular, parca_sayisi)
    print(f"\nSoru soru sonuçlar: {yol}\nÖzet satırı: {DENEYLER_DOSYASI}")


if __name__ == "__main__":
    main()
