"""v0.1.2 kabul testleri (olcumler/BULGULAR_test_v2.md'deki genel nedenli hatalar).

Çalıştırma:  python -m unittest testler_v012 -v

Bu testler v0.1.1 kodunda kırmızı düşmek üzere yazıldı. Cümleler uydurmadır. Test v3'teki
cümlelere bakılarak yazılmadı (v3 bu testlerden önce kaydedildi ve ölçüm dışında açılmadı).
"""
import unittest

from celiski import celiskileri_bul, eylem_ayrintili
from risk import cumleyi_tara


def guc(c1, c2):
    r = celiskileri_bul([{"sira": 1, "konusmaci": "K", "cumle": c1},
                         {"sira": 2, "konusmaci": "K", "cumle": c2}])
    return r[0]["guc"] if r else "yok"


class H_EvrenselInkar(unittest.TestCase):
    """'kimse', 'hiçbir yer', 'hiçbir şey' içeren olumsuz iddia her olumlu bağlamı kapsar."""

    def test_kimseye(self):
        self.assertNotEqual(guc("Dün Hakan'a kitabı verdim.", "Kitabı kimseye vermedim."), "yok")

    def test_hicbir_yere(self):
        self.assertNotEqual(guc("Yarın Konya'ya gideceğim.", "Yarın hiçbir yere gitmeyeceğim."), "yok")

    def test_kimseyle(self):
        self.assertNotEqual(guc("Kimseyle konuşmadım.", "Dün Selim'le konuştum."), "yok")

    def test_hic_kimseyi(self):
        self.assertNotEqual(guc("Hiç kimseyi aramadım.", "Annemi aradım."), "yok")

    def test_hicbir_sey(self):
        self.assertNotEqual(guc("Kardeşime bir şey söyledim.", "Kardeşime hiçbir şey söylemedim."), "yok")

    def test_farkli_zaman_korunur(self):
        self.assertEqual(guc("Dün kimseyi görmedim.", "Bugün Ali'yi gördüm."), "yok")

    def test_kalan_baglam_alt_kume_olmali(self):
        # "kimseye PARA vermedim" / "Ali'ye KİTAP verdim": kalan bağlam (para) olumluda yok
        self.assertEqual(guc("Kimseye para vermedim.", "Ali'ye kitap verdim."), "yok")

    def test_farkli_kip_korunur(self):
        self.assertEqual(guc("Kimseyle konuşmadım.", "Selim'le konuşacağım."), "yok")


class I_GenisZamanZarfi(unittest.TestCase):
    """'yıllardır, uzun zamandır, hiçbir zaman' bağlam sayılmaz; geniş inkâr olarak okunur."""

    def test_yillardir(self):
        self.assertNotEqual(guc("Ali'yi yıllardır görmedim.", "Ali'yi geçen hafta gördüm."), "yok")

    def test_uzun_zamandir(self):
        self.assertNotEqual(guc("Uzun zamandır Ayşe'yi aramadım.", "Dün Ayşe'yi aradım."), "yok")

    def test_hicbir_zaman(self):
        self.assertNotEqual(guc("Hiçbir zaman Bursa'ya gitmedim.", "Geçen yıl Bursa'ya gittim."), "yok")

    def test_yan_cumlede_devralmaz(self):
        # "dün" ilk yan cümlede; "yıllardır" yan cümlesi onu devralmamalı, geniştir
        self.assertNotEqual(guc("Dün işe gittim ama Ali'yi yıllardır görmedim.",
                                "Geçen ay Ali'yi gördüm."), "yok")


class J_YonluZaman(unittest.TestCase):
    """Olumsuz iddianın zamanı olumluyu kapsıyorsa karşılaştırılır; tersi karşılaştırılmaz."""

    def test_olumsuz_genis(self):
        self.assertEqual(guc("Dün öğlen Hakan'ı aradım.", "Dün Hakan'ı aramadım."), "orta")

    def test_olumsuz_genis_yer(self):
        self.assertEqual(guc("Dün akşam evdeydim.", "Dün evde değildim."), "orta")

    def test_olumsuz_genis_saat(self):
        self.assertEqual(guc("Dün akşam saat 8'de Ali'yi gördüm.", "Dün akşam Ali'yi görmedim."), "orta")

    def test_olumsuz_dar_korunur(self):
        self.assertEqual(guc("Dün Ali'yi gördüm.", "Dün akşam Ali'yi görmedim."), "yok")

    def test_farkli_gun_korunur(self):
        self.assertEqual(guc("Pazartesi sabah Ali'yi gördüm.", "Salı Ali'yi görmedim."), "yok")

    def test_iki_yer_esit_zaman_ister(self):
        self.assertEqual(guc("Dün akşam evdeydim.", "Dün işteydim."), "yok")


class K_YeterlilikOlumsuzu(unittest.TestCase):
    def test_cozumleme(self):
        for t, kok, olumlu in [("bulamadım", "bul", False), ("göremedim", "gör", False),
                               ("gidemedim", "git", False), ("arayamadım", "ara", False),
                               ("bulamayacağım", "bul", False), ("bulabildim", "bul", True),
                               ("aramadım", "ara", False), ("aradım", "ara", True)]:
            e = eylem_ayrintili(t)
            self.assertIsNotNone(e, t)
            self.assertEqual((e["kok"], e["olumlu"]), (kok, olumlu), t)

    def test_celiski(self):
        self.assertEqual(guc("Dün anahtarı buldum.", "Dün anahtarı bulamadım."), "yüksek")


class L_RiskKendiEylemi(unittest.TestCase):
    """Konuşmacı kendi yaptığını anlatıyorsa (1. kişi fiil, karşıya hitap yok) kalıp puan vermez."""

    def puan(self, c):
        return cumleyi_tara(c)[0]

    def test_kendi_islemi(self):
        for c in ["Havale ile borcumu ödedim.", "Şifremi dün değiştirdim.",
                  "Kimseye söylemedim, kendim hallettim.", "EFT ile kirayı gönderdim.",
                  "Parola olarak doğum tarihimi kullanmıyorum."]:
            self.assertEqual(self.puan(c), 0, c)

    def test_hitap_varsa_sayilir(self):
        self.assertGreaterEqual(self.puan("Parayı yanlışlıkla hesabınıza gönderdim."), 3)
        self.assertGreaterEqual(self.puan("Hemen gönderin, ben bekliyorum."), 2)
        self.assertGreaterEqual(self.puan("Kodu size gönderdim, okur musunuz?"), 3)

    def test_eskiler_korunur(self):
        self.assertGreaterEqual(self.puan("Hemen kodu söyleyin."), 5)
        self.assertEqual(self.puan("Doğrulama kodunu söyler misiniz?"), 3)
        self.assertEqual(self.puan("Kimseye söylemeyin, yoksa bloke olur."), 5)


if __name__ == "__main__":
    unittest.main()
