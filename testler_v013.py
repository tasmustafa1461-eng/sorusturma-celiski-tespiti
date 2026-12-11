"""v0.1.3 kabul testleri (CLAUDE.md "Yapılacaklar" 3. madde: v3'te görülen genel hatalar).

Çalıştırma:  python -m unittest testler_v013 -v

Bu testler v0.1.2 kodunda kırmızı düşmek üzere yazıldı. Cümleler uydurmadır. Test seti v4'e
bakılarak yazılmadı (v4 bu testlerden önce kaydedildi; yalnız özet sayıları okundu).
"""
import unittest

from celiski import celiskileri_bul
from risk import cumleyi_tara
from zaman import anahtar_metni, zaman_anahtari, zaman_bul


def guc(c1, c2):
    r = celiskileri_bul([{"sira": 1, "konusmaci": "K", "cumle": c1},
                         {"sira": 2, "konusmaci": "K", "cumle": c2}])
    return r[0]["guc"] if r else "yok"


def metin(c):
    return anahtar_metni(zaman_anahtari(zaman_bul(c)))


class M_HaftaGun(unittest.TestCase):
    """Hafta, hafta sonu ve hafta içi kendi günlerini kapsar (yalnız olumsuz geniş olduğunda)."""

    def test_zaman_metni(self):
        self.assertEqual(metin("Geçen hafta salı geldim."), "geçen hafta salı")
        self.assertEqual(metin("Hafta sonu evdeydim."), "hafta sonu")
        self.assertEqual(metin("Geçen hafta içi evdeydim."), "geçen hafta içi")

    def test_hafta_sonu_pazar(self):
        self.assertNotEqual(guc("Hafta sonu hiç sinemaya gitmedim.", "Pazar akşamı sinemaya gittim."), "yok")

    def test_hafta_ici_sali(self):
        self.assertNotEqual(guc("Hafta içi Ece'yi aramadım.", "Salı günü Ece'yi aradım."), "yok")

    def test_bu_hafta_persembe(self):
        self.assertNotEqual(guc("Bu hafta Ece'yi aramadım.", "Bu hafta perşembe Ece'yi aradım."), "yok")

    def test_hafta_sonu_kimse(self):
        self.assertNotEqual(guc("Hafta sonu kimseyi görmedim.", "Cumartesi Tolga'yı gördüm."), "yok")

    def test_hafta_disi_gun_korunur(self):
        self.assertEqual(guc("Hafta sonu Ece'yi aramadım.", "Perşembe Ece'yi aradım."), "yok")

    def test_farkli_hafta_korunur(self):
        self.assertEqual(guc("Geçen hafta Ece'yi aramadım.", "Bu hafta salı Ece'yi aradım."), "yok")

    def test_ters_yon_korunur(self):
        self.assertEqual(guc("Hafta sonu Ece'yi aradım.", "Pazar Ece'yi aramadım."), "yok")


class N_SimdikiGenisInkar(unittest.TestCase):
    """'aylardır görmüyorum' (şimdiki, geniş zarf) geçmişteki olumlu iddiayı kapsar."""

    def test_aylardir(self):
        self.assertNotEqual(guc("Selin'i aylardır görmüyorum.", "Selin'i geçen ay gördüm."), "yok")

    def test_gundur(self):
        self.assertNotEqual(guc("Üç gündür evden çıkmıyorum.", "Dün evden çıktım."), "yok")

    def test_gelecek_korunur(self):
        self.assertEqual(guc("Selin'i aylardır görmüyorum.", "Selin'i yarın göreceğim."), "yok")

    def test_kisa_sure_eski_tarih_korunur(self):
        self.assertEqual(guc("Üç gündür Selin'i aramıyorum.", "Geçen yıl Selin'i aradım."), "yok")

    def test_olumlu_genis_korunur(self):
        self.assertEqual(guc("Selin'i yıllardır görüyorum.", "Geçen ay Selin'i görmedim."), "yok")


class O_Henuz(unittest.TestCase):
    """'henüz' bağlam sayılmaz; 'henüz göndermedim' bugüne kadarki her zamanı kapsar."""

    def test_henuz(self):
        self.assertNotEqual(guc("Dosyayı henüz göndermedim.", "Dosyayı dün gönderdim."), "yok")

    def test_henuz_kimse(self):
        self.assertNotEqual(guc("Henüz kimseyi aramadım.", "Bu sabah Can'ı aradım."), "yok")

    def test_gelecek_korunur(self):
        self.assertEqual(guc("Dosyayı henüz göndermedim.", "Dosyayı yarın göndereceğim."), "yok")


class P_Alici(unittest.TestCase):
    """'size' ile 'hesabınıza' aynı alıcıdır (#72 gerilemesi)."""

    def test_size_hesabiniza(self):
        self.assertNotEqual(guc("Size para göndermedik.", "Hesabınıza dün para gönderdik."), "yok")

    def test_bana_hesabima(self):
        self.assertNotEqual(guc("Bana para göndermedi Ali.", "Ali hesabıma para gönderdi."), "yok")

    def test_farkli_nesne_korunur(self):
        self.assertEqual(guc("Size mesaj göndermedim.", "Hesabınıza para gönderdim."), "yok")

    def test_farkli_alici_korunur(self):
        self.assertEqual(guc("Size para göndermedik.", "Bize para gönderdiler."), "yok")


class Q_Risk(unittest.TestCase):
    def puan(self, c):
        return cumleyi_tara(c)[0]

    def test_tus_adi_istek_degil(self):
        # "gönder" burada tuşun adıdır; istek sayılırsa "kendi eylemi" kuralı devre dışı kalır
        self.assertEqual(self.puan("Onay kodu gelmedi, yeniden gönder düğmesine bastım."), 0)
        self.assertEqual(self.puan("Şifre ekranında öde butonuna bastım."), 0)

    def test_koruyucu_istemez(self):
        self.assertLessEqual(self.puan("Bankanız telefonda şifre istemez."), 1)
        self.assertLessEqual(self.puan("Görevliler sizden doğrulama kodu sormaz."), 1)

    def test_koruyucu_kart(self):
        self.assertLessEqual(self.puan("Kimseye kart bilgilerinizi vermeyin."), 1)
        self.assertLessEqual(self.puan("CVV numaranızı kimseyle paylaşmayın."), 1)

    def test_istekler_korunur(self):
        self.assertGreaterEqual(self.puan("Hemen gönderin, bekliyorum."), 2)
        self.assertGreaterEqual(self.puan("Kart bilgilerinizi söyler misiniz?"), 3)
        self.assertGreaterEqual(self.puan("Şifrenizi bana söyleyin, kimseyle paylaşmayın."), 3)
        self.assertGreaterEqual(self.puan("Kartınızın arkasındaki CVV numarasını okuyun."), 3)


if __name__ == "__main__":
    unittest.main()
