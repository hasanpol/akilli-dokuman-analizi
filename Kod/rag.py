# ------------------------------------------------------------------
# rag.py: Projenin RAG motoru ("mutfak").
# PDF okuma, parçalama, vektör veritabanı, arama ve modele gidecek
# istemi hazırlama burada, tek yerde.
# arayuz.py ve test_calistir.py bu dosyadaki fonksiyonları kullanır:
#     from rag import pdf_oku, parcala, ...
# Böylece bir ayarı burada değiştirince ikisi de aynı kodu kullanır.
# ------------------------------------------------------------------
import pymupdf
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma

# Ayarlar: değiştirmek gerekirse sadece buradan değiştirilir.
PARCA_BOYUTU = 500                  # bir parçanın en fazla kaç karakter olacağı
ORTUSME = 50                        # art arda iki parçanın ortak karakter sayısı
EMBEDDING_MODELI = "embeddinggemma" # metni sayı dizisine (vektöre) çeviren model
K = 4                               # bir soru için kaç parça getirileceği

SISTEM_TALIMATI = """Sen bir doküman analiz asistanısın.
Kullanıcıya her zaman düzgün ve doğal Türkçe ile cevap ver.
Cevaplarını kısa ve net tut.
Emin olmadığın bir şeyi uydurma, bilmiyorsan bilmediğini söyle."""


def pdf_oku(pdf_verisi):
    """PDF'in baytlarını alır, her sayfayı sayfa numarasıyla birlikte bir Document olarak döndürür."""
    belge = pymupdf.open(stream=pdf_verisi, filetype="pdf")
    sayfalar = []
    for sayfa_no, sayfa in enumerate(belge, start=1):
        sayfalar.append(Document(page_content=sayfa.get_text(), metadata={"sayfa": sayfa_no}))
    return sayfalar


def parcala(sayfalar):
    """Sayfaları 500 karakterlik, 50 karakter örtüşen parçalara böler."""
    bolucu = RecursiveCharacterTextSplitter(chunk_size=PARCA_BOYUTU, chunk_overlap=ORTUSME)
    return bolucu.split_documents(sayfalar)


def vektor_db_olustur(parcalar):
    """Parçaları embedding modeliyle vektöre çevirir ve bellekte bir Chroma veritabanına koyar."""
    gomme_modeli = OllamaEmbeddings(model=EMBEDDING_MODELI)
    vektor_db = Chroma(embedding_function=gomme_modeli)
    vektor_db.reset_collection()
    vektor_db.add_documents(parcalar)
    return vektor_db


def parca_ara(vektor_db, soru, k=K):
    """Soruya anlamca en yakın k parçayı getirir."""
    return vektor_db.similarity_search(soru, k=k)


def baglam_hazirla(bulunanlar):
    """Bulunan parçaları [Sayfa N] etiketiyle tek metinde birleştirir, geldikleri sayfaları da listeler."""
    baglam = ""
    kaynak_sayfalar = []
    for b in bulunanlar:
        baglam += f"[Sayfa {b.metadata['sayfa']}]\n{b.page_content}\n\n"
        if b.metadata["sayfa"] not in kaynak_sayfalar:
            kaynak_sayfalar.append(b.metadata["sayfa"])
    kaynak_sayfalar.sort()
    return baglam, kaynak_sayfalar


def rag_mesajlari(soru, baglam):
    """Sistem talimatı, doküman parçaları ve sorudan modele gönderilecek mesaj listesini kurar."""
    rag_istemi = "Aşağıda bir dokümandan alınmış parçalar var.\n"
    rag_istemi += "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
    rag_istemi += "Parçalarda soruyla ilgili bilgi yoksa sadece şu cümleyi yaz: Bu bilgi dokümanda yok.\n\n"
    rag_istemi += f"Doküman parçaları:\n\n{baglam}Soru: {soru}"
    return [{"role": "system", "content": SISTEM_TALIMATI}, {"role": "user", "content": rag_istemi}]
