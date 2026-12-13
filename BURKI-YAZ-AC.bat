@echo off
rem Burki Yaz'i pencereli acar (konsol yok). Masaustu kisayolu da bunu yapar.
if not exist "%~dp0.venv\Scripts\pythonw.exe" (
  echo Once KUR.bat ile kurulum yap.
  pause
  exit /b 1
)
start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0burki_yaz\uygulama.py"
