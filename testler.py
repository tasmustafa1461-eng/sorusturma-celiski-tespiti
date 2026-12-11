"""Çalıştırma:  python -m unittest testler -v"""
import unittest

from celiski import celiskileri_bul, eylem_coz
from on_isleme import konusma_oku
from risk import cumleyi_tara


def bul(*cumleler, kisi="Tanık"):
    konusma = [{"sira": i + 1, "konusmaci": kisi, "cumle": c} for i, c in enumerate(cumleler)]
    return celiskileri_bul(konusma)


class EylemTesti(unittest.TestCase):
    def test_olumlu_olumsuz(self):
        self.assertEqual(eylem_coz("gidiyorum"), ("git", True))
        self.assertEqual(eylem_coz("gitmedim"), ("git", False))
        self.assertEqual(eylem_coz("tanımıyorum"), ("tanı", False))
        self.assertEqual(eylem_coz("tanıyorum"), ("tanı", True))
        self.assertEqual(eylem_coz("görmedim"), ("gör", False))

    def test_eylem_olmayan_kelimeler(self):
        for k in ["alt", "arada", "görüntü", "kalem", "açık", "bilet"]:
            self.assertIsNone(eylem_coz(k), k)


class CelisikiTesti(unittest.TestCase):
    def test_olumlu_olumsuz_ayni_nesne(self):
        r = bul("Dün Ali'yi gördüm.", "Dün Ali'yi hiç görmedim.")
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["guc"], "yüksek")

    def test_zaman_belirsizse_orta(self):
        r = bul("Dün akşam Ali'yi gördüm.", "Ali'yi hiç görmedim.")
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["guc"], "orta")

    def test_farkli_nesne_yanlis_alarm_vermez(self):
        self.assertEqual(bul("Ali'yi gördüm.", "Veli'yi görmedim."), [])

    def test_ayni_cumlede_farkli_nesneler(self):
        self.assertEqual(bul("Ali'yi gördüm.", "Veli'yi görmedim ama Ali'yle konuştum."), [])

    def test_farkli_zaman_yanlis_alarm_vermez(self):
        self.assertEqual(bul("Dün Ali'yi gördüm.", "Bugün Ali'yi görmedim."), [])
        self.assertEqual(bul("Dün sabah Ali'yi gördüm.", "Dün akşam Ali'yi görmedim."), [])

    def test_farkli_konusmaci_karsilastirilmaz(self):
        konusma = [
            {"sira": 1, "konusmaci": "A", "cumle": "Dün Ali'yi gördüm."},
            {"sira": 2, "konusmaci": "B", "cumle": "Dün Ali'yi görmedim."},
        ]
        self.assertEqual(celiskileri_bul(konusma), [])

    def test_ayni_kutuplu_tekrar_celiski_degil(self):
        self.assertEqual(bul("Dün Ali'yi gördüm.", "Evet, dün Ali'yi gördüm."), [])

    def test_yer_olumlu_olumsuz(self):
        r = bul("Dün akşam evdeydim.", "Dün akşam evde değildim.")
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["guc"], "yüksek")

    def test_ayni_zamanda_iki_farkli_yer(self):
        r = bul("Dün akşam evdeydim.", "Dün akşam işteydim.")
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["guc"], "orta")

    def test_farkli_zamanda_iki_yer_yanlis_alarm_vermez(self):
        self.assertEqual(bul("Dün sabah işteydim.", "Dün akşam evdeydim."), [])


class OkumaVeRiskTesti(unittest.TestCase):
    def test_konusma_okuma(self):
        k = konusma_oku("# yorum\nA: Merhaba. Nasılsın?\nB: İyiyim.")
        self.assertEqual([(s["konusmaci"], s["cumle"]) for s in k],
                         [("A", "Merhaba."), ("A", "Nasılsın?"), ("B", "İyiyim.")])

    def test_turkce_buyuk_harf(self):
        puan, bulunan = cumleyi_tara("İNANIN bana, KESİNLİKLE güvenin.")
        self.assertGreaterEqual(puan, 1)

    def test_riskli_kalip(self):
        puan, bulunan = cumleyi_tara("Bu konuyu kimseye söylemeyin, yoksa hesabınız bloke olur.")
        self.assertGreaterEqual(puan, 5)


if __name__ == "__main__":
    unittest.main()
