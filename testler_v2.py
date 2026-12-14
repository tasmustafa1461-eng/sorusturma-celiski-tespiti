"""v2.0 birim ve entegrasyon testleri.

Kapsam:
  1. kart_kimligi: aynı cümle çiftinden farklı gerekçeyle çıkan kartların benzersiz kart_id alması
  2. morfoloji: -malı/-meli gereklilik kipi (olumlu/olumsuz) ve ad koruması
  3. bilgi_tabani + mantik: yeni polis soruşturması kuralları (ehliyet, uyku, kırık kol, gözlük, kamera)
  4. anlam_kurallari: erken çıkış, direksiyon/sürücü, kurum aidiyeti, aciliyet, güvenlik-aksiyon, bilgi/şifre/kod talebi
  5. zamir_coz: 2 cümlelik zamir hafızası ve çoklu isimde belirsizlik sıfırlama
  6. on_isleme.docx_metin_oku: w:br ve w:tab ayrımı
  7. boru_hatti & calistir.py: --kisi, --html, --json bayrakları
  8. arayuz.py: ThreadingHTTPServer, /api/saglik, otomatik boş port seçimi, kişi adı maskeleme entegrasyonu
"""
import io
import json
import os
import tempfile
import threading
import unittest
import urllib.request
import zipfile

import arayuz
import boru_hatti
import calistir
import celiski
import morfoloji
import on_isleme
import sorusturma_ek


class TestV20Yenilikler(unittest.TestCase):

    def test_kart_kimligi_ayni_cumle_farkli_gerekce_cakismaz(self):
        kayit_a = {
            "konusmaci": "Tanık ↔ Şüpheli",
            "tur": "tanik_supheli_eskal",
            "gerekce": "araç rengi çelişkisi: mavi ve siyah",
            "ifade_a": {"sira": 1, "cumle": "Mavi araba ile kaçtı."},
            "ifade_b": {"sira": 2, "cumle": "Siyah motorla gittim."},
        }
        kayit_b = {
            "konusmaci": "Tanık ↔ Şüpheli",
            "tur": "tanik_supheli_eskal",
            "gerekce": "araç türü çelişkisi: araba ve motor",
            "ifade_a": {"sira": 1, "cumle": "Mavi araba ile kaçtı."},
            "ifade_b": {"sira": 2, "cumle": "Siyah motorla gittim."},
        }
        id_a = sorusturma_ek.kart_kimligi("tanik_supheli", kayit_a)
        id_b = sorusturma_ek.kart_kimligi("tanik_supheli", kayit_b)
        self.assertNotEqual(id_a, id_b)

    def test_morfoloji_gereklilik_kipi(self):
        r1 = morfoloji.cozumle("gitmeliyim")
        self.assertIsNotNone(r1)
        self.assertEqual((r1["anahtar"], r1["olumlu"], r1["zaman"], r1["kisi"]), ("git", True, "gereklilik", "1t"))

        r2 = morfoloji.cozumle("gitmemeliyim")
        self.assertIsNotNone(r2)
        self.assertEqual((r2["anahtar"], r2["olumlu"], r2["zaman"], r2["kisi"]), ("git", False, "gereklilik", "1t"))

        r3 = morfoloji.cozumle("yapmalısınız")
        self.assertIsNotNone(r3)
        self.assertEqual((r3["anahtar"], r3["olumlu"], r3["zaman"], r3["kisi"]), ("yap", True, "gereklilik", "2ç"))

        # Ad koruması
        self.assertIsNone(morfoloji.cozumle("elmalı"))
        self.assertIsNone(morfoloji.cozumle("yamalı"))

    def test_bilgi_tabani_yeni_sorusturma_kurallari(self):
        senaryolar = [
            ("Ehliyetim yok, araba kullanmayı bilmiyorum.", "Dün akşam arabayı sürdüm."),
            ("O saatte derin uykudaydım.", "O saatte telefonla konuştum."),
            ("Sol kolum alçıda.", "Kapıda ona yumruk attım."),
            ("Gözlüğüm yoktu, gözlüksüz göremiyorum.", "Uzaktan yüzünü net gördüm."),
            ("Olay yerindeki kamera bozuk.", "Şüpheli kamera görüntüsünde var."),
        ]
        for c1, c2 in senaryolar:
            konusma = [
                {"sira": 1, "konusmaci": "Şüpheli", "cumle": c1},
                {"sira": 2, "konusmaci": "Şüpheli", "cumle": c2},
            ]
            bulgular = celiski.celiskileri_bul(konusma)
            self.assertTrue(any(b["tur"] == "mantik" for b in bulgular), f"Kaçırıldı: {c1} <-> {c2}")

    def test_anlam_kurallari_yakalama(self):
        ciftler = [
            ("İşten erken çıktım.", "Mesai bitene kadar işteydim."),
            ("Arabayı ben kullanıyordum.", "Direksiyonda Ali vardı."),
            ("Ben bankadan arıyorum.", "Bankayla bir ilgim yok, aracı firmadanım."),
            ("Sizden hiçbir bilgi istemiyoruz.", "Kart numaranızı söyler misiniz?"),
            ("Şifrenizi asla sormayız.", "Şifrenizi doğrulamamız gerekiyor, söyler misiniz?"),
            ("Paranız tamamen güvende.", "Paranızı hemen başka hesaba aktarmanız lazım."),
            ("Bugün içinde işlem yapmalısınız.", "Acelesi yok, ne zaman isterseniz."),
            ("Kodu bana söylemeyin.", "Gelen kodu bana okur musunuz?"),
        ]
        for c1, c2 in ciftler:
            konusma = [
                {"sira": 1, "konusmaci": "A", "cumle": c1},
                {"sira": 2, "konusmaci": "A", "cumle": c2},
            ]
            bulgular = celiski.celiskileri_bul(konusma)
            self.assertTrue(len(bulgular) >= 1, f"Kaçırıldı: {c1} <-> {c2}")

    def test_zamir_cozumleme_iki_cumle_hafiza(self):
        konusma = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Dün akşam Kemal parkta bekliyordu."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Hava oldukça soğuktu."},
            {"sira": 3, "konusmaci": "Tanık", "cumle": "Onu saat 22:00'de bankada gördüm."},
        ]
        cozulmus, cozumler = sorusturma_ek.zamir_coz(konusma)
        self.assertEqual(len(cozumler), 1)
        self.assertIn("Kemal", cozulmus[2]["cumle"])

    def test_docx_br_ve_tab_destegi(self):
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p>'
            '<w:r><w:t>Şüpheli:</w:t><w:tab/><w:t>Evdeydim.</w:t><w:br/><w:t>Hiç dışarı çıkmadım.</w:t></w:r>'
            '</w:p></w:body></w:document>'
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("word/document.xml", xml.encode("utf-8"))
        metin = on_isleme.docx_metin_oku(buf.getvalue())
        self.assertIn("Şüpheli: Evdeydim.", metin)
        self.assertIn("\nHiç dışarı çıkmadım.", metin)

    def test_cli_html_json_ve_kisi_maskeleme(self):
        with tempfile.TemporaryDirectory() as tmp:
            girdi = os.path.join(tmp, "ifade.txt")
            html_out = os.path.join(tmp, "rapor.html")
            json_out = os.path.join(tmp, "sonuc.json")
            with open(girdi, "w", encoding="utf-8") as f:
                f.write("Şüpheli: Dün Ahmet ile evdeydim.\nŞüpheli: Dün evde değildim.\n")
            calistir.main([girdi, "--kisi", "Ahmet", "--html", html_out, "--json", json_out])
            self.assertTrue(os.path.isfile(html_out))
            self.assertTrue(os.path.isfile(json_out))
            with open(json_out, "r", encoding="utf-8") as f:
                veri = json.load(f)
            self.assertEqual(veri["surum"], "2.0")
            self.assertEqual(veri["maske_sayac"].get("KİŞİ"), 1)
            self.assertGreaterEqual(len(veri["kendi_ici"]), 1)
            with open(html_out, "r", encoding="utf-8") as f:
                html_icerik = f.read()
            self.assertIn("[KİŞİ]", html_icerik)
            self.assertNotIn("Ahmet", html_icerik)

    def test_arayuz_saglik_port_fallback_ve_kisi_maskeleme(self):
        sunucu1, port1 = arayuz.sunucu_olustur(port=0, deneme=1)
        # Dolu port durumunda bir sonraki boş portu seçmeli
        dolu_port = sunucu1.server_address[1]
        sunucu2, port2 = arayuz.sunucu_olustur(port=dolu_port, deneme=5)
        try:
            self.assertNotEqual(port2, dolu_port)
            t = threading.Thread(target=sunucu2.serve_forever, daemon=True)
            t.start()
            base = f"http://127.0.0.1:{port2}"
            with urllib.request.urlopen(base + "/api/saglik") as r:
                saglik = json.loads(r.read().decode("utf-8"))
                self.assertEqual(saglik["durum"], "ok")
                self.assertEqual(saglik["surum"], boru_hatti.SURUM)

            req = urllib.request.Request(
                base + "/api/analiz",
                data=json.dumps({
                    "metin": "Şüpheli: Dün Mehmet ile bankaya gittim.\nŞüpheli: Dün hiç dışarı çıkmadım.",
                    "maskele": True,
                    "kisi_adlari": "Mehmet",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req) as r:
                sonuc = json.loads(r.read().decode("utf-8"))
                self.assertEqual(sonuc["maske_sayac"].get("KİŞİ"), 1)
                self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)
        finally:
            sunucu2.shutdown()
            sunucu2.server_close()
            sunucu1.server_close()


if __name__ == "__main__":
    unittest.main()
