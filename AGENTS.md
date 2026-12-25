# AGENTS.md: AI ajanları için çalışma kuralları

Bu dosya projede çalışan kod ajanları içindir. Her oturumun başında okunur.

## Proje
**Akıllı Doküman Analizi:** Türkçe PDF'lere yerel dil modelleriyle, kaynak gösteren soru-cevap. Modeller: llama.cpp'de Ministral 8B (varsayılan) ve BİLGE 9B Base, Ollama'da `ministral-3:3b`. Çukurova Üniversitesi bitirme projesi (Hasan PÖL). Şu an v1'den (Streamlit) v2'ye (FastAPI + React + liquid-glass) **yeniden yazım** sürüyor.

- Ne yapılacak: [`docs/PLAN.md`](docs/PLAN.md)
- Nerede kalındı: [`docs/ILERLEME.md`](docs/ILERLEME.md)

## Oturum başında (zorunlu)
1. `docs/ILERLEME.md` → **ŞU AN** bölümünü oku. 🔄 işaretli bir adım varsa önce onu bitir.
2. `docs/PLAN.md` → aktif fazın bölümünü (§8) ve o fazın başvurduğu tasarım bölümlerini oku.
3. `git status` ve `git log --oneline -5` çalıştır, ILERLEME'deki "Son commit" ile karşılaştır. Commit edilmemiş, sahipsiz değişiklik varsa dokunmadan önce kullanıcıya bildir.

## Komutlar
| Kullanıcı der | Ajan yapar |
|---|---|
| "Faz N'e başla" | Faz N'in adımlarını sırayla uygular. Faz bitince durur ve özet rapor verir. Sonraki faza kendiliğinden geçmez. Bu komut, o fazın plandaki kurulum adımlarını da onaylar (ör. F0.3 Node.js). |
| "Devam et" | ILERLEME'deki "Sıradaki adım"dan devam eder. |
| "Durum?" | ILERLEME'ye göre kısa özet verir. |
| "F3.4'ü tekrar yap" vb. | O adımı yeniden yapar, günlüğe yazar. |

## Her adımın döngüsü
1. **Başlarken:** ILERLEME'de adımı 🔄 yap ve "Sürmekte olan adım"ı doldur. Oturum yarıda kesilirse sonraki ajan nereden devam edeceğini bilir.
2. **Uygula:** PLAN'daki adım tanımına ve ilgili tasarım bölümlerine göre.
3. **Doğrula:** Adımın kabul ölçütünü ve F0.5'ten sonra `scripts\check.ps1`'i çalıştır. Kanıtı (komut, sayı) not al.
4. **Kaydet:** ILERLEME'de kutuyu `[x]` yap ve durumu ✅ yap. GÜNLÜK'e kayıt ekle: ne yapıldı, doğrulama kanıtı, karar ya da sapma. "ŞU AN" bölümünü güncelle.
5. **Commit:** `F<faz>.<adım>: <Türkçe kısa özet>`, ör. `F1.3: parçalayıcı ve v1 eşdeğerlik testi`. ILERLEME değişikliği aynı commit'e girer. Faz sonunda `git tag v2-faz<N>`. Commit mesajına AI atıf satırı (`Co-Authored-By`, `Claude-Session`, "Generated with" vb.) **eklenmez**; yazar yalnız Hasan'dır (K-28).

**Yarıda kalırsa** (token ya da bağlam biterse): mevcut işi `F<x>.<y> [yarım]: …` diye commit'le, ILERLEME'ye tam olarak neyin kaldığını yaz.

## Kurallar
- Plan dışı iş yapma. Gerekirse önce PLAN'ı güncelle, §11 Karar kaydına satır ekle ve kullanıcıya bildir.
- RAG, istem ya da arama değişikliği → değerlendirme kapısı (PLAN §5.4). Kapıyı geçmeyen değişiklik varsayılan olmaz.
- v1 (Streamlit) F9.3'te emekli oldu: kodu `v1-streamlit` etiketinde, notları `docs/archive/v1/` (salt okunur), git dışı verisi `data/v1-arsiv/`. `Baslat.bat` v2'yi açar (`scripts/start.ps1`).
- Testler ve ölçümler gerçek `data/` klasörüne asla yazmaz (geçici `ADA_DATA_DIR`).
- Yeni bağımlılık eklenirse gerekçesi PLAN §11'e yazılır, sürümü sabitlenir.
- Makineye özel yollar `.env`'de durur (`.env.example` güncellenir). Gizli bilgi ve kişisel bilgi koda yazılmaz.
- `frontend/src/components/liquid-glass/` satıcı kodudur, düzenlenmez. Uygulama bu bileşenleri `components/ui/` üzerinden kullanır.
- Kod adları İngilizce; docstring, yorum, arayüz metni ve belgeler Türkçe.
- Sunucular doğrulama için kısa süreli başlatılabilir. Ajan yalnızca kendi başlattığı süreci PID ile kapatır. Uygulamayı uzun süreli kullanan, kullanıcıdır.
- Git geçmişi yeniden yazılmaz (force push, `rebase -i`, `--amend` yok). Tek istisna K-28 (2026-12-13, Hasan'ın onayıyla atıf satırlarının silinmesi).
- **Tez:** yalnız `docs/tez/TEZ_FAZLARI.md` çerçevesiyle yazılır; PLAN, ILERLEME, walkthrough ve eski sonuç belgelerinden kendiliğinden konu ya da sayı alınmaz (K-58). Tez yazımı kullanıcının açık komutuyla başlar.
- Hasan Python'a yeni başladı. Her faz sonunda `docs/walkthrough/faz<N>.md` dosyasında o fazın kodunu sade Türkçeyle anlat.

## Ortam
- Windows 11, PowerShell 5.1 (Git Bash de var). Proje klasörü `C:\Bitirmeprojesi`.
- Python 3.13. Ortam `backend\.venv`. (v1'in kök `.venv`'i F9.3'te silindi.)
- Node.js LTS + npm (F0.3'ten sonra).
- Ollama modelleri: `ministral-3:3b`, `ministral-3:8b`, `embeddinggemma`.
- BİLGE 9B: model `C:\AI\Bilge-9B\yimila-Bilge-9B-Base-IQ4_XS.gguf`, sunucu `C:\AI\llama-bilge\build\bin\Release\llama-server.exe` (özel derleme; standart llama.cpp/Ollama bu tokenizer'ı tanımaz). Base model, sohbet şablonu yok.
- Ministral 8B (F14): `C:\AI\models\Ministral-3-8B-Instruct-2512-IQ4_XS.gguf`, yeniden sıralayıcı `C:\AI\models\bge-reranker-v2-m3-Q8_0.gguf`; ikisi de aynı llama-server ile çalışır. Kurulum: `scripts\setup-models.ps1`.
- GPU: RTX 4050 Laptop, 6 GB VRAM → aynı anda tek büyük model (PLAN §4.4).

## Numaralandırma
"Faz N" = `docs/PLAN.md`'deki v2 fazları (0–9). v1 dönemindeki fazlar "v1-Faz N" diye anılır; ayrıntıları `docs/archive/v1/Proje_Durumu_2026-12-10.md` dosyasındadır (arşiv, salt okunur).
