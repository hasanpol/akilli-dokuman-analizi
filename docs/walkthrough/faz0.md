# Faz 0 anlatımı: Zemin ve araçlar

Bu fazda uygulamaya tek satır özellik eklenmedi. Yapılan iş, yeni sürümün (v2) üzerine kurulacağı zemini hazırlamaktı. Jüri "projeyi nasıl yönettiniz?" diye sorarsa anlatılacaklar aşağıda.

## 1. Eski sürümü dondurmak: `v1-streamlit` etiketi
Git'te **etiket (tag)**, bir commit'e verilen kalıcı bir isimdir. `v1-streamlit` etiketi, Streamlit'li son sürümü gösteriyor. Yeni sürüm yazılırken bir şey ters giderse ya da ara gösterimde eski uygulama lazım olursa, `git checkout v1-streamlit` ile o hâle tam olarak dönülebilir. Geçmiş silinmedi; yeni sürüm aynı klasörde, aynı geçmişin üstüne yazılıyor.

## 2. Satır sonları: `.gitattributes` ve `.editorconfig`
Windows satır sonunu iki karakterle (CRLF), Linux ve Mac tek karakterle (LF) yazar. Bu karışınca Git, 42 satırlık bir değişikliği 666 satır değişmiş gibi gösteriyordu (v1-Faz 2). `.gitattributes`, depodaki metin dosyalarının hepsinin LF ile saklanmasını sağlar. Yalnızca `.bat` ve `.ps1` dosyaları Windows için CRLF kalır.
Bu sırada ilginç bir şey ortaya çıktı: `Kod/test_calistir.py`'yi Git "ikili dosya" sanıyordu, bu yüzden o dosyadaki değişiklikler hiç görünmüyordu. Düzeltildi.
`.editorconfig`, VS Code gibi editörlere "UTF-8 kullan, Python'da 4 boşluk girinti yap" gibi ortak kuralları söyler.

## 3. Yeni Python ortamı: `backend\.venv` ve `pyproject.toml`
- **Sanal ortam (venv):** Projeye özel, ayrı bir Python kütüphane klasörü. v2 için yeni bir tane açıldı (`backend\.venv`); eski uygulamanın ortamı (`.venv`) bozulmasın diye ona dokunulmadı.
- **`pyproject.toml`:** Projenin **doğrudan** kullandığı 11 kütüphanenin listesi; her birinin yanında ne işe yaradığı yazıyor. Eski `requirements.txt` 128 satırlık bir döküm (`pip freeze`) idi ve hangisinin neden kurulu olduğu belli değildi.
- **`requirements.lock`:** Kurulan bütün paketlerin (alt bağımlılıklar dahil, 119 tane) tam sürümleri. Başka bir bilgisayarda birebir aynı ortamı kurmak için.

## 4. Tek komutluk kalite kontrolü: `scripts\check.ps1`
Profesyonel projelerde her değişiklikten sonra otomatik kontroller çalışır. Bizde bunu tek bir PowerShell betiği yapıyor:
- **ruff:** Kod stil kurallarına uyuyor mu, belirgin hata var mı (lint)? Biçim tutarlı mı (format)?
- **mypy:** Tip kontrolü. Örneğin metin bekleyen bir fonksiyona sayı verilmiş mi?
- **pytest:** Testler geçiyor mu?
Hepsi geçerse çıkış kodu 0 olur. Her adımın "bitti" sayılması için bu betiğin yeşil olması şart.

## 5. Ölçmeden karar vermemek: iki "spike"
Spike, kod yazmadan önce bir riski küçük bir denemeyle ölçmek demektir.
- **BİLGE spike'ı** (`docs/spikes/bilge.md`): BİLGE 9B, 6 GB ekran kartına sığıyor, saniyede ~32 token üretiyor. Asıl önemli bulgu: model "Base" olduğu için soru-cevap biçimini örneklerden öğreniyor. İlk istem taslağıyla cevabı bitirdikten sonra durmadı, sahte kaynaklar uydurdu. Örnekler düzeltilince 8 sorunun 8'inde kendiliğinden durdu. Bu, "istem mühendisliği" için rapora konabilecek somut bir örnek.
- **liquid-glass spike'ı** (`docs/spikes/liquid-glass.md`): Arayüz kütüphanesinin hangi sürümle kurulacağı ve hangi bileşenin ekranda nereye oturacağı belirlendi.

## Jüri sorarsa
- *"Neden her şeyi sıfırdan yazdınız?"* → v1 çalışıyordu ama ölçüm kodu ile uygulama kodu ayrı yollardaydı, arayüz Streamlit'in iç adlarına bağlıydı ve üçüncü bir model (BİLGE) eklenemiyordu. v1'in ölçülmüş ayarları (parça 500/50, k=4, istem) korunarak yeniden kuruldu.
- *"Neden BİLGE?"* → Türkçe öncelikli, yerli bir model; yerelde çalışıyor. Lisansı akademik kullanıma açık.
