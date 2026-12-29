"""Siapkan alamat, sertifikat, dan kunci untuk jalur Wi-Fi. Jalankan lagi kalau alamat PC berganti,
lalu bangun ulang APK dengan bangun.ps1."""
import json
import secrets
import shutil
import socket
import subprocess
from pathlib import Path

DI_SINI = Path(__file__).resolve().parent
PORT = 8443

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.connect(("192.0.2.1", 9))  # tidak mengirim apa pun; hanya untuk tahu alamat jalur utama
    ip = s.getsockname()[0]

berkas = DI_SINI / "wifi.json"
lama = json.loads(berkas.read_text(encoding="utf-8")) if berkas.exists() else {}
kunci = lama.get("kunci") or secrets.token_urlsafe(32)
sertifikat = DI_SINI / "res" / "raw" / "sertifikat.pem"

if lama.get("ip") != ip or not sertifikat.exists():
    openssl = shutil.which("openssl") or r"C:\Program Files\Git\ucrt64\bin\openssl.exe"
    sertifikat.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650",
                    "-keyout", str(DI_SINI / "penerus.key"), "-out", str(sertifikat),
                    "-subj", "/CN=Cek Jakarta pribadi",
                    "-addext", f"subjectAltName=IP:{ip}",
                    "-addext", "basicConstraints=critical,CA:FALSE",
                    "-addext", "extendedKeyUsage=serverAuth"], check=True, capture_output=True)

berkas.write_text(json.dumps({"ip": ip, "port": PORT, "kunci": kunci}), encoding="utf-8")
(DI_SINI / "res" / "values").mkdir(parents=True, exist_ok=True)
(DI_SINI / "res" / "values" / "strings.xml").write_text(f"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="nama">Cek Jakarta</string>
    <!-- Dibuat oleh siapkan_wifi.py; berisi alamat dan kunci Anda, jangan dibagikan. -->
    <string name="alamat">https://{ip}:{PORT}/</string>
    <string name="kunci">{kunci}</string>
    <color name="latar_ikon">#0B6E99</color>
</resources>
""", encoding="utf-8")
print(f"Siap: https://{ip}:{PORT}/")
