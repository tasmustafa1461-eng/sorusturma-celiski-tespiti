"""Ek modüllerin testleri.  Çalıştırma:  python -m unittest testler_ekler -v"""
import unittest

from celiski import celiskileri_bul
from duzeltme import duzeltme_isareti, etiketle
from kappa import cohen_kappa
from maskeleme import maskele, tckn_gecerli
from zaman import siralama_anahtari, zaman_bul


def bul(*cumleler):
    konusma = [{"sira": i + 1, "konusmaci": "Tanık", "cumle": c} for i, c in enumerate(cumleler)]
    return etiketle(celiskileri_bul(konusma))


class DuzeltmeTesti(unittest.TestCase):
    def test_isaret_bulunur(self):
        self.assertEqual(duzeltme_isareti("Dün akşam işteydim aslında."), "aslında")
        self.assertEqual(duzeltme_isareti("Pardon, yanlış söyledim, salıydı."), "pardon")
        self.assertEqual(duzeltme_isareti("Ali'yi karıştırdım, Veli'ydi."), "karıştırdım")

    def test_alt_dize_degil_kelime(self):
        self.assertIsNone(duzeltme_isareti("Yani dün evdeydim."))      # 'yani' bilerek yok
        self.assertIsNone(duzeltme_isareti("Hayır, Ali'yi görmedim."))  # tek 'hayır' yetmez

    def test_etiket_sonraki_cumleye_bakar(self):
        r = bul("Dün akşam evdeydim.", "Dün akşam işteydim aslında.")
        self.assertEqual(r[0]["etiket"], "olası düzeltme")
        r = bul("Aslında dün akşam evdeydim.", "Dün akşam işteydim.")
        self.assertEqual(r[0]["etiket"], "olası tutarsızlık")


class ZamanTesti(unittest.TestCase):
    def test_yeni_ifadeler(self):
        self.assertEqual(zaman_bul("Pazartesi günü oradaydım.")["gun"], ("gün adı", 0))
        self.assertEqual(zaman_bul("3 Kasımda geldim.")["gun"], ("tarih", (11, 3)))
        self.assertEqual(zaman_bul("Öğleden sonra çıktım.")["dilim"][0], "öğleden sonra")
        self.assertEqual(zaman_bul("Saat sekizde gördüm.")["saat"], 8)
        self.assertEqual(zaman_bul("Saat 8'de gördüm.")["saat"], 8)
        self.assertEqual(zaman_bul("Dokuz buçuk gibi geldi.")["saat"], 9.5)

    def test_yanlis_tanima_yok(self):
        z = zaman_bul("Sekiz kişi geldi.")           # 'saat' sözü yok: saat değildir
        self.assertIsNone(z["saat"])
        self.assertIsNone(zaman_bul("Ali'yi gördüm.")["metin"])

    def test_siralama(self):
        a = siralama_anahtari(zaman_bul("Dün sabah"))
        b = siralama_anahtari(zaman_bul("Dün akşam"))
        c = siralama_anahtari(zaman_bul("Bugün"))
        d = siralama_anahtari(zaman_bul("Ali'yi gördüm"))
        self.assertTrue(a < b < c < d)


class MaskelemeTesti(unittest.TestCase):
    def test_maskeler(self):
        m, s = maskele("IBAN TR12 3456 7890 1234 5678 9012 34, kart 4111 1111 1111 1111, "
                       "TC 12345678950, tel 0555 000 00 00, posta ornek@ornek.com")
        for etiket in ["[IBAN]", "[KART]", "[TCKN]", "[TELEFON]", "[E-POSTA]"]:
            self.assertIn(etiket, m)
        self.assertNotIn("4111", m)

    def test_kontrol_hanesi_tutmayan_sayi_kalir(self):
        self.assertFalse(tckn_gecerli("12345678951"))
        m, _ = maskele("Sipariş no 12345678951.")
        self.assertIn("12345678951", m)

    def test_saat_ve_tarih_bozulmaz(self):
        m, s = maskele("Saat 8'de, 3 Kasım 2026 günü geldim.")
        self.assertEqual(s, {})


class KappaTesti(unittest.TestCase):
    def test_tam_uyum(self):
        self.assertAlmostEqual(cohen_kappa(["a", "b", "a"], ["a", "b", "a"])[0], 1.0)

    def test_sans_duzeyi(self):
        k, g = cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"])
        self.assertAlmostEqual(g, 0.5)
        self.assertAlmostEqual(k, 0.0)


if __name__ == "__main__":
    unittest.main()
