"""Uygulama ayarları (F1.1).

Ayarlar üç yerden okunur, öncelik sırasıyla:
  1) Ortam değişkenleri (ör. ADA_DATA_DIR)
  2) Proje kökündeki .env dosyası (makineye özel, git dışı; örnek: .env.example)
  3) Aşağıdaki varsayılan değerler

Bütün yollar proje köküne göre MUTLAK hesaplanır. v1'de "Veri/vektor_db" gibi göreli
yollar, program başka bir klasörden çalıştırılınca boş bir kütüphane açıyordu (PLAN A4).
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Bu dosya: <kök>/backend/app/core/config.py → 3 üst klasör yukarısı proje kökü.
PROJECT_ROOT = Path(__file__).resolve().parents[3]

LARGE_MODEL_ID = "ministral-8b"  # llm/registry.py'deki kimlik


class Settings(BaseSettings):
    """Bütün ayarlar tek yerde. Ortam değişkeni adı = "ADA_" + alan adı (büyük harf)."""

    model_config = SettingsConfigDict(
        env_prefix="ADA_",
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---- Çalışma verisi ----
    data_dir: Path = Field(
        default=PROJECT_ROOT / "data",
        description="Veritabanı, vektörler, PDF kopyaları ve günlüklerin klasörü (git dışı).",
    )

    # ---- Doküman işleme (v1-Faz 5'te ölçülerek seçildi) ----
    chunk_size: int = 500
    chunk_overlap: int = 50
    clean_mode: str = Field(
        default="none",
        description="Metin temizliği: 'none' (v1 ile birebir) ya da 'basic'. F2'de ölçülür.",
    )
    chunker: str = Field(
        default="recursive",
        description="Parçalama: recursive (v1), sentence, structure (F2.5), article (F13.6).",
    )
    ingest_batch_size: int = 32

    # ---- Embedding ----
    ollama_host: str = "http://127.0.0.1:11434"
    embedding_model: str = "embeddinggemma"
    # F13.6: 8B 6 GB VRAM'e sığmıyor; Ollama temkinli davranıp yarısını CPU'da çalıştırıyor.
    # Katman sayısı elle verilince (RTX 4050: 24) üretim 7,8 → 12 token/sn. Makineye özel.
    ollama_8b_num_gpu: int | None = Field(
        default=None,
        description="8B'nin GPU'daki katman sayısı. None: Ollama karar verir.",
    )
    embed_num_gpu: int | None = Field(
        default=None,
        description="None: Ollama karar verir (GPU). 0: CPU'da çalıştır (F0.6, V4 kararı).",
    )
    # F11: embedding arka ucu. "ollama" (v1–v2.1) ya da "llamacpp" (aynı model, llama-server
    # --embedding; paketleri gerçekten paralel işler). llamacpp'de vektörler farklıdır
    # (Ollama dosyasında modelin son iki katmanı yok), seçim arama ölçümüyle yapılır.
    embedding_backend: str = "ollama"
    embedding_server_url: str = "http://127.0.0.1:8082"
    embedding_workers: int = 8  # llamacpp: aynı anda gönderilen paket (sunucu -np ile aynı)
    # Embedding modeli bellekte ne kadar kalsın (Ollama varsayılanı 5 dk; dolunca bir sonraki
    # soruda model ~5 sn yeniden yüklenir, F11.1 ölçümü). Sohbet modelleriyle aynı süre.
    embed_keep_alive: str = "30m"
    embed_query_prefix: str = ""
    embed_document_prefix: str = ""
    vector_distance: str = Field(
        default="l2",
        description="Chroma mesafe türü. v1 (langchain-chroma) varsayılanı l2 idi.",
    )

    # ---- Arama ve üretim ----
    top_k: int = 4
    top_k_8b: int | None = None  # F13.6: 8B için ayrı parça sayısı; None: top_k
    # Arama yöntemi (PLAN K-20, F3.7): hibrit aramada Recall@4 daha iyi (K-18) ama 3B'nin
    # cevap puanı üretim kapısını geçemedi; varsayılan dense (v1). Hibrit seçenek olarak durur.
    retriever: str = Field(
        default="dense",
        description="Arama yöntemi: dense (v1), bm25, hybrid (dense + BM25, RRF), mmr.",
    )
    # F13.6: kütüphanedeki başka bir belgenin "yürürlükten kaldırılmıştır" dediği belgede arama.
    skip_superseded: bool = False
    hybrid_candidates: int = 10  # hibrit/MMR: her yöntemden alınan aday sayısı
    rrf_k: int = 60  # RRF sabiti: 1 / (rrf_k + sıra)
    bm25_stem: int = 5  # BM25: kelimeyi ilk N harfine kırp (Türkçe ekler için); 0 = kırpma
    mmr_lambda: float = 0.7  # MMR: 1 = yalnız alaka, 0 = yalnız çeşitlilik
    # Komşu parça (F11.7a, K-40): bulunan parçaya aynı sayfadaki ±N parçayı ekle; 0 = kapalı.
    context_neighbors: int = 0
    # Ollama bağlamı (K-38, F11.4): 8192 ile analiz bölümleri yarıya iner (112 s.: 298 → 122 sn),
    # sohbet kapısı geçti (3B 90/114, 63 cevabın 63'ü aynı). BİLGE: llama_server_ctx.
    num_ctx: int = 8192
    history_turns: int = 3
    followup_rule: str = Field(
        default="v1",
        description="Devam sorusu birleştirme kuralı: v1 (ölçülmüş, 8/10) ya da v2 (F2.7 adayı).",
    )
    default_model: str = "ministral-3b"
    # İstem şablonları (F3.4). Varsayılan, değerlendirme kapısını (PLAN §5.4) geçmiş olandır.
    prompt_chat: str = "rag_chat@v1"
    prompt_chat_8b: str | None = None  # F13.6: 8B için ayrı şablon; None: prompt_chat
    prompt_base: str = "rag_base@v1"
    prompt_general_chat: str = "general_chat@v1"
    prompt_general_base: str = "general_base@v1"
    # F10.5 (K-33): "Yorumlu" cevap modu. Yalnız sohbet modellerinde; BİLGE (base) kendi
    # şablonunda kalır. Varsayılan mod "strict" = prompt_chat (ölçülmüş rag_chat@v1).
    prompt_analysis: str = "rag_analysis@v4"
    answer_max_tokens: int = 512  # cevap sınırı (token); bağlam bütçesindeki cevap payıyla aynı
    temperature: float = 0.0  # v1 varsayılanı

    # ---- BİLGE 9B (llama.cpp sunucusu; makineye özel yollar .env'de) ----
    bilge_model_path: Path | None = None
    llama_server_path: Path | None = None
    cuda_bin_dir: Path | None = Field(
        default=None,
        description="Boşsa CUDA_PATH'ten bulunur. llama-server'ın PATH'ine eklenir (F0.6).",
    )
    llama_server_port: int = 8081
    # F0.6'da ölçülen bayraklar: -c 4096 -np 1 -ngl 99 -fa on (VRAM 5,6/6,1 GB, ~32 t/s)
    llama_server_ctx: int = 4096
    llama_server_gpu_layers: int = 99
    llama_server_start_timeout: float = 120.0  # sn; ölçülen hazır olma süresi ~6 sn
    bilge_idle_minutes: float = 15.0  # bu kadar kullanılmazsa llama-server kapatılır (VRAM)

    # ---- Çok biçimli doküman ve OCR (F10, PLAN K-30, K-31) ----
    tessdata_dir: Path | None = Field(
        default=Path("C:/AI/tessdata"),
        description=(
            "OCR dil dosyaları (scripts/setup-ocr.ps1 kurar). Yol ASCII olmalı: Tesseract "
            "Windows'ta Türkçe harfli klasörü açamıyor. Klasör yoksa OCR kapalıdır."
        ),
    )
    ocr_languages: str = "tur+eng"
    ocr_dpi: int = 300  # taranmış sayfa bu çözünürlükte okunur (300: metin için standart)
    # PDF sayfasında bundan az harf varsa ve sayfada görüntü varsa sayfa taranmış sayılır
    ocr_min_chars: int = 25
    libreoffice_path: Path | None = Field(
        default=None,
        description=(
            "soffice.exe; eski biçimler (.doc .ppt .xls .rtf .odt .odp .ods) için. "
            "Boşsa Program Files altında aranır; bulunamazsa bu biçimler "
            "ne yapılacağını söyleyen bir hatayla reddedilir."
        ),
    )
    table_max_rows: int = 20000  # Excel/CSV: çalışma sayfası başına okunacak en fazla satır
    table_rows_per_page: int = 40  # Excel/CSV önizlemesinde bir sayfadaki satır sayısı

    # ---- API (F4) ----
    # Geliştirmede Vite (5173) ayrı porttan çağırır; üretimde aynı port (CORS gerekmez).
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    max_upload_mb: int = 100  # tek dosya için üst sınır (112 sayfalık test PDF'i ~2 MB)
    idle_check_seconds: float = 60.0  # BİLGE boşta mı, bu aralıkla bakılır
    # F11.2: açılışta embedding modeli ve varsayılan sohbet modeli arka planda belleğe
    # yüklenir; ilk soru model yüklemesini beklemez. Testlerde kapalıdır.
    warmup_on_start: bool = True
    # F11.5: kısa dokümanların analizi yüklemeden sonra arka planda kendiliğinden hazırlanır.
    analysis_prefetch: bool = True
    analysis_prefetch_max_pages: int = 30
    # F11.4: doküman analizinin bölüm notu şablonu (doc_notes@v1 ya da kısa doc_notes@v2).
    analysis_notes_template: str = "doc_notes@v2"
    # Üretim modu (F9.1): derlenmiş frontend varsa API ile aynı porttan sunulur.
    # Klasörde index.html yoksa yalnız API çalışır (geliştirme modu: Vite ayrı porttan).
    frontend_dist: Path | None = Field(
        default=PROJECT_ROOT / "frontend" / "dist",
        description="npm run build çıktısı. index.html yoksa yalnız API sunulur.",
    )

    # ---- Modele göre değişen ayarlar (F13.6) ----
    def top_k_for(self, model_id: str) -> int:
        if model_id == LARGE_MODEL_ID and self.top_k_8b is not None:
            return self.top_k_8b
        return self.top_k

    def prompt_chat_for(self, model_id: str) -> str:
        if model_id == LARGE_MODEL_ID and self.prompt_chat_8b is not None:
            return self.prompt_chat_8b
        return self.prompt_chat

    # ---- Türetilen yollar ----
    @property
    def db_path(self) -> Path:
        return self.data_dir / "app.db"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def documents_dir(self) -> Path:
        return self.data_dir / "documents"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    def ensure_dirs(self) -> None:
        """Çalışma verisi klasörlerini yoksa oluşturur."""
        for folder in (self.data_dir, self.chroma_dir, self.documents_dir, self.logs_dir):
            folder.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Ayarları bir kez okur, sonra aynı nesneyi döndürür.
    Testler ayarı değiştirince get_settings.cache_clear() çağırır."""
    settings = Settings()
    # .env'de göreli yol yazılmışsa (ör. ADA_DATA_DIR=data_test) proje köküne göre çöz.
    if not settings.data_dir.is_absolute():
        settings.data_dir = PROJECT_ROOT / settings.data_dir
    return settings
