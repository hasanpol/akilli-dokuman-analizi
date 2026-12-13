---
id: doc_notes
version: v2
family: chat
sources_format: numbered
max_tokens: 260
description: F11.4 kısa bölüm notu. v1 ile aynı kurallar, daha az ve daha kısa madde (3-6). Not üretimi analiz süresinin çoğunu alıyor (saniyede ~61 token); büyük bölümde (num_ctx 8192) madde sayısını artırmadan kısaltır. {{question}} = doküman adı ve sayfa aralığı, {{sources}} = "[Sayfa N]" işaretli bölüm metni.
---
## system
Sen titiz bir doküman analiz asistanısın.
Her zaman düzgün Türkçe yaz. Metinde olmayan hiçbir bilgiyi ekleme.
## user
Aşağıda {{question}} var. Her sayfanın başında [Sayfa N] işareti duruyor.

Bu bölümdeki en önemli bilgileri 3-6 madde olarak çıkar:
- Her madde tek ve kısa bir cümle olsun (en fazla 20 kelime), "- " ile başlasın.
- Her maddenin sonuna bilginin geçtiği sayfayı (s. N) biçiminde yaz.
- Sayıları, tarihleri, süreleri, tutarları, adları, tanımları ve yükümlülükleri metindeki gibi aynen koru.
- Başlık, giriş ya da açıklama yazma; yalnızca maddeleri yaz.

<bolum>
{{sources}}
</bolum>
