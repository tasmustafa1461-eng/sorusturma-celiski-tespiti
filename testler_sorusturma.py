"""Polis soruşturması ve ifade tutanağı çelişki testleri (tamamen saf Python, yapay zekâsız)."""
import os
import tempfile
import unittest

import celiski
import maskeleme
import on_isleme


def _ifade(konusmaci, *cumleler):
    return [{"sira": i + 1, "konusmaci": konusmaci, "cumle": c} for i, c in enumerate(cumleler)]


class TestSorusturmaIfadeAnalizi(unittest.TestCase):
    def test_alibi_saat_araligi_cakismasi(self):
        c = celiski.celiskileri_bul(_ifade(
            "Şüpheli",
            "Dün 20:00 ile 23:00 arası evdeydim.",
            "Dün 21:30'da markete gittim.",
        ))
        self.assertTrue(any(x["tur"] == "yer" and x["guc"] == "yüksek" for x in c))

    def test_alibi_saat_araligi_disinda_yanlis_alarm_yok(self):
        c = celiski.celiskileri_bul(_ifade(
            "Şüpheli",
            "Dün 20:00 ile 23:00 arası evdeydim.",
            "Dün 19:00'da markete gittim.",
        ))
        self.assertEqual(len(c), 0)

    def test_sehir_disi_alibisi_vs_banka(self):
        c = celiski.celiskileri_bul(_ifade(
            "Şüpheli",
            "Dün şehir dışındaydım.",
            "Dün bankaya gittim.",
        ))
        self.assertTrue(any(x["tur"] == "yer" for x in c))

    def test_yalnizlik_vs_birliktelik(self):
        c = celiski.celiskileri_bul(_ifade(
            "Tanık",
            "Dün akşam evde tek başımaydım.",
            "Dün akşam Ali'yle birlikteydik.",
        ))
        self.assertTrue(any(x["tur"] == "refakat" for x in c))

    def test_eskal_arac_rengi_celiskisi(self):
        c = celiski.celiskileri_bul(_ifade(
            "Tanık",
            "Olay yerinden kırmızı bir araba hızla uzaklaştı.",
            "Şüpheli siyah arabaya binip kaçtı.",
        ))
        self.assertTrue(any(x["tur"] == "eskal" and "renk:arac" in x["gerekce"] for x in c))

    def test_eskal_kisi_sayisi_celiskisi(self):
        c = celiski.celiskileri_bul(_ifade(
            "Tanık",
            "İçeri iki kişi girdi.",
            "Olay anında dört kişiydiler.",
        ))
        self.assertTrue(any(x["tur"] == "eskal" and "kisi_sayisi" in x["gerekce"] for x in c))

    def test_silah_varligi_celiskisi(self):
        c = celiski.celiskileri_bul(_ifade(
            "Şüpheli",
            "Üzerinde hiçbir bıçak yoktu.",
            "Bana bıçak çekti.",
        ))
        self.assertTrue(any(x["tur"] == "durum" and "silah:bıçak" in x["gerekce"] for x in c))

    def test_para_tutari_celiskisi(self):
        c = celiski.celiskileri_bul(_ifade(
            "Şüpheli",
            "Dün Ali'ye 5000 lira verdim.",
            "Dün Ali'ye 20000 lira verdim.",
        ))
        self.assertTrue(any(x["tur"] == "eskal" and "tutar:ver" in x["gerekce"] for x in c))

    def test_karanlikta_net_gorus_mantik_celiskisi(self):
        c = celiski.celiskileri_bul(_ifade(
            "Tanık",
            "Sokak zifiri karanlıktı.",
            "Kaçan aracın plakasını net gördüm.",
        ))
        self.assertTrue(any(x["tur"] == "mantik" for x in c))

    def test_telefon_kapali_vs_konum_atmak(self):
        c = celiski.celiskileri_bul(_ifade(
            "Şüpheli",
            "Dün akşam telefonum kapalıydı.",
            "Dün akşam arkadaşıma konum attım.",
        ))
        self.assertTrue(any(x["tur"] == "mantik" for x in c))

    def test_farkli_konusmacilar_kendi_icinde_celismez_ama_caprazda_yakalanir(self):
        konusma = [
            {"sira": 1, "konusmaci": "tanık1", "cumle": "onları gördüm maskeli 4 kişiydiler, mavi bir araba ile kaçtılar"},
            {"sira": 2, "konusmaci": "tanık2", "cumle": "onları gördüm yüzleri açık 2 kişiydi, siyah motora binip kaçtılar"},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(konusma)), 0)
        capraz = celiski.capraz_celiskileri_bul(konusma)
        self.assertEqual(len(capraz), 4)
        gerekceler = " ".join(x["gerekce"] for x in capraz)
        self.assertIn("kişi sayısı", gerekceler)
        self.assertIn("maske/yüz", gerekceler)
        self.assertIn("araç türü", gerekceler)
        self.assertIn("araç rengi", gerekceler)

    def test_tanik_supheli_alibi_ve_eskal_celiskileri(self):
        konusma = [
            {"sira": 1, "konusmaci": "Görgü Tanığı", "cumle": "Dün saat 22:00'de onu bankanın önünde gördüm, maskeliydi ve elinde bıçak vardı."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün 20:00 ile 23:00 arası evdeydim, maske takmadım ve yanımda bıçak yoktu."},
        ]
        tum = celiski.tum_celiskileri_bul(konusma)
        ts = tum["tanik_supheli"]
        self.assertEqual(len(tum["capraz"]), 0)  # çift raporlanmamalı
        gerekceler = " ".join(x["gerekce"] for x in ts)
        self.assertIn("alibi çelişkisi", gerekceler)
        self.assertIn("maske/yüz", gerekceler)
        self.assertIn("bıçak", gerekceler)

    def test_tanik_supheli_evden_cikmadim_ve_refakat(self):
        konusma = [
            {"sira": 1, "konusmaci": "Görgü Tanığı", "cumle": "Dün şüpheliyi parkta gördüm, 3 kişiydiler."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün hiç dışarı çıkmadım, tek başımaydım."},
        ]
        ts = celiski.tanik_supheli_celiskileri_bul(konusma)
        gerekceler = " ".join(x["gerekce"] for x in ts)
        self.assertIn("alibi çelişkisi", gerekceler)
        self.assertIn("refakat", gerekceler)

    def test_tanik_supheli_kendi_evinde_olma_yanlis_alarm_vermez(self):
        konusma = [
            {"sira": 1, "konusmaci": "Görgü Tanığı", "cumle": "Dün saat 22:00'de ben kendi evimdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün saat 22:00'de parktaydım."},
        ]
        ts = celiski.tanik_supheli_celiskileri_bul(konusma)
        self.assertEqual(len(ts), 0)

    def test_plaka_ve_adres_maskeleme(self):
        metin = "Şüpheli 34 ABC 123 plakalı araçla Atatürk Mahallesi Gazi Caddesi No: 14 önünde görüldü."
        maskeli, sayac = maskeleme.maskele(metin)
        self.assertIn("[PLAKA]", maskeli)
        self.assertIn("[ADRES]", maskeli)
        self.assertNotIn("34 ABC 123", maskeli)
        self.assertEqual(sayac.get("PLAKA"), 1)
        self.assertEqual(sayac.get("ADRES"), 1)

    def test_cok_satirli_tutanak_ve_coklu_dosya_okuma(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = os.path.join(d, "tanik.txt")
            p2 = os.path.join(d, "supheli.txt")
            with open(p1, "w", encoding="utf-8") as f:
                f.write("# Tarih: 2026-12-10\nGörgü Tanığı: Dün saat 22:00'de onu parkta gördüm.\nElinde bıçak vardı.\n")
            with open(p2, "w", encoding="utf-8") as f:
                f.write("Şüpheli: Dün hiç dışarı çıkmadım.\nYanımda bıçak yoktu.\n")
            konusma, uyarilar, _ = on_isleme.coklu_dosya_oku([p1, p2], maskele_fn=maskeleme.maskele)
            self.assertEqual(len(konusma), 4)
            self.assertEqual(konusma[1]["konusmaci"], "Görgü Tanığı")
            self.assertEqual(konusma[0]["ifade_tarihi"], "2026-12-10")
            self.assertEqual(konusma[2]["kaynak_dosya"], "supheli.txt")

    def test_resmi_tutanak_dili_ve_duyum_ayrimi(self):
        konusma = [
            {"sira": 1, "konusmaci": "Görgü Tanığı", "cumle": "Duyduğuma göre dün saat 22:00'de şahsı bankada müşahade ettim, silahlıydı."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün 20:00 ile 23:00 arası ikametimdeydim, ikametimden çıkmadım ve silah yoktu."},
        ]
        ts = celiski.tanik_supheli_celiskileri_bul(konusma)
        self.assertGreaterEqual(len(ts), 2)
        self.assertTrue(all(x["guc"] == "düşük" and "duyum" in x["gerekce"] for x in ts))

    def test_maddi_delil_ile_ifade_celiskisi_ve_zaman_cizelgesi(self):
        konusma = [
            {"sira": 1, "konusmaci": "Kamera Kaydı", "cumle": "Dün saat 22:15'te banka önünde maskeli 3 kişi mavi araba ile görüntülendi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün 20:00 ile 23:00 arası evdeydim, tek başımaydım, maske takmadım."},
            {"sira": 3, "konusmaci": "Görgü Tanığı", "cumle": "Dün saat 22:15'te siyah motorla kaçtılar."},
        ]
        tum = celiski.tum_celiskileri_bul(konusma)
        di = tum["delil_ifade"]
        gerekceler = " ".join(x["gerekce"] for x in di)
        self.assertIn("delil-alibi çelişkisi", gerekceler)
        self.assertIn("maske/yüz", gerekceler)
        self.assertIn("refakat", gerekceler)
        self.assertIn("araç rengi", gerekceler)
        self.assertIn("araç türü", gerekceler)

        cizelge = celiski.zaman_cizelgesi_olustur(konusma)
        self.assertEqual(len(cizelge), 3)
        self.assertEqual(cizelge[0]["zaman_metni"], "20:00-23:00")
        self.assertEqual(cizelge[1]["zaman_metni"], "22:15")


if __name__ == "__main__":
    unittest.main()
