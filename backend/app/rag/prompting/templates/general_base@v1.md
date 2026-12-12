---
id: general_base
version: v1
family: base
stop: ["\n\n", "\nSoru:", "###"]
max_tokens: 200
description: BİLGE için genel sohbet (doküman seçili değil). Soru/Cevap biçimli completion.
---
## prompt
Aşağıda sorular ve onlara verilmiş kısa, doğru, düzgün Türkçe cevaplar var. Cevabı bilinmeyen soruda "Bunu bilmiyorum." denir.

Soru: Suyun kaldırma kuvvetini kim bulmuştur?
Cevap: Suyun kaldırma kuvvetini Arşimet bulmuştur.

Soru: {{question}}
Cevap:
