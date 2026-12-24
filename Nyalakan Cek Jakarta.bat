@echo off
if "%~1"=="tunggu" goto tunggu
title Cek Jakarta - biarkan terbuka selama dipakai
echo Menyalakan Cek Jakarta...
echo.
echo Biarkan jendela ini terbuka, boleh dikecilkan. Peta akan terbuka sendiri.
echo Chat siap setelah muncul tulisan "model siap", biasanya 3-4 menit.
echo Untuk berhenti, jalankan "Matikan Cek Jakarta".
echo.
start "" /min "%~f0" tunggu
wsl.exe -d Ubuntu-24.04 --cd "%~dp0." --exec bash -c "for i in $(seq 60); do docker info >/dev/null 2>&1 && break; sleep 1; done; docker compose up -d && exec docker compose logs -f --no-log-prefix --since 1s app"
echo.
echo Cek Jakarta berhenti. Kalau ada pesan galat di atas, foto atau salin pesannya.
pause
exit /b

:tunggu
rem Buka peta begitu aplikasinya menjawab.
for /l %%i in (1,1,150) do (
  curl.exe -sf -m 3 -o nul http://127.0.0.1:8000/api/status && goto buka
  ping -n 3 127.0.0.1 >nul
)
exit

:buka
start "" http://localhost:8000
exit
