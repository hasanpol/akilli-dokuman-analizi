import csv
import time
import pymupdf
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma

SISTEM_TALIMATI = """Sen bir doküman analiz asistanısın.
Kullanıcıya her zaman düzgün ve doğal Türkçe ile cevap ver.
Cevaplarını kısa ve net tut.
Emin olmadığın bir şeyi uydurma, bilmiyorsan bilmediğini söyle."""
MODELLER = ["ministral-3:3b", "ministral-3:8b"]

# 1) Test setini oku
with open("Veri/test_seti.csv", encoding="utf-8-sig") as dosya:
    okuyucu = csv.DictReader(dosya, delimiter=";")
    sorular = list(okuyucu)
print(f"{len(sorular)} soru okundu.")

# 2) PDF'i sayfa sayfa oku
belge = pymupdf.open("Veri/deneme.pdf")
sayfalar = []
for sayfa_no, sayfa in enumerate(belge, start=1):
    sayfalar.append(Document(page_content=sayfa.get_text(), metadata={"sayfa": sayfa_no}))

# 3) Parçala
bolucu = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
parcalar = bolucu.split_documents(sayfalar)
print(f"{len(parcalar)} parça oluşturuldu.")

# 4) Vektör veritabanına koy
gomme_modeli = OllamaEmbeddings(model="embeddinggemma")
vektor_db = Chroma(embedding_function=gomme_modeli)
vektor_db.reset_collection()
vektor_db.add_documents(parcalar)

# 5) Retrieval testi ve bağlamın hazırlanması
bulunan_sayisi = 0
olan_soru_sayisi = 0
for s in sorular:
    bulunanlar = vektor_db.similarity_search(s["soru"], k=4)
    getirilen_sayfalar = []
    baglam = ""
    for b in bulunanlar:
        baglam += f"[Sayfa {b.metadata['sayfa']}]\n{b.page_content}\n\n"
        if b.metadata["sayfa"] not in getirilen_sayfalar:
            getirilen_sayfalar.append(b.metadata["sayfa"])
    getirilen_sayfalar.sort()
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
        rag_istemi = "Aşağıda bir dokümandan alınmış parçalar var.\n"
        rag_istemi += "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
        rag_istemi += "Parçalarda soruyla ilgili bilgi yoksa sadece şu cümleyi yaz: Bu bilgi dokümanda yok.\n\n"
        rag_istemi += f"Doküman parçaları:\n\n{s['baglam']}Soru: {s['soru']}"
        mesajlar = [{"role": "system", "content": SISTEM_TALIMATI}, {"role": "user", "content": rag_istemi}]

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