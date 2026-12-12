# scripts/

PowerShell yardımcı betikleri. Proje kökünden çalıştırılır.

| Betik | İş | Faz |
|---|---|---|
| `check.ps1` | Tüm kontroller tek komutta: ruff, mypy, pytest (+ frontend: eslint, tsc, vitest, build) | F0.5 |
| `dev-backend.ps1` | Backend'i geliştirme modunda başlatır (uvicorn, otomatik yeniden yükleme, port 8000; `-Port`, `-NoReload`). Belge: http://127.0.0.1:8000/docs | F4.6 |
| `dev-frontend.ps1` | Vite geliştirme sunucusu (port 5173, `/api` → 8000) | F5 |
| `start.ps1` | Son kullanıcı başlatıcısı; `Baslat.bat` (masaüstü kısayolu) bunu çağırır. Ollama'yı kontrol eder/başlatır, arayüz eskiyse derler, backend'i port 8000'de açar, tarayıcıyı açar. Pencere kapanınca uygulama kapanır. `-Port`, `-NoBrowser` | F9.2 |
| `backup-data.ps1` | Veri klasörünü (`ADA_DATA_DIR`, yoksa `data/`) `backups\ada-data-<tarih>.zip` olarak yedekler. Uygulama açıksa durur (`-Force` ile geçilir). `-Destination` | F9.2 |
