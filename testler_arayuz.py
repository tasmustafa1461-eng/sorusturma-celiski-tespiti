"""Yerel web arayüzü (arayuz.py) birim ve HTTP uçtan uca testleri (ağ dışı, 127.0.0.1)."""
import base64
import io
import json
import threading
import unittest
import urllib.request
import zipfile
from http.server import HTTPServer
from unittest import mock

import arayuz


class TestYerelArayuz(unittest.TestCase):
    def test_ornek_metin_analiz_ve_html_rapor(self):
        sonuc = arayuz.analiz_et(arayuz.ORNEK_METIN, maskele_acik=True, ai_acik=False)
        self.assertEqual(sonuc["cumle_sayisi"], 9)
        self.assertEqual(sonuc["maske_sayac"].get("PLAKA"), 1)
        self.assertEqual(sonuc["maske_sayac"].get("ADRES"), 1)
        self.assertGreaterEqual(len(sonuc["delil_ifade"]), 6)
        self.assertGreaterEqual(len(sonuc["tanik_supheli"]), 3)
        self.assertEqual(len(sonuc["zaman_cizelgesi"]), 4)

        rapor = arayuz.html_rapor_olustur(sonuc)
        self.assertIn("Soruşturma Çelişki ve Delil Analiz Raporu", rapor)
        self.assertIn("[PLAKA]", rapor)
        self.assertIn("[ADRES]", rapor)
        self.assertIn("Bu çıktı delil değildir", rapor)

    def test_http_sunucu_ana_sayfa_analiz_ve_rapor(self):
        sunucu = HTTPServer(("127.0.0.1", 0), arayuz.ArayuzIsleyici)
        port = sunucu.server_address[1]
        t = threading.Thread(target=sunucu.serve_forever, daemon=True)
        t.start()
        try:
            # 1) Ana sayfa GET /
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as r:
                self.assertEqual(r.status, 200)
                sayfa = r.read().decode("utf-8")
                self.assertIn("Soruşturma Çelişki ve Delil Analizi", sayfa)
                self.assertIn('value="nli"', sayfa)
                self.assertIn('id="inpNliEsik"', sayfa)

            # 2) POST /api/analiz
            veri = json.dumps({"metin": arayuz.ORNEK_METIN, "maskele": True, "ai": False}).encode("utf-8")
            istek = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/analiz",
                data=veri,
                headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                method="POST",
            )
            with urllib.request.urlopen(istek, timeout=5) as r:
                self.assertEqual(r.status, 200)
                sonuc = json.loads(r.read().decode("utf-8"))
                self.assertGreaterEqual(len(sonuc["delil_ifade"]), 6)

            # 3) POST /api/rapor
            istek_rapor = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/rapor",
                data=veri,
                headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                method="POST",
            )
            with urllib.request.urlopen(istek_rapor, timeout=5) as r:
                self.assertEqual(r.status, 200)
                self.assertIn("sorusturma_raporu.html", r.headers.get("Content-Disposition", ""))
                rapor_html = r.read().decode("utf-8")
                self.assertIn("Zaman Çizelgesi", rapor_html)

            # 4) POST /api/dosya_oku (.docx base64)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as zf:
                zf.writestr(
                    "word/document.xml",
                    b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                    b'<w:body><w:p><w:r><w:t>Tanik: Merhaba</w:t></w:r></w:p></w:body></w:document>',
                )
            docx_istek = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/dosya_oku",
                data=json.dumps({"ad": "a.docx", "b64": base64.b64encode(buf.getvalue()).decode("ascii")}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                method="POST",
            )
            with urllib.request.urlopen(docx_istek, timeout=5) as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(json.loads(r.read().decode("utf-8"))["metin"], "Tanik: Merhaba")

            # 5) POST /api/analiz ve /api/rapor NLI parametre aktarımı + aralık doğrulaması
            sahte_nli_sonuc = {
                "tutarsizliklar": [],
                "riskler": [],
                "model": "test-nli",
                "saglayici": "nli",
                "cevrimdisi": True,
                "parca_sayisi": 1,
            }
            nli_veri = json.dumps({
                "metin": "Şüpheli: Zarfı hiç açmadan çöpe attım.\nŞüpheli: Zarfın içindeki faturayı inceledim.",
                "maskele": False,
                "ai_nli": True,
                "nli_esik": 0.72,
                "nli_min_yon": 0.42,
            }).encode("utf-8")
            with mock.patch("nli_katmani.nli_analiz", return_value=sahte_nli_sonuc) as m_nli:
                nli_istek = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/analiz",
                    data=nli_veri,
                    headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                    method="POST",
                )
                with urllib.request.urlopen(nli_istek, timeout=5) as r:
                    self.assertEqual(r.status, 200)
                    sonuc_nli = json.loads(r.read().decode("utf-8"))
                    self.assertEqual(sonuc_nli["ai"]["saglayici"], "nli")
                m_nli.assert_called_once()
                _, kwargs = m_nli.call_args
                self.assertAlmostEqual(kwargs["esik_orta"], 0.72)
                self.assertAlmostEqual(kwargs["min_yon_esik"], 0.42)

            # Geçersiz nli_esik -> HTTP 400
            bad_veri = json.dumps({"metin": "Şüpheli: Test.", "ai_nli": True, "nli_esik": 1.5}).encode("utf-8")
            bad_istek = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/analiz",
                data=bad_veri,
                headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(bad_istek, timeout=5)
            self.assertEqual(ctx.exception.code, 400)
        finally:
            sunucu.shutdown()
            sunucu.server_close()

    def test_uc_sinifli_cikti_ve_ui_elemanlari(self):
        # 1) Çelişki + duyum (belirsiz) içeren örnek senaryo
        sonuc = arayuz.analiz_et(arayuz.ORNEK_METIN, maskele_acik=True, ai_acik=False)
        so = sonuc["sinif_ozeti"]
        self.assertGreater(so["celiski"], 0)
        self.assertGreater(so["belirsiz"], 0)
        self.assertEqual(so["toplam_cumle"], sonuc["cumle_sayisi"])
        self.assertEqual(so["genel_durum"], "celiski")
        for c in sonuc["delil_ifade"] + sonuc["tanik_supheli"]:
            self.assertIn(c["karar_sinifi"], ("celiski", "belirsiz"))
            self.assertTrue(c["karar_etiketi"])

        # 2) Tamamen tutarlı metin -> genel_durum == 'tutarli'
        temiz = arayuz.analiz_et(
            "Şüpheli: Dün sabah evdeydim.\nŞüpheli: Bugün sabah işe gittim.",
            maskele_acik=False,
            ai_acik=False,
        )
        self.assertEqual(temiz["sinif_ozeti"]["celiski"], 0)
        self.assertEqual(temiz["sinif_ozeti"]["belirsiz"], 0)
        self.assertEqual(temiz["sinif_ozeti"]["tutarli_cumle"], 2)
        self.assertEqual(temiz["sinif_ozeti"]["genel_durum"], "tutarli")

        # 3) Web arayüzü ve HTML raporu 3 sınıflı öğeleri içerir
        sayfa = arayuz._ana_sayfa_yukle()
        self.assertIn('id="sinifOzeti"', sayfa)
        self.assertIn('id="fltSinif"', sayfa)
        self.assertIn("Güçlü Çelişki", sayfa)
        self.assertIn("İnceleme Gerekli / Belirsiz", sayfa)

        rapor = arayuz.html_rapor_olustur(sonuc)
        self.assertIn('class="sinif-ozet"', rapor)
        self.assertIn("GÜÇLÜ ÇELİŞKİ", rapor)
        self.assertIn("İNCELEME GEREKLİ", rapor)

    def test_duz_metin_fallback_ve_uyari(self):
        metin = (
            "Bugün saat 14:00 civarında çarşıdaydım. Yanımda kimse yoktu, yalnızdım.\n"
            "Saat iki gibi kardeşimle birlikte kuyumcuya girdik."
        )
        sonuc = arayuz.analiz_et(metin, maskele_acik=False, ai_acik=False)
        self.assertEqual(sonuc["cumle_sayisi"], 3)
        self.assertEqual(sonuc["cumleler"][0]["konusmaci"], "İfade Sahibi")
        self.assertTrue(sonuc["uyarilar"])
        self.assertIn("İfade Sahibi", sonuc["uyarilar"][0])
        self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)

        rapor = arayuz.html_rapor_olustur(sonuc)
        self.assertIn("İfade Sahibi", rapor)
        self.assertIn('class="bilgi-uyari"', rapor)

    def test_bosluklu_konusmaci_adlari_ve_o_aksam_oradaydi(self):
        metin = (
            "Şüpheli Ahmet: 15 Mart akşamı saat 21:00 ile 23:30 arasında evdeydim.\n"
            "Tanık Ayşe: 15 Mart saat 22:00 sularında Ahmet'i markette gördüm.\n"
            "Tanık Mehmet: Ahmet o akşam bizimle kahvehanedeydi, saat 22'de oradaydı."
        )
        sonuc = arayuz.analiz_et(metin, maskele_acik=False, ai_acik=False)
        gerekceler = [c["gerekce"] for c in sonuc["tanik_supheli"]]
        self.assertTrue(any('"market"' in g for g in gerekceler), gerekceler)
        self.assertTrue(any('"kahvehane"' in g for g in gerekceler), gerekceler)

    def test_http_dosya_oku_txt_cp1254_utf16_ve_hata_sinirlari(self):
        sunucu = HTTPServer(("127.0.0.1", 0), arayuz.ArayuzIsleyici)
        port = sunucu.server_address[1]
        t = threading.Thread(target=sunucu.serve_forever, daemon=True)
        t.start()
        try:
            # Dinamik sürüm ve favicon (uygulama.ico varsa 200 image/x-icon)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as r:
                sayfa = r.read().decode("utf-8")
                self.assertIn(f"v{arayuz.SURUM}", sayfa)
                self.assertNotIn("__SURUM__", sayfa)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/favicon.ico", timeout=5) as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(r.headers.get("Content-Type"), "image/x-icon")
                self.assertGreater(len(r.read()), 0)

            # cp1254 .txt okuma + kodlama uyarısı
            cp_bytes = "Şüpheli: Dün akşam evdeydim.".encode("cp1254")
            req_cp = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/dosya_oku",
                data=json.dumps({"ad": "ifade.txt", "b64": base64.b64encode(cp_bytes).decode("ascii")}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                method="POST",
            )
            with urllib.request.urlopen(req_cp, timeout=5) as r:
                j = json.loads(r.read().decode("utf-8"))
                self.assertEqual(j["metin"], "Şüpheli: Dün akşam evdeydim.")
                self.assertIn("cp1254", j.get("uyari", ""))

            # UTF-16 BOM .txt okuma
            u16_bytes = "Tanık: Saat 22:00'de gördüm.".encode("utf-16")
            req_u16 = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/dosya_oku",
                data=json.dumps({"ad": "not.txt", "b64": base64.b64encode(u16_bytes).decode("ascii")}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                method="POST",
            )
            with urllib.request.urlopen(req_u16, timeout=5) as r:
                j = json.loads(r.read().decode("utf-8"))
                self.assertEqual(j["metin"], "Tanık: Saat 22:00'de gördüm.")

            # Boş dosya ve eski .doc -> HTTP 400
            for payload in ({"ad": "bos.txt", "b64": ""}, {"ad": "eski.doc", "b64": base64.b64encode(b"abc").decode("ascii")}):
                req_err = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/dosya_oku",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req_err, timeout=5)
                self.assertEqual(ctx.exception.code, 400)

            # Bozuk JSON / liste JSON / string olmayan metin -> HTTP 400
            for raw in (b"{bozuk", b"[1, 2]", json.dumps({"metin": 123}).encode("utf-8")):
                req_bad = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/analiz",
                    data=raw,
                    headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req_bad, timeout=5)
                self.assertEqual(ctx.exception.code, 400)
        finally:
            sunucu.shutdown()
            sunucu.server_close()

    def test_cli_ve_cizelge_kullanici_sinirlari(self):
        import calistir
        import cizelge

        with self.assertRaises(SystemExit) as ctx:
            calistir.main(["--bilinmeyen-bayrak"])
        self.assertIn("Bilinmeyen seçenek", str(ctx.exception))

        with self.assertRaises(SystemExit) as ctx2:
            calistir.main(["--ai-min-guc", "gecersiz"])
        self.assertIn("--ai-min-guc", str(ctx2.exception))

        ozet = cizelge.anlasilan("Dün saat 22:15'te maskeli 3 kişi mavi araba ile görüntülendi.")
        self.assertIn("renk:arac=mavi", ozet)
        self.assertIn("kisi_sayisi=3", ozet)

    def test_guvenlik_csrf_origin_host_baslik_ve_bomba_korumasi(self):
        import zlib
        from anlamsal import _yerel_adres_dogrula
        from on_isleme import _AZAMI_PDF_AKIS_BAYT, _AZAMI_ZIP_XML_BAYT, _pdf_guvenli_ac, docx_metin_oku

        # 1) Loopback URL doğrulama sertleştirmesi
        self.assertEqual(_yerel_adres_dogrula("http://127.0.0.1:11434"), "http://127.0.0.1:11434")
        for kotu_url in (
            "http://user:pass@127.0.0.1:11434",
            "file://127.0.0.1/etc/passwd",
            "https://example.com:11434",
            "ftp://localhost:21",
        ):
            with self.assertRaises(ValueError):
                _yerel_adres_dogrula(kotu_url)

        # 2) HTTP CSRF, Origin, Host ve güvenlik başlıkları
        sunucu = HTTPServer(("127.0.0.1", 0), arayuz.ArayuzIsleyici)
        port = sunucu.server_address[1]
        t = threading.Thread(target=sunucu.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as r:
                self.assertEqual(r.headers.get("X-Content-Type-Options"), "nosniff")
                self.assertEqual(r.headers.get("X-Frame-Options"), "DENY")
                self.assertEqual(r.headers.get("Referrer-Policy"), "no-referrer")
                self.assertIn("default-src 'self'", r.headers.get("Content-Security-Policy", ""))
                sayfa = r.read().decode("utf-8")
                self.assertIn(arayuz.CSRF_TOKEN, sayfa)

            # Eksik CSRF token -> HTTP 403
            req_no_csrf = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/analiz",
                data=json.dumps({"metin": "Şüpheli: Test."}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req_no_csrf, timeout=5)
            self.assertEqual(ctx.exception.code, 403)

            # Cross-origin Origin başlığı -> HTTP 403
            req_origin = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/yerel_llm_baslat",
                data=b"{}",
                headers={
                    "Content-Type": "application/json",
                    "X-CSRF-Token": arayuz.CSRF_TOKEN,
                    "Origin": "https://evil.example",
                },
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req_origin, timeout=5)
            self.assertEqual(ctx.exception.code, 403)

            # Yabancı Host başlığı (DNS rebinding) -> HTTP 403
            req_host = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/saglik",
                headers={"Host": "evil.example"},
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req_host, timeout=5)
            self.assertEqual(ctx.exception.code, 403)
        finally:
            sunucu.shutdown()
            sunucu.server_close()

        # 3) ZIP bomb koruması (.docx)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("word/document.xml", b"A" * (_AZAMI_ZIP_XML_BAYT + 1024))
        with self.assertRaises(ValueError):
            docx_metin_oku(buf.getvalue())

        # 4) PDF zlib açma bombası koruması
        sikistirilmis = zlib.compress(b"B" * (_AZAMI_PDF_AKIS_BAYT + 1024))
        with self.assertRaises(ValueError):
            _pdf_guvenli_ac(sikistirilmis)


if __name__ == "__main__":
    unittest.main()
