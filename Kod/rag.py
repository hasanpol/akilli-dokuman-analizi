# ------------------------------------------------------------------
# rag.py: Projenin RAG motoru ("mutfak").
# PDF okuma, parçalama, vektör veritabanı, arama ve modele gidecek
# istemi hazırlama burada, tek yerde.
# arayuz.py ve test_calistir.py bu dosyadaki fonksiyonları kullanır:
#     from rag import pdf_oku, parcala, ...
# Böylece bir ayarı burada değiştirince ikisi de aynı kodu kullanır.
#
# Dosya iki bölümden oluşur:
#   1) Temel RAG fonksiyonları (Faz 0): test_calistir.py bunları kullanır,
#      veritabanı bellekte kurulur, değişmedi.
#   2) Doküman kütüphanesi (Faz 3): arayuz.py bunları kullanır,
#      veritabanı diskte (Veri/vektor_db) kalıcıdır.
#   3) Sohbet hafızası (Faz 4): geçmiş penceresi, soruları birleştirme
#      (arayüzde kullanılan) ve soruyu yeniden yazma (karşılaştırma için).
#   4) Sağlamlık (Faz 6): Ollama ve model kontrolü, hataları anlaşılır
#      Türkçe mesaja çevirme. PDF okumada bozuk/şifreli dosya kontrolü
#      ve parçaları paket paket ekleme (ilerleme çubuğu için) de Faz 6'da.
# ------------------------------------------------------------------
import hashlib
import os
import re
import ollama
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

# Kütüphane ayarları (Faz 3)
KUTUPHANE_KLASORU = "Veri/vektor_db"   # Chroma'nın vektörleri diske yazdığı klasör
DOKUMAN_KLASORU = "Veri/dokumanlar"    # yüklenen PDF'lerin kopyaları (PDF Metni sekmesi için)
KOLEKSIYON_ADI = "kutuphane"           # Chroma içindeki tablonun adı
PAKET_BOYUTU = 32                      # kütüphaneye tek seferde eklenen parça sayısı (Faz 6)

# Sohbet hafızası ayarları (Faz 4)
NUM_CTX = 4096        # bağlam penceresi: modelin tek seferde görebildiği en fazla token
GECMIS_SAYISI = 3     # modele gönderilecek son soru-cevap sayısı (geçmiş penceresi)

SISTEM_TALIMATI = """Sen bir doküman analiz asistanısın.
Kullanıcıya her zaman düzgün ve doğal Türkçe ile cevap ver.
Cevaplarını kısa ve net tut.
Emin olmadığın bir şeyi uydurma, bilmiyorsan bilmediğini söyle."""


class PdfOkunamadi(Exception):
    """PDF açılamadığında (bozuk, PDF değil ya da parolalı) pdf_oku'nun verdiği hata (Faz 6).
    Kendi hata türümüz olduğu için arayüz bunu diğer hatalardan ayırıp kullanıcıya mesajını gösterebilir."""


def pdf_oku(pdf_verisi):
    """PDF'in baytlarını alır, her sayfayı sayfa numarasıyla birlikte bir Document olarak döndürür.
    Faz 6: dosya açılamazsa ya da parolalıysa anlaşılır mesajlı PdfOkunamadi hatası verir."""
    try:
        belge = pymupdf.open(stream=pdf_verisi, filetype="pdf")
    except Exception:
        raise PdfOkunamadi("Bu PDF açılamadı. Dosya bozuk ya da gerçek bir PDF değil.")
    if belge.needs_pass:
        raise PdfOkunamadi("Bu PDF parolalı. Parolasız bir kopyasını kaydedip onu yükle.")
    sayfalar = []
    for sayfa_no, sayfa in enumerate(belge, start=1):
        sayfalar.append(Document(page_content=sayfa.get_text(), metadata={"sayfa": sayfa_no}))
    return sayfalar


def parcala(sayfalar, boyut=PARCA_BOYUTU, ortusme=ORTUSME):
    """Sayfaları parçalara böler (varsayılan: 500 karakter, 50 karakter örtüşme).
    boyut ve ortusme (Faz 5): deneylerde farklı değerler denemek için; verilmezse ayarlardaki değerler kullanılır."""
    bolucu = RecursiveCharacterTextSplitter(chunk_size=boyut, chunk_overlap=ortusme)
    return bolucu.split_documents(sayfalar)


def vektor_db_olustur(parcalar, embedding_modeli=EMBEDDING_MODELI):
    """Parçaları embedding modeliyle vektöre çevirir ve bellekte bir Chroma veritabanına koyar.
    embedding_modeli (Faz 5): deneylerde başka bir model denemek için; verilmezse ayarlardaki model kullanılır."""
    gomme_modeli = OllamaEmbeddings(model=embedding_modeli)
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


def rag_mesajlari(soru, baglam, gecmis=None):
    """Sistem talimatı, doküman parçaları ve sorudan modele gönderilecek mesaj listesini kurar.
    gecmis (Faz 4): verilirse son soru-cevaplar sistem talimatıyla soru arasına konur.
    Verilmezse (test_calistir.py böyle çağırır) geçmiş eklenmez.
    Faz 5: "yok" kuralı yumuşatıldı (olcum.py'deki "yumusak" deneyi). Eski kural modeli,
    cevap parçalarda olsa bile "dokümanda yok" demeye itiyordu; 3B doğruluğu %67'den %80'e çıktı."""
    rag_istemi = "Aşağıda bir dokümandan alınmış parçalar var.\n"
    rag_istemi += "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
    rag_istemi += "Cevap parçalarda açıkça ya da farklı kelimelerle geçiyorsa onu kısaca yaz.\n"
    rag_istemi += "Sadece parçaların hiçbiri soruyu cevaplamıyorsa şu cümleyi yaz: Bu bilgi dokümanda yok.\n\n"
    rag_istemi += f"Doküman parçaları:\n\n{baglam}Soru: {soru}"
    mesajlar = [{"role": "system", "content": SISTEM_TALIMATI}]
    if gecmis:
        mesajlar += gecmis
    mesajlar.append({"role": "user", "content": rag_istemi})
    return mesajlar


# ==================================================================
# DOKÜMAN KÜTÜPHANESİ (Faz 3)
# Her parça Chroma'da şu etiketlerle (metadata) saklanır:
#   dosya        : PDF'in adı, ör. "deneme.pdf"
#   parmak_izi   : PDF'in içeriğinden hesaplanan kod (aynı dosya = aynı kod)
#   sayfa        : parçanın geldiği sayfa
#   sayfa_sayisi : PDF'in toplam sayfa sayısı
#   parca_no     : parçanın PDF içindeki sırası (1, 2, 3, ...)
# Kütüphane listesi ayrı bir dosyada tutulmaz; bu etiketlerden çıkarılır.
# ==================================================================

def parmak_izi_hesapla(pdf_verisi):
    """PDF'in baytlarından 16 karakterlik bir parmak izi (SHA-256 özeti) üretir."""
    return hashlib.sha256(pdf_verisi).hexdigest()[:16]


def kutuphaneyi_ac():
    """Diskteki kalıcı Chroma veritabanını açar; klasör yoksa Chroma onu ilk eklemede oluşturur."""
    gomme_modeli = OllamaEmbeddings(model=EMBEDDING_MODELI)
    return Chroma(collection_name=KOLEKSIYON_ADI, embedding_function=gomme_modeli,
                  persist_directory=KUTUPHANE_KLASORU)


def kutuphanede_var_mi(kutuphane, parmak_izi):
    """Bu parmak izine sahip bir doküman kütüphanede varsa True döndürür."""
    bulunan = kutuphane.get(where={"parmak_izi": parmak_izi}, limit=1)
    return len(bulunan["ids"]) > 0


def dokuman_ekle(kutuphane, pdf_verisi, dosya_adi, ilerleme=None):
    """PDF'i okur, parçalar, etiketler ve kütüphaneye ekler. Eklenen parça sayısını döndürür
    (0 ise PDF'te okunabilir metin yok demektir, ör. taranmış PDF).
    Faz 6: parçalar PAKET_BOYUTU'luk paketlerle eklenir. Her paketten sonra, verilmişse,
    ilerleme(oran, metin) çağrılır (oran 0 ile 1 arası; arayüz bununla ilerleme çubuğunu günceller).
    Ekleme yarıda hata verirse eklenmiş parçalar silinir, hata arayüze iletilir."""
    parmak_izi = parmak_izi_hesapla(pdf_verisi)
    sayfalar = pdf_oku(pdf_verisi)
    for s in sayfalar:
        s.metadata["dosya"] = dosya_adi
        s.metadata["parmak_izi"] = parmak_izi
        s.metadata["sayfa_sayisi"] = len(sayfalar)
    parcalar = parcala(sayfalar)
    if len(parcalar) == 0:
        return 0
    for parca_no, p in enumerate(parcalar, start=1):
        p.metadata["parca_no"] = parca_no
    kimlikler = [f"{parmak_izi}_{p.metadata['parca_no']}" for p in parcalar]
    try:
        for bas in range(0, len(parcalar), PAKET_BOYUTU):
            son = bas + PAKET_BOYUTU
            kutuphane.add_documents(parcalar[bas:son], ids=kimlikler[bas:son])
            if ilerleme:
                eklenen = min(son, len(parcalar))
                sayfa = parcalar[eklenen - 1].metadata["sayfa"]
                ilerleme(eklenen / len(parcalar), f"sayfa {sayfa} / {len(sayfalar)}")
    except Exception:
        dokuman_sil(kutuphane, parmak_izi)  # yarım kalan doküman kütüphanede kalmasın
        raise                               # hatayı olduğu gibi arayüze ilet
    os.makedirs(DOKUMAN_KLASORU, exist_ok=True)
    with open(f"{DOKUMAN_KLASORU}/{parmak_izi}.pdf", "wb") as dosya:
        dosya.write(pdf_verisi)
    return len(parcalar)


def kutuphane_listesi(kutuphane):
    """Kütüphanedeki dokümanları listeler: her biri için dosya adı, parmak izi, sayfa ve parça sayısı."""
    veriler = kutuphane.get(include=["metadatas"])
    dokumanlar = {}
    for m in veriler["metadatas"]:
        iz = m["parmak_izi"]
        if iz not in dokumanlar:
            dokumanlar[iz] = {"parmak_izi": iz, "dosya": m["dosya"],
                              "sayfa_sayisi": m["sayfa_sayisi"], "parca_sayisi": 0}
        dokumanlar[iz]["parca_sayisi"] += 1
    return list(dokumanlar.values())


def dokuman_sil(kutuphane, parmak_izi):
    """Dokümanın bütün parçalarını kütüphaneden, PDF kopyasını da diskten siler."""
    kimlikler = kutuphane.get(where={"parmak_izi": parmak_izi})["ids"]
    if kimlikler:
        kutuphane.delete(ids=kimlikler)
    yol = f"{DOKUMAN_KLASORU}/{parmak_izi}.pdf"
    if os.path.exists(yol):
        os.remove(yol)


def dokuman_parcalari(kutuphane, parmak_izi):
    """Bir dokümanın parçalarını PDF'teki sırasıyla (parca_no) döndürür."""
    veriler = kutuphane.get(where={"parmak_izi": parmak_izi}, include=["documents", "metadatas"])
    parcalar = []
    for metin, m in zip(veriler["documents"], veriler["metadatas"]):
        parcalar.append(Document(page_content=metin, metadata=m))
    parcalar.sort(key=lambda p: p.metadata["parca_no"])
    return parcalar


def dokuman_sayfalari(parmak_izi):
    """Dokümanın diskteki kopyasını açar, sayfalarını döndürür (PDF Metni sekmesi için)."""
    with open(f"{DOKUMAN_KLASORU}/{parmak_izi}.pdf", "rb") as dosya:
        return pdf_oku(dosya.read())


def kutuphanede_ara(kutuphane, soru, secili_izler, k=K):
    """Soruya en yakın k parçayı sadece seçili dokümanlarda arar (filtreli arama)."""
    filtre = {"parmak_izi": {"$in": secili_izler}}
    return kutuphane.similarity_search(soru, k=k, filter=filtre)


def kaynaklari_yaz(bulunanlar):
    """Bulunan parçaların kaynağını "dosya – s. 1, 3" biçiminde tek satır metne çevirir."""
    dosya_sayfalari = {}
    for b in bulunanlar:
        dosya = b.metadata["dosya"]
        if dosya not in dosya_sayfalari:
            dosya_sayfalari[dosya] = []
        if b.metadata["sayfa"] not in dosya_sayfalari[dosya]:
            dosya_sayfalari[dosya].append(b.metadata["sayfa"])
    satirlar = []
    for dosya, sayfalar in dosya_sayfalari.items():
        sayfalar.sort()
        satirlar.append(f"{dosya} – s. " + ", ".join(map(str, sayfalar)))
    return "; ".join(satirlar)


# ==================================================================
# SOHBET HAFIZASI (Faz 4)
# Sorun: "Peki bunun cezası ne?" gibi bir devam sorusuyla arama yapınca
# "bunun"un ne olduğu bilinmediği için doğru parça bulunamıyor.
# Çözüm: aramadan önce modele soruyu, sohbete bakarak tek başına
# anlaşılır hâle getirtmek (soruyu yeniden yazma, query rewriting).
# ==================================================================

YENIDEN_YAZMA_TALIMATI = """Görevin: Kullanıcının son sorusunu, önceki sorularına bakarak tek başına anlaşılır bir soruya çevirmek.
Kurallar:
- "Bu", "bunun", "o", "peki" gibi kelimelerin yerine neyi kastettiğini açıkça yaz.
- Soru zaten tek başına anlaşılırsa hiç değiştirmeden aynen yaz.
- Soruyu cevaplama, açıklama ya da yeni bilgi ekleme.
- Sadece tek satırlık soruyu yaz. Başlık, yıldız ya da tırnak işareti kullanma.

Örnekler:
Önceki sorular: Fotosentez nedir?
Son soru: Bunu hangi canlılar yapar?
Yeniden yazılmış soru: Fotosentezi hangi canlılar yapar?

Önceki sorular: Kira sözleşmesi kaç yıllık yapılır?
Son soru: Peki erken bitirilirse ne olur?
Yeniden yazılmış soru: Kira sözleşmesi erken bitirilirse ne olur?

Önceki sorular: Fotosentez nedir?
Son soru: Kahve nasıl demlenir?
Yeniden yazılmış soru: Kahve nasıl demlenir?"""


def gecmisi_kisalt(mesajlar, n=GECMIS_SAYISI):
    """Sohbetin sadece son n soru-cevabını (2n mesaj) döndürür (geçmiş penceresi).
    Mesajlardaki "kaynaklar", "parcalar" gibi ek bilgiler atılır; modele sadece rol ve metin gider."""
    son_mesajlar = mesajlar[-2 * n:]
    return [{"role": m["role"], "content": m["content"]} for m in son_mesajlar]


def ilk_soru_satiri(metin):
    """Modelin çıktısından yıldız, tırnak ve "Yeniden yazılmış soru:" başlığını temizler,
    ilk dolu satırı döndürür (küçük model bazen başlık ya da açıklama ekliyor)."""
    for satir in metin.splitlines():
        satir = satir.replace("Yeniden yazılmış soru:", "")
        for isaret in ["*", '"', "“", "”"]:
            satir = satir.replace(isaret, "")
        satir = satir.strip()
        if satir:
            return satir
    return ""


def soruyu_yeniden_yaz(model, gecmis, soru):
    """Önceki sorulara bakarak son soruyu tek başına anlaşılır hâle getirir; aramada bu soru kullanılır.
    Modele asistanın cevapları değil, sadece kullanıcının önceki soruları verilir: cevaplar uzun,
    içlerindeki "Sayfa 3" gibi ifadeler yeniden yazılan soruya karışıyordu (ilk denemede görüldü).
    Geçmiş boşsa (sohbetin ilk sorusu) modele hiç sormadan soruyu aynen döndürür."""
    onceki_sorular = [m["content"] for m in gecmis if m["role"] == "user"]
    if not onceki_sorular:
        return soru
    istem = (f"{YENIDEN_YAZMA_TALIMATI}\n\nŞimdi senin sıran:\n"
             f"Önceki sorular: {' / '.join(onceki_sorular)}\n"
             f"Son soru: {soru}\n"
             f"Yeniden yazılmış soru:")
    cevap = model.invoke([{"role": "user", "content": istem}])
    yeni_soru = ilk_soru_satiri(cevap.content)
    # Güvenlik kemeri: çıktı boşsa ya da sorudan çok uzunsa (model cevap/yorum yazmış demektir)
    # orijinal soruyla devam edilir.
    if not yeni_soru or len(yeni_soru) > 3 * len(soru) + 80:
        return soru
    return yeni_soru


# Bir önceki konuya bağlanan kelimeler. Soruda bunlardan biri varsa devam sorusu sayılır.
BAGLANTI_KELIMELERI = {"bu", "bunu", "bunun", "buna", "bunda", "bundan", "bunlar", "bunları", "bunların",
                       "şu", "şunu", "şunun", "o", "onu", "onun", "ona", "onda", "ondan", "onlar", "onları",
                       "peki", "neden", "niye", "niçin", "ayrıca", "ikincisi", "diğeri"}


def devam_sorusu_mu(soru):
    """Soruda "bu", "bunun", "peki", "neden" gibi bir bağlantı kelimesi varsa True döndürür.
    re.findall soruyu noktalama işaretlerinden ayırıp kelimelere böler."""
    kelimeler = re.findall(r"\w+", soru.lower())
    return any(k in BAGLANTI_KELIMELERI for k in kelimeler)


def arama_sorusu_birlestir(gecmis, soru, n=2):
    """Modele hiç sormadan, kullanıcının son n sorusunu yeni sorunun önüne ekler.
    Ör. "Embedding nedir? Bu işi hangi model yapar?" Arama bu birleşik metinle yapılır;
    "bu"nun neyi kastettiği önceki sorudan gelir. Arayüzde kullanılan yöntem budur:
    10 devam sorusunda 8/10 doğru (yeniden yazma 3B ile 7/10), model çağrısı olmadığı için
    ek süre yok ve uydurma yapamaz. soruyu_yeniden_yaz karşılaştırma için duruyor (devam_testi.py).
    Konu değişince (ör. İSG sorularından sonra "Embedding nedir?") birleştirme aramayı eski
    konuya çekiyordu; bu yüzden sadece devam sorularında birleştirilir, diğerleri aynen aranır."""
    if not devam_sorusu_mu(soru):
        return soru
    onceki_sorular = [m["content"] for m in gecmis if m["role"] == "user"]
    return " ".join(onceki_sorular[-n:] + [soru])


# ==================================================================
# SAĞLAMLIK (Faz 6)
# Ollama kapalıysa ya da model indirilmemişse kırmızı Python hatası
# yerine ne yapılacağını söyleyen Türkçe bir mesaj üretir.
# ==================================================================

OLLAMA_KAPALI_MESAJI = ("Ollama çalışmıyor. Başlat menüsünden Ollama'yı aç, "
                        "sağ altta simgesi görünene kadar bekle, sonra tekrar dene.")


def ollama_durumu(gerekli_modeller):
    """Ollama'ya bağlanıp gerekli modellerin indirilmiş olduğunu kontrol eder.
    Her şey yolundaysa None, sorun varsa kullanıcıya gösterilecek mesajı döndürür."""
    try:
        yuklu = [m.model for m in ollama.list().models]
    except Exception:
        return OLLAMA_KAPALI_MESAJI
    # Ollama etiketsiz modelleri "embeddinggemma:latest" diye listeler; iki yazımı da kabul et.
    eksikler = [ad for ad in gerekli_modeller if ad not in yuklu and f"{ad}:latest" not in yuklu]
    if not eksikler:
        return None
    komutlar = "\n".join(f"`ollama pull {ad}`  " for ad in eksikler)
    return ("Şu model(ler) indirilmemiş: " + ", ".join(eksikler) +
            ". Bir terminal açıp şu komutu yaz, indirme bitince sayfayı yenile:\n\n" + komutlar)


def hata_mesaji(hata, model_adi=""):
    """Ollama ya da model çağrısında çıkan bir hatayı kullanıcıya gösterilecek Türkçe mesaja çevirir."""
    # Ollama hiç açık değil (bağlantı kurulamadı; httpx kütüphanesinin hatası ConnectError adını taşır)
    if isinstance(hata, ConnectionError) or type(hata).__name__ == "ConnectError":
        return OLLAMA_KAPALI_MESAJI
    if isinstance(hata, ollama.ResponseError) and hata.status_code == 404:  # model indirilmemiş
        bulunan = re.search(r"model '([^']+)' not found", str(hata))
        ad = bulunan.group(1) if bulunan else model_adi
        return (f"'{ad}' modeli indirilmemiş. Bir terminal açıp şu komutu yaz, "
                f"indirme bitince tekrar dene:\n\n`ollama pull {ad}`")
    return ("Ollama bir hata verdi. Ollama'yı sağ alttaki simgesinden kapatıp (Quit Ollama) "
            f"Başlat menüsünden yeniden aç ve tekrar dene.\n\nAyrıntı: {hata}")
