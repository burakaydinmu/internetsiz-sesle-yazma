@echo off
chcp 65001 >nul
title Burki Yaz kaldir
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kurulum\kaldir.ps1"
pause
