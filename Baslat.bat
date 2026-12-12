@echo off
rem Akilli Dokuman Analizi v2'yi baslatir (F9.2). Masaustu kisayolu bu dosyayi acar; adi degismez.
rem Isin tamami scripts\start.ps1'de: Ollama kontrolu, arayuz derlemesi, backend, tarayici.
rem %~dp0 = bu dosyanin klasoru; proje hangi klasore kopyalanirsa kopyalansin calisir.
cd /d "%~dp0"
title Akilli Dokuman Analizi
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1" %*
if errorlevel 1 pause
