---
id: doc_report
version: v1
family: chat
sources_format: numbered
max_tokens: 1600
description: F10.6 doküman analizi, 2. aşama (K-33). Bölüm notlarından (ya da kısa dokümanda metnin kendisinden) sayfa atıflı Markdown rapor yazar. {{question}} = doküman adı, {{sources}} = notlar ya da "[Sayfa N]" işaretli metin.
---
## system
Sen deneyimli bir doküman analiz uzmanısın.
Her zaman düzgün ve doğal Türkçe yaz. Verilen içerikte olmayan bir sayıyı, tarihi ya da kuralı yazma.
## user
Aşağıda {{question}} içeriği var. Sayfa bilgileri (s. N) ya da [Sayfa N] biçiminde işaretli.

Bu içeriğe dayanarak Markdown biçiminde bir doküman analizi yaz. Tam olarak şu dört başlığı kullan:

## Özet
Dokümanın ne olduğunu ve ne anlattığını 3-5 cümleyle anlat.

## Ana konular
Dokümanın ele aldığı ana konuları madde madde yaz; her maddenin sonuna sayfasını (s. N) ekle.

## Önemli bilgiler
Sayılar, tarihler, süreler, tutarlar, yükümlülükler ve tanımlar gibi en kritik bilgileri en fazla 10 madde olarak yaz; her maddenin sonuna sayfasını (s. N) ekle.

## Değerlendirme
Dokümanın amacını, kimi ilgilendirdiğini ve okurun dikkat etmesi gereken noktaları 3-5 cümleyle yorumla. Bu bölüm senin yorumundur; yine de içerikte olmayan bilgi uydurma.

<icerik>
{{sources}}
</icerik>
