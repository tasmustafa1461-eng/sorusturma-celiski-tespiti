"""BERTurk risk karşılaştırma, BİLGE konu benzerliği ve ödeme bağlam motoru testleri.

Sıfır dış bağımlılıkla çalışır (torch/transformers gerektirmez; model enjeksiyonu kullanır).
"""
import unittest
from pathlib import Path
from unittest.mock import patch

import berturk
import boru_hatti
import calistir
import celiski
import degerlendir
import odeme
import rapor_html
import yerel_nlp


class _SahteBerturk:
    cihaz = "cpu"
    ornek = [("Kodu hemen bana okuyun.", 1), ("Hava bugün güzel.", 0)]

    def karsilastir(self, metinler):
        for m in metinler:
            if len(m) > 1000:
                yield None
            elif "kod" in m.lower() or "iban" in m.lower():
                yield (0.185, self.ornek[0][0], self.ornek[1][0])
            else:
                yield (-0.112, self.ornek[0][0], self.ornek[1][0])


class TestBerturk(unittest.TestCase):
    def test_bulut_ai_reddedilir(self):
        with self.assertRaises(SystemExit):
            calistir.main(["--berturk", "--ai"])

    def test_koruyucu(self):
        self.assertTrue(berturk.koruyucu("Telefonunuza gelen kodu kimseyle paylaşmayın."))
        self.assertFalse(berturk.koruyucu("Telefonunuza gelen kodu bana okuyun."))

    def test_veri(self):
        ref = berturk.veri("risk_veri_v1.csv")
        self.assertEqual(len(ref), 53)
        self.assertEqual({y for _, y in ref}, {0, 1})

    def test_bos_model_yuklemez(self):
        with patch("berturk.Berturk") as model:
            berturk.incele([])
            model.assert_not_called()

    def test_berturk_analiz_et_yapisi(self):
        konusma = [
            {"sira": 1, "konusmaci": "Arayan", "cumle": "Gelen kodu hemen bana okuyun."},
            {"sira": 2, "konusmaci": "Banka", "cumle": "Telefonunuza gelen kodu kimseyle paylaşmayın."},
            {"sira": 3, "konusmaci": "Tanık", "cumle": "ev " * 400},
            {"sira": 4, "konusmaci": "Tanık", "cumle": "Dün akşam parkta yürüdüm."},
        ]
        rapor = berturk.berturk_analiz_et(konusma, model=_SahteBerturk())
        self.assertEqual(rapor["model"], berturk.MODEL)
        self.assertEqual(rapor["pozitif_sayisi"], 1)
        self.assertEqual(rapor["sonuclar"][0]["durum"], "ok")
        self.assertGreater(rapor["sonuclar"][0]["fark"], 0)
        self.assertEqual(rapor["sonuclar"][1]["durum"], "koruyucu")
        self.assertIsNone(rapor["sonuclar"][1]["fark"])
        self.assertEqual(rapor["sonuclar"][2]["durum"], "uzun")
        self.assertEqual(rapor["sonuclar"][3]["durum"], "ok")
        self.assertLess(rapor["sonuclar"][3]["fark"], 0)


class TestBilge(unittest.TestCase):
    def test_bilge_benzer_ifadeler_siralar(self):
        konusma = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün akşam bankaya gittim."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Hava yağmurluydu."},
            {"sira": 3, "konusmaci": "Kamera", "cumle": "Şüpheli banka önünde görüldü."},
        ]
        sahte_fn = lambda ciftler: [0.91 if "banka" in a.lower() else 0.12 for a, _ in ciftler]
        sonuc = yerel_nlp.bilge_benzer_ifadeler(konusma, benzerlik_fn=sahte_fn)
        self.assertEqual(sonuc["hedef"]["sira"], 3)
        self.assertEqual(sonuc["benzerler"][0]["sira"], 1)
        self.assertAlmostEqual(sonuc["benzerler"][0]["puan"], 0.91, places=3)

    def test_bilge_tek_cumle_bos_doner(self):
        sonuc = yerel_nlp.bilge_benzer_ifadeler([{"sira": 1, "konusmaci": "A", "cumle": "Merhaba."}])
        self.assertIsNone(sonuc["hedef"])
        self.assertEqual(sonuc["benzerler"], [])


class TestOdemeBaglami(unittest.TestCase):
    def test_odeme_bilgisi_ayristirma(self):
        info = odeme.odeme_bilgisi("ilk taksit olarak ali'ye kira için 5.000 tl ödedim")
        self.assertIsNotNone(info)
        self.assertEqual(info["deger"], "5000 tl")
        self.assertEqual(info["alici"], "ali")
        self.assertEqual(info["amac"], "kira")
        self.assertEqual(info["sira_no"], "1")
        self.assertFalse(info["toplam"])

    def test_belirsiz_tutar_atlar(self):
        self.assertTrue(odeme.odeme_belirsiz_mi("yaklaşık 5000 tl verdim"))
        self.assertTrue(odeme.odeme_belirsiz_mi("5000-6000 tl ödedim"))
        self.assertIsNone(odeme.odeme_bilgisi("yaklaşık 5000 tl verdim"))

    def test_farkli_taksit_amac_alici_yanlis_alarm_vermez(self):
        senaryolar = [
            "Şüpheli: Dün ilk taksit 5000 TL ödedim.\nŞüpheli: Dün ikinci taksit 3000 TL ödedim.",
            "Şüpheli: Dün kira için 15000 TL ödedim.\nŞüpheli: Dün elektrik için 800 TL ödedim.",
            "Şüpheli: Dün Ali'ye 5000 TL verdim.\nŞüpheli: Dün Veli'ye 2000 TL verdim.",
            "Şüpheli: Dün yaklaşık 5000 TL verdim.\nŞüpheli: Dün 6000 TL verdim.",
            "Şüpheli: Dün toplam 15000 TL ödedim.\nŞüpheli: Dün 5000 TL ödedim.",
        ]
        for metin in senaryolar:
            sonuc = boru_hatti.analiz_et(metin, maskele_acik=False)
            self.assertEqual(sonuc["kendi_ici"], [], f"Yanlış alarm oluştu: {metin}")

    def test_gercek_tutar_celiskisi_yakalanir(self):
        metin = "Şüpheli: Dün Ali'ye 5000 TL verdim.\nŞüpheli: Dün Ali'ye 20000 TL verdim."
        sonuc = boru_hatti.analiz_et(metin, maskele_acik=False)
        self.assertEqual(len(sonuc["kendi_ici"]), 1)


class TestBoruHattiVeRaporEntegrasyonu(unittest.TestCase):
    def test_boru_hatti_ve_html_rapor_berturk_bilge(self):
        metin = (
            "Arayan: Telefonunuza gelen kodu hemen bana okuyun.\n"
            "Mağdur: Dün akşam evdeydim.\n"
            "Arayan: IBAN numarasına hemen para yatırın."
        )
        sahte_bilge = lambda ciftler: [0.82, 0.35]
        sonuc = boru_hatti.analiz_et(
            metin,
            maskele_acik=False,
            berturk_acik=True,
            berturk_model=_SahteBerturk(),
            bilge_acik=True,
            bilge_fn=sahte_bilge,
        )
        self.assertIsNone(sonuc["berturk_hata"])
        self.assertEqual(sonuc["berturk"]["pozitif_sayisi"], 2)
        self.assertIsNone(sonuc["bilge_hata"])
        self.assertEqual(sonuc["bilge"]["hedef"]["sira"], 3)

        html = rapor_html.html_rapor_olustur(sonuc, vaka_adi="BERTurk Test")
        self.assertIn("BERTurk Risk Karşılaştırması", html)
        self.assertIn("BİLGE · #3 İle Konu Bakımından Benzer İfadeler", html)

    def test_v12_veri_setleri_okunur(self):
        kok = Path(__file__).parent / "veri"
        for ad in ("celiski_pilot_v12.csv", "celiski_kontrol_v12.csv"):
            satirlar = degerlendir.csv_oku(kok / ad)
            self.assertGreater(len(satirlar), 0)


if __name__ == "__main__":
    unittest.main()
