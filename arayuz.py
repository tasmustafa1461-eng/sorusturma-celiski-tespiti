"""Sıfır ek kurulumlu yerel web arayüzü (v2.0 — saf Python, veriler bilgisayarınızda kalır).

Kullanım:
    py -3 arayuz.py
    py -3 arayuz.py --port 8765 --no-browser

Yalnızca 127.0.0.1 üzerinde dinler (ThreadingHTTPServer + otomatik boş port seçimi).
Yapay zekâ kutucuğu işaretlenmediği sürece hiçbir metin bilgisayarın dışına gönderilmez.
"""
import base64
import hmac
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from anlamsal import yerel_modelleri_listele
from boru_hatti import SURUM, UYARI_NOTU, analiz_et
from on_isleme import docx_metin_oku, kaynak_klasoru, metin_baytlarini_coz, pdf_metin_oku, udf_metin_oku
from rapor_html import html_rapor_olustur

ORNEK_METIN = """# Tarih: 2026-12-13
Kamera Kaydı: Dün saat 22:15'te Atatürk Mahallesi Gazi Caddesi No: 14 banka önünde maskeli 3 kişi mavi araba ile görüntülendi.
PTS Kaydı: Dün saat 22:18'de 34 ABC 123 plakalı mavi araba meydan çıkışından geçti.
Kriminal Rapor: Olay yerinde bıçak vardı.

Görgü Tanığı: Dün saat 22:15'te şahsı bankada müşahade ettim.
Maskeliydi, 3 kişiydiler ve siyah motorla kaçtılar.
Duyduğuma göre elinde silah vardı.

Şüpheli: Dün 20:00 ile 23:00 arası ikametimdeydim, ikametimden çıkmadım.
Tek başımaydım, maske takmadım ve yanımda bıçak yoktu.
Herhangi bir suretle silah yoktu."""

_WEB_SABLON_YOLU = os.path.join(kaynak_klasoru(), "web", "index.html")
_IKON_YOLU = os.path.join(kaynak_klasoru(), "web", "uygulama.ico")
_AZAMI_ISTEK_BAYT = 25 * 1024 * 1024  # base64 ile ~18 MB dosya
_YEREL_HOSTLAR = frozenset({"127.0.0.1", "localhost", "::1"})
_GUVENLIK_BASLIKLARI = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'self'; connect-src 'self'; img-src 'self' data:; "
        "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
}
CSRF_TOKEN = secrets.token_urlsafe(32)


def _ana_sayfa_yukle():
    with open(_WEB_SABLON_YOLU, "r", encoding="utf-8") as f:
        sablon = f.read()
    return (sablon.replace("__ORNEK_JSON__", json.dumps(ORNEK_METIN, ensure_ascii=False))
            .replace("__SURUM__", SURUM)
            .replace("__CSRF_TOKEN__", CSRF_TOKEN))


def _host_yerel_mi(host_degeri):
    """Host başlığının yalnızca yerel loopback adresine işaret ettiğini doğrular (DNS rebinding koruması)."""
    if not host_degeri:
        return True
    temiz = host_degeri.strip()
    if not temiz:
        return True
    try:
        parca = urllib.parse.urlparse(f"http://{temiz}")
        return (parca.hostname or "").lower() in _YEREL_HOSTLAR
    except Exception:
        return False


def _origin_yerel_mi(origin_degeri, host_degeri=None):
    """Origin başlığının yalnızca aynı yerel kaynağa işaret ettiğini doğrular."""
    if not origin_degeri:
        return True
    try:
        parca = urllib.parse.urlparse(origin_degeri.strip())
    except Exception:
        return False
    if parca.scheme not in ("http", "https"):
        return False
    if (parca.hostname or "").lower() not in _YEREL_HOSTLAR:
        return False
    if host_degeri:
        try:
            host_parca = urllib.parse.urlparse(f"http://{host_degeri.strip()}")
            if host_parca.port is not None and parca.port is not None and host_parca.port != parca.port:
                return False
        except Exception:
            return False
    return True


ANA_SAYFA_HTML = _ana_sayfa_yukle()


class ArayuzIsleyici(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return  # terminalde gereksiz istek gürültüsü yapma

    def _json_oku(self):
        try:
            uzunluk = int(self.headers.get("Content-Length", "0"))
        except ValueError as e:
            raise ValueError("Geçersiz Content-Length başlığı (tam sayı olmalıdır).") from e
        if uzunluk < 0:
            raise ValueError("Geçersiz Content-Length başlığı (negatif olamaz).")
        if uzunluk > _AZAMI_ISTEK_BAYT:
            raise ValueError(
                f"İstek çok büyük ({uzunluk // (1024 * 1024)} MB). En fazla {_AZAMI_ISTEK_BAYT // (1024 * 1024)} MB yüklenebilir."
            )
        ham = self.rfile.read(uzunluk).decode("utf-8") if uzunluk else "{}"
        try:
            veri = json.loads(ham)
        except json.JSONDecodeError as e:
            raise ValueError(f"İstek gövdesi geçerli JSON değil ({e.msg}).") from e
        if not isinstance(veri, dict):
            raise ValueError("İstek gövdesi bir JSON nesnesi ({...}) olmalıdır.")
        return veri

    def _gonder(self, kod, icerik_turu, veri_bytes, ek_basliklar=None):
        self.send_response(kod)
        self.send_header("Content-Type", icerik_turu)
        self.send_header("Content-Length", str(len(veri_bytes)))
        for k, v in _GUVENLIK_BASLIKLARI.items():
            self.send_header(k, v)
        if not (ek_basliklar and "Cache-Control" in ek_basliklar):
            self.send_header("Cache-Control", "no-store")
        for k, v in (ek_basliklar or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(veri_bytes)

    def _istek_guvenli_mi(self, csrf_gerekli=False):
        """DNS rebinding, cross-origin (CSRF) ve yetkisiz POST isteklerini engeller."""
        host = self.headers.get("Host")
        if not _host_yerel_mi(host):
            self._gonder(
                403,
                "application/json; charset=utf-8",
                json.dumps({"hata": "Güvenlik sınırı: yalnızca yerel Host başlığı kabul edilir."}, ensure_ascii=False).encode("utf-8"),
            )
            return False
        origin = self.headers.get("Origin")
        if origin and not _origin_yerel_mi(origin, host):
            self._gonder(
                403,
                "application/json; charset=utf-8",
                json.dumps({"hata": "Güvenlik sınırı: farklı kaynaktan (cross-origin) gelen istek reddedildi."}, ensure_ascii=False).encode("utf-8"),
            )
            return False
        if csrf_gerekli:
            verilen = self.headers.get("X-CSRF-Token", "")
            beklenen = getattr(self.server, "csrf_token", CSRF_TOKEN)
            if not verilen or not hmac.compare_digest(verilen, beklenen):
                self._gonder(
                    403,
                    "application/json; charset=utf-8",
                    json.dumps({"hata": "Güvenlik doğrulaması başarısız (geçersiz veya eksik oturum anahtarı). Sayfayı yenileyin."}, ensure_ascii=False).encode("utf-8"),
                )
                return False
        return True

    def do_GET(self):
        if not self._istek_guvenli_mi(csrf_gerekli=False):
            return
        parca = urllib.parse.urlparse(self.path)
        yol = parca.path
        if yol in ("/", "/index.html"):
            self._gonder(200, "text/html; charset=utf-8", ANA_SAYFA_HTML.encode("utf-8"))
        elif yol == "/api/saglik":
            from berturk import berturk_mevcut_mu
            from yerel_nlp import bilge_mevcut_mu
            veri = json.dumps({
                "durum": "ok",
                "surum": SURUM,
                "berturk_mevcut": berturk_mevcut_mu(),
                "bilge_mevcut": bilge_mevcut_mu(),
            }, ensure_ascii=False).encode("utf-8")
            self._gonder(200, "application/json; charset=utf-8", veri)
        elif yol == "/api/yerel_llm":
            sorgu = urllib.parse.parse_qs(parca.query)
            hedef_url = (sorgu.get("url") or [None])[0]
            bilgi = yerel_modelleri_listele(yerel_url=hedef_url or None)
            bilgi["ollama_kurulu"] = bool(shutil.which("ollama"))
            veri = json.dumps(bilgi, ensure_ascii=False).encode("utf-8")
            self._gonder(200, "application/json; charset=utf-8", veri)
        elif yol == "/favicon.ico":
            if os.path.isfile(_IKON_YOLU):
                with open(_IKON_YOLU, "rb") as f:
                    ikon = f.read()
                self._gonder(200, "image/x-icon", ikon, {"Cache-Control": "max-age=86400"})
            else:
                self._gonder(204, "image/x-icon", b"")
        else:
            self._gonder(404, "text/plain; charset=utf-8", b"Bulunamadi")

    def do_POST(self):
        if not self._istek_guvenli_mi(csrf_gerekli=True):
            return
        if self.path == "/api/yerel_llm_baslat":
            ollama_yol = shutil.which("ollama")
            if not ollama_yol:
                self._gonder(
                    400,
                    "application/json; charset=utf-8",
                    json.dumps({"hazir": False, "ollama_kurulu": False, "hata": "Bu bilgisayarda Ollama kurulu bulunamadı."}, ensure_ascii=False).encode("utf-8"),
                )
                return
            try:
                bilgi = yerel_modelleri_listele()
                if not bilgi.get("hazir"):
                    bayrak = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                    subprocess.Popen(
                        [ollama_yol, "serve"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        stdin=subprocess.DEVNULL,
                        creationflags=bayrak,
                    )
                    for _ in range(12):
                        time.sleep(0.4)
                        bilgi = yerel_modelleri_listele()
                        if bilgi.get("hazir"):
                            break
                bilgi["ollama_kurulu"] = True
                self._gonder(200, "application/json; charset=utf-8", json.dumps(bilgi, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self._gonder(500, "application/json; charset=utf-8", json.dumps({"hazir": False, "ollama_kurulu": True, "hata": str(e)}, ensure_ascii=False).encode("utf-8"))
            return
        if self.path == "/api/dosya_oku":
            try:
                istek = self._json_oku()
                ham = base64.b64decode(istek.get("b64", ""))
                ad = str(istek.get("ad", "")).lower()
                uyari = None
                if not ham:
                    raise ValueError("Dosya boş (0 bayt).")
                if ad.endswith(".udf"):
                    metin = udf_metin_oku(ham)
                elif ad.endswith(".pdf"):
                    metin = pdf_metin_oku(ham)
                elif ad.endswith(".docx"):
                    metin = docx_metin_oku(ham)
                elif ad.endswith(".txt"):
                    metin, uyari = metin_baytlarini_coz(ham)
                elif ad.endswith(".doc"):
                    raise ValueError("Eski Word (.doc) biçimi desteklenmiyor; Word'de 'Farklı Kaydet' > .docx seçip yeniden yükleyin.")
                else:
                    raise ValueError("Desteklenmeyen dosya türü. Desteklenenler: .txt, .docx, .udf, .pdf")
                yanit = {"metin": metin}
                if uyari:
                    yanit["uyari"] = uyari
                self._gonder(200, "application/json; charset=utf-8", json.dumps(yanit, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self._gonder(400, "application/json; charset=utf-8", json.dumps({"hata": str(e)}, ensure_ascii=False).encode("utf-8"))
            return
        if self.path not in ("/api/analiz", "/api/rapor"):
            self._gonder(404, "text/plain; charset=utf-8", b"Bulunamadi")
            return
        try:
            istek = self._json_oku()
            notlar = istek.get("notlar") or {}
            if not isinstance(notlar, dict):
                raise ValueError("'notlar' alanı bir JSON nesnesi ({...}) olmalıdır.")
            ai_nli = bool(istek.get("ai_nli", False)) or (
                bool(istek.get("ai", False))
                and str(istek.get("ai_saglayici") or "").strip().lower() == "nli"
            )
            nli_esik_ham = istek.get("nli_esik")
            nli_min_yon_ham = istek.get("nli_min_yon")
            nli_esik = None
            if nli_esik_ham is not None and nli_esik_ham != "":
                try:
                    nli_esik = float(nli_esik_ham)
                except (TypeError, ValueError) as e:
                    raise ValueError(f"nli_esik sayısal (ör. 0.70) olmalıdır (verilen: {nli_esik_ham}).") from e
                if not (0.0 <= nli_esik <= 1.0):
                    raise ValueError(f"nli_esik 0.0 ile 1.0 arasında olmalıdır (verilen: {nli_esik}).")
            nli_min_yon = None
            if nli_min_yon_ham is not None and nli_min_yon_ham != "":
                try:
                    nli_min_yon = float(nli_min_yon_ham)
                except (TypeError, ValueError) as e:
                    raise ValueError(f"nli_min_yon sayısal (ör. 0.40) olmalıdır (verilen: {nli_min_yon_ham}).") from e
                if not (0.0 <= nli_min_yon <= 1.0):
                    raise ValueError(f"nli_min_yon 0.0 ile 1.0 arasında olmalıdır (verilen: {nli_min_yon}).")
            sonuc = analiz_et(
                istek.get("metin", ""),
                maskele_acik=bool(istek.get("maskele", True)),
                ai_acik=bool(istek.get("ai", False)) or ai_nli,
                kisi_adlari=istek.get("kisi_adlari"),
                onceki_bulgu_idleri=istek.get("onceki_bulgu_idleri"),
                notlar=notlar,
                ai_saglayici="nli" if ai_nli else (istek.get("ai_saglayici") or ("yerel" if istek.get("ai") else None)),
                ai_model=istek.get("ai_model") or None,
                ai_url=istek.get("ai_url") or None,
                ai_min_guc=istek.get("ai_min_guc") or "orta",
                ai_nli=ai_nli,
                nli_esik=nli_esik,
                nli_min_yon=nli_min_yon,
                nli_capraz=bool(istek.get("nli_capraz", False)) if ai_nli else False,
                berturk_acik=bool(istek.get("berturk", False)),
                bilge_acik=bool(istek.get("bilge", False)),
            )
        except Exception as e:
            self._gonder(400, "application/json; charset=utf-8", json.dumps({"hata": str(e)}, ensure_ascii=False).encode("utf-8"))
            return

        if self.path == "/api/analiz":
            self._gonder(200, "application/json; charset=utf-8", json.dumps(sonuc, ensure_ascii=False).encode("utf-8"))
        else:
            rapor = html_rapor_olustur(sonuc, notlar=notlar, vaka_adi=istek.get("vaka_adi")).encode("utf-8")
            self._gonder(
                200,
                "text/html; charset=utf-8",
                rapor,
                {"Content-Disposition": 'attachment; filename="sorusturma_raporu.html"'},
            )


class YerelHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = False


def sunucu_olustur(port=8765, deneme=20):
    """Belirtilen port doluysa sıradaki ilk boş yerel portu seçerek ThreadingHTTPServer döndürür."""
    son_hata = None
    for p in range(port, port + max(1, deneme)):
        try:
            srv = YerelHTTPServer(("127.0.0.1", p), ArayuzIsleyici)
            return srv, srv.server_address[1]
        except OSError as e:
            son_hata = e
    raise son_hata


def _mevcut_sunucu_var_mi(port):
    """Belirtilen yerel portta çalışan bir Çelişki Tespiti arayüzü varsa True döndürür."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/saglik", timeout=0.6) as yanit:
            if yanit.status != 200:
                return False
            veri = json.loads(yanit.read().decode("utf-8"))
            return isinstance(veri, dict) and veri.get("durum") == "ok" and "surum" in veri
    except Exception:
        return False


def _konsol_basligi_ayarla(baslik):
    """Windows konsol pencere başlığını güvenli biçimde günceller."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleTitleW(baslik)
        except Exception:
            pass


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    port = 8765
    tarayici_ac = "--no-browser" not in argv
    if "--port" in argv:
        idx = argv.index("--port")
        if idx + 1 >= len(argv):
            sys.exit("Hata: --port seçeneği bir port numarası gerektirir (ör. --port 8765).")
        try:
            port = int(argv[idx + 1])
        except ValueError:
            sys.exit(f"Hata: Geçersiz port numarası: '{argv[idx + 1]}'.")
        if not (1 <= port <= 65535):
            sys.exit(f"Hata: Port numarası 1 ile 65535 arasında olmalıdır (verilen: {port}).")

    _konsol_basligi_ayarla(f"Soruşturma Çelişki ve Delil Analizi (v{SURUM})")

    if tarayici_ac and _mevcut_sunucu_var_mi(port):
        url = f"http://127.0.0.1:{port}"
        print(f"Uygulama zaten çalışıyor: {url}")
        print("Tarayıcı penceresi açılıyor...")
        webbrowser.open(url)
        return

    sunucu, secilen_port = sunucu_olustur(port=port)
    url = f"http://127.0.0.1:{secilen_port}"
    if secilen_port != port:
        print(f"Bilgi: {port} portu kullanımda olduğu için {secilen_port} portu seçildi.")
    print(f"Yerel soruşturma arayüzü (v{SURUM}) çalışıyor: {url}")
    print("Kapatmak için Ctrl+C tuşlarına basın.")
    if tarayici_ac:
        webbrowser.open(url)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        print("\nArayüz kapatıldı.")
    finally:
        sunucu.server_close()


if __name__ == "__main__":
    main()
