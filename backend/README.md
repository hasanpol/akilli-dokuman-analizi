# backend/

v2'nin Python tarafı: FastAPI ile yazılmış API ve RAG çekirdeği. Ayrıntılı tasarım: [PLAN §4](../docs/PLAN.md).

| Klasör | Ne var | Hangi fazda dolar |
|---|---|---|
| `app/core/` | Ayarlar (`.env`), hata türleri, günlük | F1 |
| `app/rag/` | Doküman işleme, arama, istem, cevap son işlemi (FastAPI'yi bilmez) | F1–F3 |
| `app/llm/` | Model sağlayıcıları (Ollama, llama.cpp/BİLGE) ve model yöneticisi | F3 |
| `app/storage/` | SQLite, Chroma ve dosya deposu | F1 |
| `app/services/` | İş akışları: doküman ekleme, sohbet, arama | F1–F4 |
| `app/api/` | HTTP uç noktaları ve istek/yanıt şemaları | F4 |
| `tests/` | Birim, entegrasyon ve API testleri | Her faz |

**Katman kuralı:** `api → services → rag / llm / storage`. Bağımlılık yalnızca içe doğrudur; `rag/` FastAPI'yi içe aktarmaz.

Ortam: `py -3.13 -m venv backend\.venv`, `backend\.venv\Scripts\pip install -r backend\requirements.lock`, `backend\.venv\Scripts\pip install -e "backend[dev]" --no-deps`. Üretim modunda (F9.1) `frontend/dist` varsa arayüz de aynı porttan sunulur.
