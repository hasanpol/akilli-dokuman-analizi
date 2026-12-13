---
id: doc_notes
version: v1
family: chat
sources_format: numbered
max_tokens: 380
description: F10.6 doküman analizi, 1. aşama (K-33). Bir bölümün (birkaç sayfa) önemli bilgilerini sayfa atıflı maddeler olarak çıkarır. {{question}} = doküman adı ve sayfa aralığı, {{sources}} = "[Sayfa N]" işaretli bölüm metni.
---
## system
Sen titiz bir doküman analiz asistanısın.
Her zaman düzgün Türkçe yaz. Metinde olmayan hiçbir bilgiyi ekleme.
## user
Aşağıda {{question}} var. Her sayfanın başında [Sayfa N] işareti duruyor.

Bu bölümdeki en önemli bilgileri 3-8 madde olarak çıkar:
- Her madde tek ve kısa bir cümle olsun, "- " ile başlasın.
- Her maddenin sonuna bilginin geçtiği sayfayı (s. N) biçiminde yaz.
- Sayıları, tarihleri, süreleri, tutarları, adları, tanımları ve yükümlülükleri metindeki gibi aynen koru.
- Başlık, giriş ya da açıklama yazma; yalnızca maddeleri yaz.

<bolum>
{{sources}}
</bolum>
