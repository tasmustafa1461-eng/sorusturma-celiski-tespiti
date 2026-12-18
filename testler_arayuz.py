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
                headers={"Content-Type": "application/json"},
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
                headers={"Content-Type": "application/json"},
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
                headers={"Content-Type": "application/json"},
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
                    headers={"Content-Type": "application/json"},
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
                headers={"Content-Type": "application/json"},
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


if __name__ == "__main__":
    unittest.main()
