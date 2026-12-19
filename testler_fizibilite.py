"""Fizibilite doğrulama testleri: UYAP SORULDU/CEVABEN ayrıştırma, modüler çapraz analiz,
taşınabilir (.exe / _MEIPASS) kaynak yolu çözümü, büyük tutanak performansı ve ikinci etiketleyici kiti."""
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from boru_hatti import analiz_et
import capraz_analiz
import etiketleme_kiti
from on_isleme import kaynak_klasoru, tutanak_oku_ayrintili


class TestUyapSorulduCevaben(unittest.TestCase):
    def test_tek_supheli_uyap_tutanak_kendi_ici_ve_delil(self):
        metin = """
ŞÜPHELİ İFADE TUTANAĞI
Soruşturma No: 2026/12345
İfade Tarihi: 19.12.2026
Adı Soyadı: Ahmet Yılmaz
TC Kimlik No: 10000000146
Baba Adı: Mehmet
SORULDU: Olay akşamı saat 22:00 sıralarında neredeydiniz?
CEVABEN: Dün saat 22:00'de evdeydim, evden hiç çıkmadım.
SORULDU: Banka önündeki görüntü hakkında ne dersiniz?
CEVABEN: Dün saat 22:00'de bankadaydım, para çektim.

Kamera Kaydı: Dün saat 22:05'te banka önünde maskeli 2 kişi görüldü.
"""
        konusma, atlanan = tutanak_oku_ayrintili(metin)
        self.assertEqual(atlanan, [])
        # Üst bilgi satırları konuşmacı olarak sızmamalı
        konusmacilar = {k["konusmaci"] for k in konusma}
        self.assertNotIn("Soruşturma No", konusmacilar)
        self.assertNotIn("Adı Soyadı", konusmacilar)
        self.assertNotIn("TC Kimlik No", konusmacilar)
        self.assertNotIn("Baba Adı", konusmacilar)
        self.assertIn("Şüpheli (Ahmet Yılmaz)", konusmacilar)
        self.assertIn("Soru", konusmacilar)

        # İfade tarihi satırlara işlenmeli
        supheli_satirlar = [k for k in konusma if k["konusmaci"] == "Şüpheli (Ahmet Yılmaz)"]
        self.assertTrue(all(k.get("ifade_tarihi") == "19.12.2026" for k in supheli_satirlar))

        # Uçtan uca analizde hem kendi-içi hem delil-ifade çelişkisi yakalanmalı
        sonuc = analiz_et(metin, maskele_acik=True)
        self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)
        self.assertGreaterEqual(len(sonuc["delil_ifade"]), 1)

    def test_coklu_uyap_tutanak_tanik_ve_supheli_capraz(self):
        metin = """
GÖRGÜ TANIĞI İFADE TUTANAĞI
Adı Soyadı: Ayşe Kaya
SORULDU:
Şahsı olay saatinde nerede gördünüz?
CEVABEN:
Dün saat 22:15'te Ahmet'i bankada gördüm.
Elinde bıçak vardı ve maskeliydi.

ŞÜPHELİ İFADE TUTANAĞI
Adı Soyadı: Ahmet Demir
SORULDU:
Olay saatinde neredeydiniz ve yanınızda bıçak var mıydı?
CEVABEN:
Dün saat 22:15'te evdeydim, bankaya hiç gitmedim.
Yanımda bıçak yoktu ve maske takmadım.
"""
        sonuc = analiz_et(metin, maskele_acik=False)
        ts = sonuc["tanik_supheli"]
        turler = {b["tur"] for b in ts}
        self.assertIn("tanik_supheli_alibi", turler)
        self.assertIn("tanik_supheli_durum", turler)
        self.assertIn("tanik_supheli_eskal", turler)

    def test_sifati_satiri_ve_soru_cevap_zamir(self):
        metin = """
BİLGİ ALMA TUTANAĞI
Sıfatı: Şüpheli
Adı Soyadı: Kemal Ak
SORULDU: Mehmet'i dün akşam gördünüz mü?
CEVABEN: Dün akşam onu hiç görmedim.
CEVABEN: Dün akşam Mehmet'i kafede gördüm.
"""
        sonuc = analiz_et(metin, maskele_acik=False)
        self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)
        self.assertEqual(sonuc["kendi_ici"][0]["konusmaci"], "Şüpheli (Kemal Ak)")


class TestModulerVePaketlemeFizibilitesi(unittest.TestCase):
    def test_capraz_analiz_dogrudan_ve_geriye_uyumlu(self):
        import celiski
        self.assertIs(celiski.konusmaci_rolu, capraz_analiz.konusmaci_rolu)
        self.assertIs(celiski.tum_celiskileri_bul, capraz_analiz.tum_celiskileri_bul)
        self.assertEqual(capraz_analiz.konusmaci_rolu("Şüpheli (Ahmet)"), "şüpheli")
        self.assertEqual(capraz_analiz.konusmaci_rolu("Kamera Kaydı"), "delil")
        self.assertEqual(capraz_analiz.konusmaci_rolu("Görgü Tanığı"), "tanık")

    def test_kaynak_klasoru_meipass_destegi(self):
        normal = kaynak_klasoru()
        self.assertTrue(os.path.isfile(os.path.join(normal, "bilgi_tabani.json")))
        self.assertTrue(os.path.isfile(os.path.join(normal, "web", "index.html")))
        with patch.object(sys, "_MEIPASS", "C:\\sahte_meipass", create=True):
            self.assertEqual(kaynak_klasoru(), "C:\\sahte_meipass")

    def test_buyuk_tutanak_performans_butcesi(self):
        # 500 satırlık kurgusal tutanak 5 saniyenin altında analiz edilmeli
        satirlar = [
            "Şüpheli: Dün saat 20:00'de evdeydim, hiç dışarı çıkmadım.",
            "Şüpheli: Dün saat 20:00'de bankadaydım.",
        ]
        for i in range(498):
            satirlar.append(f"Tanık: Olay günü saat 10:00 civarında caddede normal yürüyüş yaptım ({i}).")
        metin = "\n".join(satirlar)
        t0 = time.perf_counter()
        sonuc = analiz_et(metin, maskele_acik=False)
        sure = time.perf_counter() - t0
        self.assertLess(sure, 5.0, f"500 satır analizi çok uzun sürdü: {sure:.2f}s")
        self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)

    def test_ikinci_etiketleyici_paketi_uretilebilir(self):
        eski = os.getcwd()
        try:
            os.chdir(kaynak_klasoru())
            with tempfile.TemporaryDirectory() as td:
                zip_yol = os.path.join(td, "paket.zip")
                etiketleme_kiti.paket(zip_yol)
                self.assertTrue(os.path.isfile(zip_yol))
                self.assertGreater(os.path.getsize(zip_yol), 1000)
        finally:
            os.chdir(eski)


if __name__ == "__main__":
    unittest.main()
