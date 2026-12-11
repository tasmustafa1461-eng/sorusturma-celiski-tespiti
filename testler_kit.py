"""Etiketleme kiti: paket üretimi ve geri gelen yeni verinin kontrolü."""
import csv
import os
import shutil
import tempfile
import unittest
import zipfile

import etiketleme_kiti as kit


def yaz(klasor, ad, baslik, satirlar, ayrac=","):
    yol = os.path.join(klasor, ad)
    with open(yol, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=ayrac)
        w.writerow(baslik)
        w.writerows(satirlar)
    return yol


class KontrolTesti(unittest.TestCase):
    def setUp(self):
        self.k = tempfile.mkdtemp()
        os.chdir(kit.KLASOR)

    def tearDown(self):
        shutil.rmtree(self.k)

    def test_temiz_celiski_dosyasi_hatasiz(self):
        yol = yaz(self.k, "c.csv", ["cumle_1", "cumle_2", "etiket", "not"],
                  [["Pazar günü denize girdim.", "Pazar günü hiç dışarı çıkmadım.", "celiski", ""],
                   ["Sabah kahve içtim.", "Akşam çay içtim.", "tutarli", ""]])
        hatalar, ozet = kit.kontrol(yol)
        self.assertEqual(hatalar, [])
        self.assertEqual(ozet["tur"], "celiski")
        self.assertEqual(ozet["etiketler"], {"celiski": 1, "tutarli": 1})

    def test_gecersiz_etiket_ve_bos_cumle(self):
        yol = yaz(self.k, "c.csv", ["cumle_1", "cumle_2", "etiket", "not"],
                  [["Bir.", "", "celiski", ""], ["Üç.", "Dört.", "çelişki", ""]])
        hatalar, _ = kit.kontrol(yol)
        self.assertTrue(any("boş" in h for h in hatalar))
        self.assertTrue(any("etiket" in h for h in hatalar))

    def test_kisisel_veri_benzeri_numara_hata(self):
        yol = yaz(self.k, "r.csv", ["cumle", "riskli", "not"],
                  [["Parayı TR12 0006 1005 1978 6457 8413 26 hesabına at.", "1", ""],
                   ["Beni 0532 123 45 67 numarasından ara.", "0", ""]])
        hatalar, ozet = kit.kontrol(yol)
        self.assertEqual(ozet["tur"], "risk")
        self.assertEqual(sum("kişisel veri" in h for h in hatalar), 2)

    def test_mevcut_veriyle_ayni_cift_hata(self):
        mevcut = kit.csv_oku(os.path.join("veri", "celiski_veri_v1.csv"))[0]
        yol = yaz(self.k, "c.csv", ["cumle_1", "cumle_2", "etiket", "not"],
                  [[mevcut["cumle_1"], mevcut["cumle_2"], "celiski", ""]])
        hatalar, _ = kit.kontrol(yol)
        self.assertTrue(any("mevcut veri" in h for h in hatalar))

    def test_dosya_ici_tekrar_ve_noktali_virgul(self):
        yol = yaz(self.k, "r.csv", ["cumle", "riskli", "not"],
                  [["Hemen kodu söyleyin.", "1", ""], ["hemen kodu söyleyin. ", "1", ""]], ayrac=";")
        hatalar, ozet = kit.kontrol(yol)
        self.assertEqual(ozet["satir"], 2)
        self.assertTrue(any("tekrar" in h for h in hatalar))

    def test_riskli_yalniz_0_1(self):
        yol = yaz(self.k, "r.csv", ["cumle", "riskli", "not"], [["Merhaba.", "evet", ""]])
        hatalar, _ = kit.kontrol(yol)
        self.assertTrue(any("riskli" in h for h in hatalar))

    def test_taninmayan_baslik(self):
        yol = yaz(self.k, "x.csv", ["a", "b"], [["1", "2"]])
        hatalar, _ = kit.kontrol(yol)
        self.assertTrue(any("başlık" in h for h in hatalar))


class SablonTesti(unittest.TestCase):
    def test_bos_sablon_taninir_ama_satir_yok_der(self):
        os.chdir(kit.KLASOR)
        for ad, tur in [("yeni_celiski_ciftleri.csv", "celiski"), ("yeni_risk_cumleleri.csv", "risk")]:
            hatalar, ozet = kit.kontrol(os.path.join("etiketleme", "paket", ad))
            self.assertEqual(ozet["tur"], tur)
            self.assertEqual(hatalar, ["Dosyada veri satırı yok (yalnız başlık)."])


class PaketTesti(unittest.TestCase):
    def test_paket_icerigi(self):
        os.chdir(kit.KLASOR)
        hedef = os.path.join(tempfile.mkdtemp(), "p.zip")
        kit.paket(hedef)
        with zipfile.ZipFile(hedef) as z:
            adlar = set(z.namelist())
            self.assertEqual(adlar, {"BENI_OKU.txt", "ETIKETLEME_KILAVUZU.md", "etiketleme_sayfasi.csv",
                                     "yeni_celiski_ciftleri.csv", "yeni_risk_cumleleri.csv"})
            sayfa = z.read("etiketleme_sayfasi.csv").decode("utf-8-sig")
        satirlar = list(csv.DictReader(sayfa.splitlines()))
        self.assertEqual(len(satirlar), 212)
        self.assertTrue(all(s["etiket"] == "" for s in satirlar))   # ilk etiketler sızmamalı


if __name__ == "__main__":
    unittest.main()
