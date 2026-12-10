import base64
import time
import streamlit as st
from langchain_ollama import ChatOllama
# RAG motoru (PDF okuma, parçalama, arama, istem) ve doküman kütüphanesi Kod/rag.py dosyasında.
from rag import (SISTEM_TALIMATI, baglam_hazirla, rag_mesajlari, parmak_izi_hesapla, kutuphaneyi_ac,
                 kutuphanede_var_mi, dokuman_ekle, kutuphane_listesi, dokuman_sil, dokuman_parcalari,
                 dokuman_sayfalari, kutuphanede_ara, kaynaklari_yaz)
# Kayıt sistemi (her soru-cevabı Veri/kayit.csv'ye yazar) Kod/kayit.py dosyasında.
from kayit import kayit_yaz

# ------------------------------------------------------------------
# GÖRÜNÜM (CSS): Streamlit'in kendi ayarlarıyla yapılamayan her şey
# burada, tek yerde. Renkler, logo ve sekme başlığı CSS ile değil,
# .streamlit/config.toml, st.set_page_config ve st.logo ile yapılıyor.
# "KAMPUS_RESMI" kelimesi aşağıda kampüs fotoğrafının verisiyle değişiyor.
# ------------------------------------------------------------------
TASARIM_CSS = """
<style>
/* Ortak renk tanımı: kenar menüsü ve sekme içerikleri bu yarı saydam koyu gri rengi kullanır.
   Rengi ya da saydamlığı değiştirmek için sadece bu satırı değiştirmek yeterli
   (son sayı saydamlık: 0 = tamamen saydam, 1 = tamamen dolu). */
:root {
    --yari-saydam-zemin: rgba(46, 46, 46, 0.6);
}

/* Uygulamanın en dış kutusunu ayrı bir katman grubu yapar.
   Böylece aşağıdaki bulanık fotoğraf, sayfanın siyah zemininin ÜSTÜNDE,
   yazıların ve balonların ise ALTINDA kalır. */
[data-testid="stApp"] {
    isolation: isolate;
}

/* Bütün ekranın arka planına kampüs fotoğrafını koyar.
   Fotoğraf ayrı bir görünmez katmana (::before) konur ve SADECE bu katman
   hafifçe bulanıklaştırılır; yazılar ve balonlar bu katmanın üstünde olduğu için net kalır.
   "cover": fotoğraf ekranın tamamını kaplar; ekran oranı farklıysa büyütülüp kenarlardan kırpılır.
   Fotoğrafın üstüne %55 siyah katman eklenir ki beyaz yazılar okunsun. */
[data-testid="stApp"]::before {
    content: "";
    position: fixed;
    inset: -10px;  /* bulanıklığın kenarlarda yaptığı soluk çerçeveyi ekran dışına iter */
    background-image:
        linear-gradient(rgba(0, 0, 0, 0.55), rgba(0, 0, 0, 0.55)),
        url("data:image/png;base64,KAMPUS_RESMI");
    background-size: cover;
    background-position: center;
    filter: blur(2px);
    z-index: -1;
    pointer-events: none;
}

/* Üstteki barı (menü düğmelerinin olduğu şerit) şeffaf yapar; fotoğraf oraya da gelsin. */
[data-testid="stHeader"] {
    background: transparent !important;
}

/* Alttaki mesaj yazma alanının siyah şeridini şeffaf yapar; fotoğraf oraya da gelsin. */
[data-testid="stBottom"] > div {
    background: transparent !important;
}

/* Sol kenar menüsünü yarı saydam koyu gri yapar (renk en üstteki ortak tanımdan gelir):
   arkasından fotoğraf görünür.
   (Yazıların açık renkli olması config.toml'daki [theme.sidebar] ayarlarından geliyor.) */
[data-testid="stSidebar"] {
    background-color: var(--yari-saydam-zemin) !important;
}

/* Mesaj yazma kutusunu siyah olmaktan çıkarır: çok hafif beyazımsı, neredeyse saydam bir zemin verir.
   "backdrop-filter" kutunun ARKASINDA kalan fotoğrafı ekstra bulanıklaştırır;
   kutunun içindeki yazı, "+" ve gönder butonu bundan etkilenmez, net kalır. */
[data-testid="stChatInput"] > div {
    background-color: rgba(255, 255, 255, 0.10) !important;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
}

/* Bütün sohbet balonlarını ekran genişliğinde değil, içindeki yazı kadar geniş yapar.
   Yazı uzunsa balon en fazla alanın %75'i kadar genişler, sonra satır kaydırır. */
[data-testid="stChatMessage"] {
    width: fit-content !important;
    max-width: 75%;
}

/* Benim mesajımı sağa yaslar, avatarı da balonun sağ tarafına alır,
   balonu saydam yeşil yapar (%70 dolu, %30 saydam). */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    align-self: flex-end;
    flex-direction: row-reverse;
    background-color: rgba(1, 105, 44, 0.7) !important;
    padding: 1rem !important;
}

/* Benim mesaj balonumdaki bütün yazıları beyaz yapar. */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"],
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] * {
    color: #FFFFFF !important;
}

/* Asistanın cevabını sola yaslar, balonu saydam beyaz yapar (%70 dolu, %30 saydam). */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    align-self: flex-start;
    background-color: rgba(255, 255, 255, 0.7) !important;
    padding: 1rem !important;
}

/* Asistanın balonundaki bütün yazıları (kaynak sayfalar notu dahil) siyah yapar. */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"],
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] * {
    color: #000000 !important;
}

/* Benim avatar ikonumu beyaz kare içinde yeşil yapar (normalde kırmızı, okul renklerine uymuyor). */
[data-testid="stChatMessageAvatarUser"] {
    background-color: #FFFFFF !important;
    color: #01692C !important;
}

/* Asistanın avatar ikonunu siyah kare içinde beyaz yapar. */
[data-testid="stChatMessageAvatarAssistant"] {
    background-color: #000000 !important;
    color: #FFFFFF !important;
}

/* Gönder butonunu büyütür (Streamlit'te 32 piksel, burada 44 piksel). */
[data-testid="stChatInputSubmitButton"] {
    width: 2.75rem !important;
    height: 2.75rem !important;
}

/* Gönder butonunun içindeki ok işaretini de büyütür. */
[data-testid="stChatInputSubmitButton"] svg {
    width: 1.6rem !important;
    height: 1.6rem !important;
}

/* PDF yükleme düğmesini mesaj kutusunun soluna değil sağına, gönder butonunun yanına taşır.
   (Streamlit bu düğmeyi "order: -1" ile en başa koyuyor; "order: 0" ile normal sırasına dönüyor,
   "margin-left: auto" ile de sağa yaslanıyor.) */
[data-testid="stChatInput"] div:has(> [data-testid="stChatInputFileUploadButton"]) {
    order: 0 !important;
    margin-left: auto !important;
}

/* Gönder butonu, mesaj kutusu boşken de yeşil kalsın (Streamlit boşken griye çeviriyor).
   Hafif soluk bırakılır ki "henüz gönderilecek bir şey yok" olduğu anlaşılsın. */
[data-testid="stChatInputSubmitButton"]:disabled {
    background-color: #01692C !important;
    color: #FFFFFF !important;
    opacity: 0.5;
}

/* Sağ alt köşeye küçük, sabit "Made By Hasan PÖL" yazısı koyar (harfler yazıldığı gibi kalır).
   Mesaj kutusunun altındaki boşlukta durur, kutunun üstüne binmez
   ve tıklamaları engellemez. */
[data-testid="stApp"]::after {
    content: "Made By Hasan PÖL";
    position: fixed;
    right: 16px;
    bottom: 8px;
    z-index: 999;
    font-size: 12px;
    color: #FFFFFF;
    opacity: 0.85;
    pointer-events: none;
}

/* Sekme başlıklarının (Sohbet, PDF Metni, ...) durduğu şeride yarı saydam koyu zemin verir;
   başlıklar fotoğrafın üstünde okunur olsun. */
[data-testid="stTabs"] [role="tablist"] {
    background-color: rgba(0, 0, 0, 0.5);
    border-radius: 0.5rem;
    padding: 0 1rem;
}

/* Seçili ya da üzerine gelinen sekmenin yazısını beyaz ve kalın yapar
   (Streamlit bunu koyu yeşil yapıyor, koyu zeminde okunmuyor). Altındaki yeşil çizgi kalır. */
[data-testid="stTab"][data-selected],
[data-testid="stTab"][data-hovered],
[data-testid="stTab"][data-selected] p,
[data-testid="stTab"][data-hovered] p {
    color: #FFFFFF !important;
    font-weight: 600;
}

/* PDF Metni, Parçalar ve Arama Denemesi sekmelerindeki içeriğe kenar menüsüyle aynı
   yarı saydam koyu gri zemini verir (renk en üstteki ortak tanımdan gelir);
   yazılar fotoğrafın üstünde net okunsun. (Python'da key="okuma_..." verilen kutular.) */
[class*="st-key-okuma_"] {
    background-color: var(--yari-saydam-zemin);
    border-radius: 0.5rem;
    padding: 1rem;
}
</style>
"""

st.set_page_config(page_title="Hasan PÖL 2023238064 BİTİRME ÖDEVİ")

with open("Gorseller/kampus.png", "rb") as dosya:
    kampus_base64 = base64.b64encode(dosya.read()).decode()
st.html(TASARIM_CSS.replace("KAMPUS_RESMI", kampus_base64))

st.title("Akıllı Doküman Analizi")


# Kütüphane (diskteki kalıcı Chroma) uygulama açıkken bir kez açılır.
# @st.cache_resource: Streamlit her tıklamada dosyayı baştan çalıştırır; bu işaret sayesinde
# fonksiyon sadece ilk seferde çalışır, sonraki seferlerde aynı kütüphane nesnesi geri verilir.
@st.cache_resource
def kutuphaneyi_getir():
    return kutuphaneyi_ac()


kutuphane = kutuphaneyi_getir()

# Mesaj kutusu: hem soru hem PDF alır, aynı anda birden fazla PDF eklenebilir (accept_file="multiple").
# Kodda en üstte dursa da ekranda hep en altta görünür.
gonderi = st.chat_input("Sorunu yaz ya da PDF ekle...", accept_file="multiple", file_type=["pdf"])
soru = None
if gonderi:
    soru = gonderi.text
    # Gelen her PDF için: parmak izi kütüphanede varsa uyar, yoksa işleyip kütüphaneye ekle.
    for yuklenen_pdf in gonderi.files:
        pdf_verisi = yuklenen_pdf.getvalue()
        if kutuphanede_var_mi(kutuphane, parmak_izi_hesapla(pdf_verisi)):
            st.toast(f"{yuklenen_pdf.name}: Bu doküman zaten kütüphanede.", icon="⚠️")
            continue
        with st.spinner(f"{yuklenen_pdf.name} işleniyor (parçalar vektöre çevriliyor)..."):
            parca_sayisi = dokuman_ekle(kutuphane, pdf_verisi, yuklenen_pdf.name)
        if parca_sayisi == 0:
            st.toast(f"{yuklenen_pdf.name}: Okunabilir metin bulunamadı (taranmış PDF olabilir).", icon="⚠️")
        else:
            st.toast(f"{yuklenen_pdf.name} kütüphaneye eklendi ({parca_sayisi} parça).", icon="✅")

dokumanlar = kutuphane_listesi(kutuphane)

with st.sidebar:
    with st.container(horizontal_alignment="center"):
        st.image("Gorseller/cu_logo.webp", width=200)
    st.header("Ayarlar")
    secilen_model = st.selectbox("Model", ["ministral-3:3b", "ministral-3:8b"])
    secilen_sicaklik = st.slider("Yaratıcılık (temperature)", 0.0, 1.0, 0.0, 0.1, help="0: hep aynı, tutarlı cevap. 1: daha çeşitli ama uydurma riski yüksek.")
    if st.button("Sohbeti temizle"):
        st.session_state.mesajlar = []

    # Kütüphane: her doküman için "aramaya kat" kutucuğu, sayfa/parça sayısı ve silme butonu.
    st.header("Kütüphane")
    secili_izler = []
    secili_adlar = []
    if dokumanlar:
        st.caption("İşaretli dokümanlar aramaya katılır.")
        for d in dokumanlar:
            sol, sag = st.columns([5, 1], vertical_alignment="center")
            with sol:
                secili = st.checkbox(d["dosya"], value=True, key=f"sec_{d['parmak_izi']}")
                st.caption(f"{d['sayfa_sayisi']} sayfa · {d['parca_sayisi']} parça")
            with sag:
                if st.button("🗑", key=f"sil_{d['parmak_izi']}", help="Kütüphaneden sil"):
                    dokuman_sil(kutuphane, d["parmak_izi"])
                    st.rerun()
            if secili:
                secili_izler.append(d["parmak_izi"])
                secili_adlar.append(d["dosya"])
    else:
        st.info("Kütüphane boş. PDF eklemek için mesaj kutusunun sağındaki yükleme düğmesini kullan.")

# Sohbette ve Arama Denemesi'nde en az bir doküman işaretliyse RAG kullanılır.
dokuman_secili = len(secili_izler) > 0

# Ana ekranı dört sekmeye böler. Mesaj kutusu sekmelerin dışında olduğu için her sekmede altta kalır.
sekme_sohbet, sekme_metin, sekme_parcalar, sekme_arama = st.tabs(["Sohbet", "PDF Metni", "Parçalar", "Arama Denemesi"])

# "key" ile verilen ad ("okuma_..."), CSS'te bu kutulara yarı saydam zemin vermek için kullanılıyor.
# PDF Metni ve Parçalar sekmelerinde kütüphanedeki herhangi bir doküman seçilip incelenebilir.
# format_func: seçim kutusunda sözlüğün tamamı yerine sadece dosya adı görünsün.
with sekme_metin:
    with st.container(key="okuma_metin"):
        if dokumanlar:
            d = st.selectbox("Doküman", dokumanlar, format_func=lambda d: d["dosya"], key="metin_dokuman")
            for s in dokuman_sayfalari(d["parmak_izi"]):
                st.markdown(f"**Sayfa {s.metadata['sayfa']}**")
                st.text(s.page_content)
        else:
            st.warning("Önce bir PDF yükle.")

with sekme_parcalar:
    with st.container(key="okuma_parcalar"):
        if dokumanlar:
            d = st.selectbox("Doküman", dokumanlar, format_func=lambda d: d["dosya"], key="parca_dokuman")
            for p in dokuman_parcalari(kutuphane, d["parmak_izi"]):
                st.markdown(f"**Parça {p.metadata['parca_no']} – Sayfa {p.metadata['sayfa']}** ({len(p.page_content)} karakter)")
                st.text(p.page_content)
        else:
            st.warning("Önce bir PDF yükle.")

with sekme_arama:
    with st.container(key="okuma_arama"):
        if dokuman_secili:
            arama = st.text_input("Bir kelime ya da soru yaz (işaretli dokümanlarda aranır)")
            if arama:
                bulunanlar = kutuphanede_ara(kutuphane, arama, secili_izler, k=3)
                for b in bulunanlar:
                    st.markdown(f"**{b.metadata['dosya']} – Sayfa {b.metadata['sayfa']}**")
                    st.text(b.page_content)
        elif dokumanlar:
            st.warning("Kenar menüsünden en az bir doküman işaretle.")
        else:
            st.warning("Önce bir PDF yükle.")

model = ChatOllama(model=secilen_model, temperature=secilen_sicaklik)


def akisi_olc(akis, olcum):
    """Modelden gelen akışı ekrana aktarırken, son kısımdaki token sayılarını "olcum" sözlüğüne yazar."""
    for kisim in akis:
        if kisim.usage_metadata:
            olcum["istem_token"] = kisim.usage_metadata["input_tokens"]
            olcum["cevap_token"] = kisim.usage_metadata["output_tokens"]
        yield kisim.content


def parcalari_goster(kullanilan_parcalar):
    """Modele giden parçaları, cevabın altında açılır bir kutuda tam metinleriyle gösterir."""
    with st.expander("Kullanılan parçalar"):
        for parca_no, p in enumerate(kullanilan_parcalar, start=1):
            st.markdown(f"**{parca_no}. parça – {p['dosya']} – Sayfa {p['sayfa']}**")
            st.text(p["metin"])


if "mesajlar" not in st.session_state:
    st.session_state.mesajlar = []

with sekme_sohbet:
    for mesaj in st.session_state.mesajlar:
        with st.chat_message(mesaj["role"]):
            st.write(mesaj["content"])
            if mesaj.get("kaynaklar"):
                st.caption(mesaj["kaynaklar"])
            if mesaj.get("parcalar"):
                parcalari_goster(mesaj["parcalar"])

    if soru:
        with st.chat_message("user"):
            st.write(soru)
        st.session_state.mesajlar.append({"role": "user", "content": soru})

        tum_mesajlar = [{"role": "system", "content": SISTEM_TALIMATI}] + st.session_state.mesajlar

        kaynaklar = ""
        baglam = ""
        kaynak_metni = ""
        kullanilan_parcalar = []
        if dokuman_secili:
            bulunanlar = kutuphanede_ara(kutuphane, soru, secili_izler)
            kullanilan_parcalar = [{"dosya": b.metadata["dosya"], "sayfa": b.metadata["sayfa"],
                                    "metin": b.page_content} for b in bulunanlar]
            baglam, _ = baglam_hazirla(bulunanlar)  # sayfa listesi burada kullanılmıyor, "_" ile atlanıyor
            kaynak_metni = kaynaklari_yaz(bulunanlar)
            kaynaklar = "Kaynak: " + kaynak_metni
            tum_mesajlar = rag_mesajlari(soru, baglam)

        olcum = {"istem_token": "", "cevap_token": ""}
        with st.chat_message("assistant"):
            baslangic = time.perf_counter()
            cevap = st.write_stream(akisi_olc(model.stream(tum_mesajlar), olcum))
            sure = time.perf_counter() - baslangic
            if "dokümanda yok" in cevap:
                kaynaklar = ""
            if kaynaklar:
                st.caption(kaynaklar)
            if kullanilan_parcalar:
                parcalari_goster(kullanilan_parcalar)
        st.session_state.mesajlar.append({"role": "assistant", "content": cevap, "kaynaklar": kaynaklar,
                                          "parcalar": kullanilan_parcalar})

        yazildi = kayit_yaz(secilen_model, secilen_sicaklik, ", ".join(secili_adlar), soru,
                            kaynak_metni, baglam, cevap, sure, olcum["istem_token"], olcum["cevap_token"])
        if not yazildi:
            st.warning("Bu soru kayda yazılamadı. Veri/kayit.csv Excel'de açıksa kapatıp tekrar dene.")
