@echo off
chcp 65001 >nul
title Burki Yaz kurulumu
rem Burki Yaz, internetsiz Turkce sesle yazma: tek tikla kurulum. Ayrinti: README.md
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kurulum\kur.ps1" %*
pause
