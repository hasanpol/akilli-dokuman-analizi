---
id: rag_base
version: v1
family: base
sources_format: numbered
stop: ["\n\n", "\n[", "###"]
max_tokens: 160
end: "\n"
max_source_chars: 4800
description: BİLGE 9B Base için few-shot completion istemi. F0.6 "Şablon B" (docs/spikes/bilge.md): 3 örnek ("yok" önce), örnek başına 3 kaynak, cevap 1. kaynakta değil. 8/8 kendiliğinden durdu. Örnekler test setinden alınmadı.
---
## prompt
Aşağıda dokümanlardan alınmış kaynaklar ve bu kaynaklara göre cevaplanmış sorular var.
Cevaplar tek paragraf, kısa, doğru ve yalnızca kaynaklara dayalıdır; cevabın sonunda kaynak numarası yazılır.
Cevap kaynakların hiçbirinde yoksa cevap yalnızca "Bu bilgi dokümanda yok." olur.

### Kaynaklar
[1] yonetmelik.pdf · sayfa 2
Öğrenci kartı kaybolursa öğrenci işleri birimine dilekçe ile başvurulur.

[2] yonetmelik.pdf · sayfa 5
Kütüphaneden ödünç alınan kitaplar on beş gün içinde iade edilir.

[3] yonetmelik.pdf · sayfa 9
Yaz okulunda en fazla üç ders alınabilir.
### Soru
Öğrenci kartının ücreti ne kadardır?
### Cevap
Bu bilgi dokümanda yok.

### Kaynaklar
[1] yonetmelik.pdf · sayfa 3
Ders kayıtları her dönemin ilk haftasında yapılır.

[2] yonetmelik.pdf · sayfa 7
Bir dersten başarılı sayılmak için dönem sonu notunun en az 60 olması gerekir. Bütünleme sınavına yalnızca başarısız öğrenciler girebilir.

[3] yonetmelik.pdf · sayfa 8
Mazeret sınavları bölüm kurulunun kararıyla yapılır.
### Soru
Bütünleme sınavına kimler girebilir?
### Cevap
Bütünleme sınavına yalnızca dersten başarısız olan öğrenciler girebilir. [2]

### Kaynaklar
[1] yonetmelik.pdf · sayfa 1
Bu yönetmelik lisans öğrencilerini kapsar.

[2] yonetmelik.pdf · sayfa 4
Devam zorunluluğu teorik derslerde yüzde yetmiş, uygulamalı derslerde yüzde seksendir.

[3] yonetmelik.pdf · sayfa 6
Kütüphane hafta içi 08.30 ile 17.30 arasında açıktır; cumartesi günleri yalnızca okuma salonu hizmet verir.
### Soru
Kütüphane hafta içi saat kaçta kapanır?
### Cevap
Kütüphane hafta içi 17.30'da kapanır. [3]

### Kaynaklar
{{sources}}
### Soru
{{question}}
### Cevap
