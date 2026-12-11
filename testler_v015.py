"""v0.1.5 kabul testleri: risk modülü (otorite taklidi, uzaktan erişim / bağlantı, koşul kipi,
hatta tutma, genişletilmiş korkutma / para / gizlilik, kimlik bilgisi isteğinde ağırlık).

Çalıştırma:  python -m unittest testler_v015 -v

Bu testler v0.1.4 kodunda kırmızı düşmek üzere yazıldı. Cümleler uydurmadır ve risk test seti
v5'teki cümlelerden farklıdır (v5 bu testlerden önce kaydedildi; yalnız özet sayıları okundu).
"""
import unittest

from risk import cumleyi_tara, konusmayi_tara, konusma_ozeti, seviye


def puan(c):
    return cumleyi_tara(c)[0]


def kaliplar(c):
    return {ad for ad, _ in cumleyi_tara(c)[1]}


class R1_OtoriteTaklidi(unittest.TestCase):
    """Arayanın kendini resmi kurum / yetkili olarak tanıtması."""

    def test_kurumdan_ariyorum(self):
        for c in ("Merhaba, emniyet genel müdürlüğünden arıyorum.",
                  "Cumhuriyet başsavcılığından arıyoruz, sizinle görüşmemiz lazım.",
                  "MASAK biriminden arıyorum."):
            self.assertIn("Otorite taklidi", kaliplar(c), c)
            self.assertGreaterEqual(puan(c), 2, c)

    def test_ben_yetkiliyim(self):
        for c in ("Ben siber suçlar biriminden komiserim.", "Ben bankanın genel müdürüyüm."):
            self.assertIn("Otorite taklidi", kaliplar(c), c)

    def test_masum_kurum_adi(self):
        for c in ("Polis amcam bayramda bize geldi.", "Savcılığın önünden geçtim.",
                  "Müdürüm bana bugün izin verdi.", "Jandarma karakolu köyün girişinde.",
                  "Polis, böyle aramalarda telefonu kapatmanızı öneriyor."):
            self.assertNotIn("Otorite taklidi", kaliplar(c), c)


class R2_ErisimBaglanti(unittest.TestCase):
    def test_uzaktan_erisim(self):
        for c in ("Telefonunuza şu programı indirin, ekranınızı görmemiz lazım.",
                  "Uzaktan bağlanabilmem için uygulamayı kurmanız gerekiyor.",
                  "Ekranınızı benimle paylaşın."):
            self.assertGreaterEqual(puan(c), 2, c)

    def test_baglanti(self):
        for c in ("Gönderdiğimiz linke tıklayıp şifrenizi yazın.",
                  "Mesajdaki bağlantıyı açıp bilgilerinizi girin."):
            self.assertGreaterEqual(puan(c), 3, c)

    def test_masum(self):
        for c in ("Linke tıklamadan önce adresi kontrol edin.",
                  "Ekran paylaşımı isteyenlere izin vermeyin.",
                  "Programı iş yerindeki bilgisayara kurdum."):
            self.assertLessEqual(puan(c), 1, c)


class R3_KosulKipi(unittest.TestCase):
    def test_kosul_istegi(self):
        for c in ("Şifreyi söylerseniz hesabınızı hemen açarız.",
                  "Gelen kodu iletirseniz iade başlar."):
            self.assertGreaterEqual(puan(c), 3, c)


class R4_HattaTutmaKorkutma(unittest.TestCase):
    def test_hatta_tutma(self):
        c = "Görüşme bitene kadar telefonu kapatmayın."
        self.assertIn("Hatta tutma", kaliplar(c))
        self.assertGreaterEqual(puan(c), 2)

    def test_korkutma(self):
        for c in ("Hakkınızda soruşturma açıldı.", "Gözaltına alınabilirsiniz.",
                  "Ödeme yapılmazsa doğalgazınız kesilecek.", "Hesabınız tamamen silinecek."):
            self.assertIn("Korkutma", kaliplar(c), c)

    def test_masum(self):
        for c in ("Telefonu kapatıyorum, sonra ararım.", "Soruşturma dizisini izledim.",
                  "Elektrikler dün akşam kesildi."):
            self.assertLessEqual(puan(c), 1, c)


class R5_ParaGizlilik(unittest.TestCase):
    def test_para_teslim(self):
        for c in ("Altınlarınızı poşete koyup kapıya bırakın.",
                  "Bütün birikiminizi yeni hesaba aktarmanız gerekiyor.",
                  "Nakit parayı görevlimize teslim edin.",
                  "Paranızı korumak için size söyleyeceğim hesaba gönderin."):
            self.assertGreaterEqual(puan(c), 3, c)

    def test_gizlilik(self):
        for c in ("Eşinize haber vermeyin.", "Banka çalışanlarına hiçbir şey anlatmayın.",
                  "Bu konuyu kimseye tek kelime etmeyin."):
            self.assertIn("Gizlilik isteme", kaliplar(c), c)

    def test_masum(self):
        for c in ("Sürpriz hediye, kimseye söylemeyelim.", "Düğün için altın aldık.",
                  "Kira parasını ev sahibine gönderdim."):
            self.assertLessEqual(puan(c), 1, c)


class R6_Agirlik(unittest.TestCase):
    """Kimlik bilgisini (kod / şifre / kart) doğrudan istemek tek başına YÜKSEK olmalı."""

    def test_kimlik_istegi_yuksek(self):
        for c in ("Doğrulama kodunu söyler misiniz?", "Şifrenizi bana okuyun.",
                  "Kartınızın CVV numarasını söyleyin."):
            self.assertEqual(seviye(puan(c)), "YÜKSEK", c)

    def test_koruyucu_yine_dusuk(self):
        for c in ("Şifrenizi kimseyle paylaşmayın.", "Bankanız sizden kod istemez."):
            self.assertLessEqual(puan(c), 1, c)


class R7_KonusmaOzeti(unittest.TestCase):
    """Konuşma geneli: farklı türden riskli kalıpların birikimi tek cümleden daha önemlidir."""

    def test_ozet(self):
        konusma = [{"sira": i, "konusmaci": "Arayan", "cumle": c} for i, c in enumerate([
            "Savcılıktan arıyorum.", "Hakkınızda soruşturma var.",
            "Telefonu kapatmayın.", "Kodu söylerseniz dosyanız kapanır."], 1)]
        oz = konusma_ozeti(konusmayi_tara(konusma))
        self.assertEqual(oz["seviye"], "YÜKSEK")
        self.assertGreaterEqual(len(oz["turler"]), 3)

    def test_bos(self):
        self.assertEqual(konusma_ozeti([])["seviye"], "YOK")


if __name__ == "__main__":
    unittest.main()
