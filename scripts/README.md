# scripts/

PowerShell yardımcı betikleri. Proje kökünden çalıştırılır.

| Betik | İş | Faz |
|---|---|---|
| `check.ps1` | Tüm kontroller tek komutta: ruff, mypy, pytest (+ frontend: eslint, tsc, vitest, build) | F0.5 |
| `dev-backend.ps1` | Backend'i geliştirme modunda başlatır (port 8000) | F4.6 |
| `dev-frontend.ps1` | Vite geliştirme sunucusu (port 5173, `/api` → 8000) | F5 |
| `start.ps1` | Son kullanıcı başlatıcısı; `Baslat.bat` bunu çağırır | F9.2 |
| `backup-data.ps1` | `data/` klasörünü tarihli zip olarak yedekler | F9.2 |
