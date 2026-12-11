"""v0.1.4 kabul testleri: morfolojik çözümleme (CLAUDE.md "Yapılacaklar" 4. madde).

Çalıştırma:  python -m unittest testler_v014 -v

Bu testler v0.1.3 kodunda kırmızı düşmek üzere yazıldı. Cümleler uydurmadır. Test seti v5'teki
cümleler kullanılmadı (v5 bu testlerden önce kaydedildi; v0.1.3 ölçümünün yalnız özet sayıları okundu).
"""
import unittest

from celiski import celiskileri_bul, eylem_ayrintili, iddialari_cikar


def guc(c1, c2):
    r = celiskileri_bul([{"sira": 1, "konusmaci": "K", "cumle": c1},
                         {"sira": 2, "konusmaci": "K", "cumle": c2}])
    return r[0]["guc"] if r else "yok"


def ozet(token):
    e = eylem_ayrintili(token)
    return None if e is None else (e["olumlu"], e["zaman"], e["kisi"])


def kok(token):
    e = eylem_ayrintili(token)
    return None if e is None else e["kok"]


class O_Cozumleme(unittest.TestCase):
    """Sözlükte olmayan fiiller ek zincirinden tanınır."""

    def test_gecmis(self):
        self.assertEqual(ozet("suladım"), (True, "geçmiş", "1t"))
        self.assertEqual(ozet("sulamadım"), (False, "geçmiş", "1t"))
        self.assertEqual(ozet("çizdik"), (True, "geçmiş", "1ç"))
        self.assertEqual(ozet("uyandı"), (True, "geçmiş", "3t"))

    def test_sert_unsuz(self):
        self.assertEqual(ozet("öptüm"), (True, "geçmiş", "1t"))
        self.assertEqual(ozet("kaçtım"), (True, "geçmiş", "1t"))

    def test_simdiki_ve_gelecek(self):
        self.assertEqual(ozet("yüzüyorum"), (True, "şimdiki", "1t"))
        self.assertEqual(ozet("yüzmüyorum"), (False, "şimdiki", "1t"))
        self.assertEqual(ozet("boyayacağım"), (True, "gelecek", "1t"))
        self.assertEqual(ozet("boyamayacağım"), (False, "gelecek", "1t"))

    def test_yeterlilik(self):
        self.assertEqual(ozet("yüzemedim"), (False, "geçmiş", "1t"))
        self.assertEqual(ozet("yüzebildim"), (True, "geçmiş", "1t"))

    def test_ayni_kok_farkli_cekim(self):
        """Ünlü daralması ve yumuşama: bekle/bekliyor, ara/arıyor, et/ediyor aynı köktür."""
        self.assertEqual(kok("bekledim"), kok("bekliyorum"))
        self.assertEqual(kok("aradım"), kok("arıyorum"))
        self.assertEqual(kok("ettim"), kok("ediyorum"))
        self.assertEqual(kok("ettim"), kok("edeceğim"))
        self.assertEqual(kok("suladım"), kok("sulamadım"))

    def test_fiil_olmayanlar(self):
        for t in ("kadın", "yardım", "kedi", "kardeşim", "ayakkabı", "masada", "yorgundum",
                  "parasızdım"):
            self.assertIsNone(eylem_ayrintili(t), t)

    def test_ad_iddia_vermez(self):
        self.assertEqual([i for i in iddialari_cikar("Kadın çok yorgundu.") if i["tur"] == "eylem"], [])


class P_YeniFiilCelisgisi(unittest.TestCase):
    """Sözlükte olmayan fiillerle olumlu/olumsuz çiftler yakalanır."""

    def test_gecmis(self):
        self.assertNotEqual(guc("Dün çamaşırları yıkadım.", "Dün çamaşırları yıkamadım."), "yok")

    def test_bilesik_fiil(self):
        self.assertNotEqual(guc("Dün akşam dans ettim.", "Dün akşam dans etmedim."), "yok")

    def test_simdiki(self):
        self.assertNotEqual(guc("Ayşe'yi her gün bekliyorum.", "Ayşe'yi hiç beklemiyorum."), "yok")

    def test_yeterlilik(self):
        self.assertNotEqual(guc("Dün gece denizde yüzdüm.", "Dün gece denizde yüzemedim."), "yok")

    def test_ucuncu_kisi(self):
        self.assertNotEqual(guc("Murat dün geç uyandı.", "Murat dün geç uyanmadı."), "yok")

    def test_geniş_inkar(self):
        self.assertNotEqual(guc("Bu tabloyu hiç boyamadım.", "Bu tabloyu geçen yıl boyadım."), "yok")


class R_Korumalar(unittest.TestCase):
    """Genel çözümleme yeni yanlış alarm üretmemeli."""

    def test_farkli_nesne(self):
        self.assertEqual(guc("Dün kapıyı boyadım.", "Dün duvarı boyamadım."), "yok")

    def test_farkli_kisi(self):
        self.assertEqual(guc("Ben dün yüzdüm.", "Annem dün yüzmedi."), "yok")

    def test_farkli_bilesik(self):
        self.assertEqual(guc("Dün telefon ettim.", "Dün dans etmedim."), "yok")

    def test_farkli_zaman(self):
        self.assertEqual(guc("Dün çiçekleri suladım.", "Bugün çiçekleri sulamadım."), "yok")

    def test_genis_zaman_kipi_farkli(self):
        self.assertEqual(guc("Çay içerim.", "Dün çay içmedim."), "yok")

    def test_farkli_kip(self):
        self.assertEqual(guc("Yarın bahçeyi sulayacağım.", "Dün bahçeyi sulamadım."), "yok")


if __name__ == "__main__":
    unittest.main()
