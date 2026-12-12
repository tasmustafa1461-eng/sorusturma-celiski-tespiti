"""Polis soruşturması ve ifade tutanağı çelişki testleri (tamamen saf Python, yapay zekâsız)."""
import unittest

import celiski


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


if __name__ == "__main__":
    unittest.main()
