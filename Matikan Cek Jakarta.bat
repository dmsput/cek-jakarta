@echo off
title Matikan Cek Jakarta
echo Mematikan Cek Jakarta...
wsl.exe -d Ubuntu-24.04 --cd "%~dp0." -- docker compose stop
wsl.exe --terminate Ubuntu-24.04
echo.
echo Sudah mati. Memori yang dipakai WSL lepas sebentar lagi.
pause
