"""Jalur Wi-Fi: HTTPS di alamat jaringan lokal komputer ini, diteruskan ke Cek Jakarta di localhost:8000.

Hanya permintaan yang membawa kunci (dipasang di APK yang Anda bangun) yang diteruskan. Yang lain ditolak.
"""
import hmac
import http.client
import json
import ssl
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DI_SINI = Path(__file__).resolve().parent
ATUR = json.loads((DI_SINI / "wifi.json").read_text(encoding="utf-8"))
TIDAK_DITERUSKAN = {"host", "cookie", "connection", "keep-alive", "proxy-connection", "accept-encoding",
                    "x-forwarded-for", "transfer-encoding", "te", "upgrade"}

KONTEKS = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
KONTEKS.load_cert_chain(DI_SINI / "res" / "raw" / "sertifikat.pem", DI_SINI / "penerus.key")


class Penerus(BaseHTTPRequestHandler):
    def berkunci(self):
        for bagian in self.headers.get("Cookie", "").split(";"):
            nama, _, nilai = bagian.strip().partition("=")
            if nama == "kunci" and hmac.compare_digest(nilai.encode(), ATUR["kunci"].encode()):
                return True
        return False

    def teruskan(self):
        if not self.berkunci():
            return self.send_error(403)
        panjang = self.headers.get("Content-Length", "0")
        if not panjang.isdigit() or int(panjang) > 65536 or "Transfer-Encoding" in self.headers:
            return self.send_error(413)
        isi = self.rfile.read(int(panjang)) if int(panjang) else None
        kepala = {k: v for k, v in self.headers.items() if k.lower() not in TIDAK_DITERUSKAN}
        kepala["Host"] = "localhost"
        hulu = http.client.HTTPConnection("127.0.0.1", 8000, timeout=300)
        try:
            try:
                hulu.request(self.command, self.path, isi, kepala)
                jawab = hulu.getresponse()
            except (OSError, http.client.HTTPException):
                return self.send_error(502, "Cek Jakarta belum menyala")
            self.send_response_only(jawab.status, jawab.reason)
            for nama, nilai in jawab.getheaders():
                if nama.lower() not in ("connection", "transfer-encoding", "keep-alive"):
                    self.send_header(nama, nilai)
            self.send_header("Connection", "close")
            self.end_headers()
            while potong := jawab.read1(65536):
                self.wfile.write(potong)
                self.wfile.flush()
        finally:
            hulu.close()

    do_GET = do_HEAD = do_POST = teruskan


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False   # di Windows, kalau True, jendela kedua bisa membuka port yang sama diam-diam

    def finish_request(self, sambungan, alamat):
        # Jabat tangan TLS di utas masing-masing, supaya satu HP yang lambat tidak menahan yang lain.
        sambungan.settimeout(60)
        try:
            with KONTEKS.wrap_socket(sambungan, server_side=True) as aman:
                self.RequestHandlerClass(aman, alamat, self)
        except OSError:
            pass


if __name__ == "__main__":
    try:
        server = Server((ATUR["ip"], ATUR["port"]), Penerus)
    except OSError as galat:
        sys.exit(f"Tidak bisa membuka {ATUR['ip']}:{ATUR['port']} ({galat}).\n"
                 "Kalau alamat PC di jaringan sudah berganti, jalankan siapkan_wifi.py lalu bangun.ps1 lagi.")
    print(f"Jalur Wi-Fi menyala di https://{ATUR['ip']}:{ATUR['port']}/", flush=True)
    print("Biarkan jendela ini terbuka. Tutup untuk mematikan jalur.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
