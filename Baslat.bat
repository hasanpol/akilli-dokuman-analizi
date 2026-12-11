@echo off
rem Uygulamayi baslatir. %~dp0 = bu .bat dosyasinin bulundugu klasor.
rem Boylece proje hangi klasore kopyalanirsa kopyalansin calisir.
cd /d "%~dp0"
.venv\Scripts\python.exe -m streamlit run Kod\arayuz.py
