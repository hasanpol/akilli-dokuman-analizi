import streamlit as st
import pymupdf
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma

SISTEM_TALIMATI = """Sen bir doküman analiz asistanısın.
Kullanıcıya her zaman düzgün ve doğal Türkçe ile cevap ver.
Cevaplarını kısa ve net tut.
Emin olmadığın bir şeyi uydurma, bilmiyorsan bilmediğini söyle."""

st.title("Doküman Analiz Asistanı")

with st.sidebar:
    st.header("Ayarlar")
    secilen_model = st.selectbox("Model", ["ministral-3:3b", "ministral-3:8b"])
    secilen_sicaklik = st.slider("Yaratıcılık (temperature)", 0.0, 1.0, 0.0, 0.1, help="0: hep aynı, tutarlı cevap. 1: daha çeşitli ama uydurma riski yüksek.")
    if st.button("Sohbeti temizle"):
        st.session_state.mesajlar = []

    st.header("Doküman")
    yuklenen_pdf = st.file_uploader("PDF yükle", type="pdf")
    if yuklenen_pdf is not None:
        if st.session_state.get("pdf_adi") != yuklenen_pdf.name:
            belge = pymupdf.open(stream=yuklenen_pdf.getvalue(), filetype="pdf")
            pdf_metni = ""
            sayfalar = []
            for sayfa_no, sayfa in enumerate(belge, start=1):
                sayfa_metni = sayfa.get_text()
                pdf_metni += sayfa_metni
                sayfalar.append(Document(page_content=sayfa_metni, metadata={"sayfa": sayfa_no}))
            bolucu = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
            parcalar = bolucu.split_documents(sayfalar)
            with st.spinner("Parçalar vektöre çevriliyor..."):
                gomme_modeli = OllamaEmbeddings(model="embeddinggemma")
                vektor_db = Chroma(embedding_function=gomme_modeli)
                vektor_db.reset_collection()
                vektor_db.add_documents(parcalar)
            st.session_state.pdf_adi = yuklenen_pdf.name
            st.session_state.pdf_metni = pdf_metni
            st.session_state.sayfalar = sayfalar
            st.session_state.parcalar = parcalar
            st.session_state.vektor_db = vektor_db
            st.session_state.sayfa_sayisi = len(belge)
        st.success(f"Yüklendi: {yuklenen_pdf.name}")
        st.write(f"Sayfa sayısı: {st.session_state.sayfa_sayisi}")
        st.write(f"Karakter sayısı: {len(st.session_state.pdf_metni)}")
        st.write(f"Parça sayısı: {len(st.session_state.parcalar)}")

if yuklenen_pdf is not None:
    with st.expander("PDF'ten okunan metin"):
        for s in st.session_state.sayfalar:
            st.markdown(f"**Sayfa {s.metadata['sayfa']}**")
            st.text(s.page_content)
    with st.expander("Parçalar (chunk)"):
        for parca_no, p in enumerate(st.session_state.parcalar, start=1):
            st.markdown(f"**Parça {parca_no} – Sayfa {p.metadata['sayfa']}** ({len(p.page_content)} karakter)")
            st.text(p.page_content)
    with st.expander("Arama denemesi"):
        arama = st.text_input("Bir kelime ya da soru yaz")
        if arama:
            bulunanlar = st.session_state.vektor_db.similarity_search(arama, k=3)
            for b in bulunanlar:
                st.markdown(f"**Sayfa {b.metadata['sayfa']}**")
                st.text(b.page_content)

model = ChatOllama(model=secilen_model, temperature=secilen_sicaklik)

if "mesajlar" not in st.session_state:
    st.session_state.mesajlar = []

for mesaj in st.session_state.mesajlar:
    with st.chat_message(mesaj["role"]):
        st.write(mesaj["content"])
        if mesaj.get("kaynaklar"):
            st.caption(mesaj["kaynaklar"])

soru = st.chat_input("Sorunu yaz...")

if soru:
    with st.chat_message("user"):
        st.write(soru)
    st.session_state.mesajlar.append({"role": "user", "content": soru})

    tum_mesajlar = [{"role": "system", "content": SISTEM_TALIMATI}] + st.session_state.mesajlar

    kaynaklar = ""
    if yuklenen_pdf is not None:
        bulunanlar = st.session_state.vektor_db.similarity_search(soru, k=4)
        baglam = ""
        kaynak_sayfalar = []
        for b in bulunanlar:
            baglam += f"[Sayfa {b.metadata['sayfa']}]\n{b.page_content}\n\n"
            if b.metadata["sayfa"] not in kaynak_sayfalar:
                kaynak_sayfalar.append(b.metadata["sayfa"])
        kaynak_sayfalar.sort()
        kaynaklar = "Kaynak sayfalar: " + ", ".join(map(str, kaynak_sayfalar))
        rag_istemi = "Aşağıda bir dokümandan alınmış parçalar var.\n"
        rag_istemi += "Soruyu sadece bu parçalardaki bilgiyle cevapla.\n"
        rag_istemi += "Parçalarda soruyla ilgili bilgi yoksa sadece şu cümleyi yaz: Bu bilgi dokümanda yok.\n\n"
        rag_istemi += f"Doküman parçaları:\n\n{baglam}Soru: {soru}"
        tum_mesajlar = [{"role": "system", "content": SISTEM_TALIMATI}, {"role": "user", "content": rag_istemi}]

    with st.chat_message("assistant"):
        cevap = st.write_stream(model.stream(tum_mesajlar))
        if "dokümanda yok" in cevap:
            kaynaklar = ""
        if kaynaklar:
            st.caption(kaynaklar)
    st.session_state.mesajlar.append({"role": "assistant", "content": cevap, "kaynaklar": kaynaklar})