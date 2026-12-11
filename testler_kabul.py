"""v0.1.1 kabul testleri (belgenin 7. ve 8. bölümündeki "KIRMIZI" satırlar).

Çalıştırma:  python -m unittest testler_kabul -v

Bu testler v0.1 kodunda kırmızı düşmek üzere yazıldı; v0.1.1 yamaları onları yeşile çevirir.
"""
import os
import subprocess
import sys
import tempfile
import unittest

from celiski import celiskileri_bul, govde
from duzeltme import etiketle
from on_isleme import cumlelere_ayir, konusma_oku
from risk import cumleyi_tara

KLASOR = os.path.dirname(os.path.abspath(__file__))


def bul(*cumleler, kisi="Tanık"):
    konusma = [{"sira": i + 1, "konusmaci": kisi, "cumle": c} for i, c in enumerate(cumleler)]
    return celiskileri_bul(konusma)


def guc(*cumleler):
    r = bul(*cumleler)
    return r[0]["guc"] if r else "yok"


class A_CeliskiKurali(unittest.TestCase):
    """Belge 7, tablo A: hepsi 'çelişki yok' olmalı."""

    def test_farkli_hafta(self):
        self.assertEqual(guc("Geçen hafta Ankara'ya gittim.", "Bu hafta Ankara'ya gitmedim."), "yok")

    def test_alt_kume_zaman(self):
        self.assertEqual(guc("Dün Ali'yi gördüm.", "Dün akşam Ali'yi görmedim."), "yok")

    def test_yaziyla_saat(self):
        self.assertEqual(guc("Saat sekizde Ali'yi gördüm.", "Saat dokuzda Ali'yi görmedim."), "yok")

    def test_soru_iddia_degil(self):
        self.assertEqual(guc("Ali'yi gördün mü?", "Ali'yi görmedim."), "yok")
        self.assertEqual(guc("Dün neredeydin?", "Dün evdeydim."), "yok")

    def test_soru_isaretsiz_soru_eki(self):
        self.assertEqual(guc("Ali'yi gördün mü", "Ali'yi görmedim."), "yok")

    def test_gecmis_gelecek(self):
        self.assertEqual(guc("Ali'yi gördüm.", "Ali'yi görmeyeceğim."), "yok")

    def test_sanirim(self):
        self.assertEqual(guc("Sanırım Ali'yi gördüm.", "Ali'yi görmedim."), "yok")
        self.assertEqual(guc("Belki Ali'yi gördüm.", "Ali'yi görmedim."), "yok")
        self.assertEqual(guc("Galiba Ali'yi gördüm.", "Ali'yi görmedim."), "yok")

    def test_tirnak_ici(self):
        self.assertEqual(guc("Ali 'geldim' dedi.", "Ali gelmedi."), "yok")
        self.assertEqual(guc("Ali “geldim” dedi.", "Ali gelmedi."), "yok")

    def test_ozne_o(self):
        self.assertEqual(guc("O dün geldi.", "O dün gelmedi."), "yok")

    def test_tamlama_tek_ozel_ad_yetmez(self):
        self.assertEqual(guc("Ali'yi görmedim.", "Ali'nin kardeşini gördüm."), "yok")

    def test_farkli_kisi_eki(self):
        self.assertEqual(guc("Ali dün geldi.", "Ben dün gelmedim."), "yok")


class B_Korunacaklar(unittest.TestCase):
    """Belge 7, tablo B: şimdi doğru çalışanlar bozulmamalı."""

    def test_yuksek_kalir(self):
        self.assertEqual(guc("Dün Ali'yi gördüm.", "Dün Ali'yi hiç görmedim."), "yüksek")

    def test_farkli_dilim(self):
        self.assertEqual(guc("Dün sabah işteydim.", "Dün akşam evdeydim."), "yok")

    def test_ayni_saat(self):
        self.assertEqual(guc("Saat 8'de Ali'yi gördüm.", "Saat 8'de Ali'yi görmedim."), "yüksek")

    def test_ayni_yaziyla_saat(self):
        self.assertEqual(guc("Saat sekizde Ali'yi gördüm.", "Saat 8'de Ali'yi görmedim."), "yüksek")

    def test_bucuk_ekli(self):
        from zaman import zaman_bul
        self.assertEqual(zaman_bul("Saat dokuz buçukta geldim.")["saat"], 9.5)
        self.assertEqual(zaman_bul("Dokuz buçukta geldim.")["saat"], 9.5)
        self.assertEqual(guc("Saat dokuzda Ali'yi gördüm.", "Saat dokuz buçukta Ali'yi görmedim."), "yok")

    def test_farkli_saat(self):
        self.assertEqual(guc("Saat 8'de Ali'yi gördüm.", "Saat 9'da Ali'yi görmedim."), "yok")

    def test_genis_inkar_ozeli_kapsar(self):
        # "kafede gördüm" / "hiç görmedim": olumsuz iddia daha geniş, çelişki kalır
        self.assertEqual(guc("Dün akşam Ali'yi kafede gördüm.", "Ali'yi hiç görmedim."), "orta")

    def test_dar_inkar_genisi_kapsamaz(self):
        # "gördüm" / "parkta görmedim": olumsuz iddia daha dar, çelişki değil
        self.assertEqual(guc("Ali'yi gördüm.", "Ali'yi parkta görmedim."), "yok")

    def test_ucuncu_kisi_acik_ozne(self):
        self.assertEqual(guc("Ali dün geldi.", "Ali dün gelmedi."), "yüksek")


class C_OkumaVeGovde(unittest.TestCase):
    def test_konusmaci_buyuk_kucuk(self):
        konusma = konusma_oku("Tanık: Dün Ali'yi gördüm.\ntanık: Dün Ali'yi görmedim.")
        self.assertEqual(len(celiskileri_bul(konusma)), 1)

    def test_konusmaci_bosluk(self):
        konusma = konusma_oku("Tanık : Dün Ali'yi gördüm.\n Tanık: Dün Ali'yi görmedim.")
        self.assertEqual(len(celiskileri_bul(konusma)), 1)

    def test_kisaltma_bolunmez(self):
        self.assertEqual(cumlelere_ayir("Dr. Ali geldi."), ["Dr. Ali geldi."])
        self.assertEqual(cumlelere_ayir("Prof. Dr. Ayşe Kaya geldi. Sonra gitti."),
                         ["Prof. Dr. Ayşe Kaya geldi.", "Sonra gitti."])
        self.assertEqual(cumlelere_ayir("3. kattaydım. Sonra indim."), ["3. kattaydım.", "Sonra indim."])

    def test_govde_tek_harf_soymaz(self):
        self.assertEqual(govde("ankara"), "ankara")
        self.assertEqual(govde("kafede"), "kafe")
        self.assertEqual(govde("dışarı"), "dışarı")

    def test_atlanan_satir_uyarisi(self):
        from on_isleme import konusma_oku_ayrintili
        konusma, atlanan = konusma_oku_ayrintili("A: Merhaba.\nbiçimsiz satır\nB: İyiyim.")
        self.assertEqual(len(konusma), 2)
        self.assertEqual(atlanan, [(2, "biçimsiz satır")])

    def test_atlanan_satir_calistirda_gorunur(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "k.txt")
            with open(yol, "w", encoding="utf-8") as f:
                f.write("A: Merhaba.\nbiçimsiz satır\nB: İyiyim.\n")
            cikti = _calistir(yol)
        self.assertEqual(cikti.returncode, 0)
        self.assertIn("atlandı", cikti.stdout)

    def test_utf8_olmayan_dosya(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "ansi.txt")
            with open(yol, "w", encoding="cp1254") as f:
                f.write("Tanık: Dün akşam evdeydim.\nTanık: Dün akşam işteydim.\n")
            cikti = _calistir(yol)
        self.assertEqual(cikti.returncode, 0, cikti.stderr)
        self.assertIn("UTF-8", cikti.stdout)
        self.assertIn("işteydim", cikti.stdout)


class D_RiskKurali(unittest.TestCase):
    def puan(self, c):
        return cumleyi_tara(c)[0]

    def test_alt_dize_yanlis_alarm_yok(self):
        for c in ["Defteri unuttum.", "Bu bir inanç meselesi.", "İcraat çok iyiydi.",
                  "Şimdilik bekleyelim.", "Bu bir facia değil, acil değil.",
                  "Hemen eve geldim, şimdi yemek yiyorum.", "Davet çok güzeldi."]:
            self.assertEqual(self.puan(c), 0, c)

    def test_kacirilan_riskler(self):
        self.assertGreater(self.puan("Kodu kimseyle paylaşma."), 0)
        self.assertGreaterEqual(self.puan("Bana güvenin, acele edin."), 3)
        self.assertGreaterEqual(self.puan("Hemen kodu söyleyin."), 5)
        self.assertGreaterEqual(self.puan("Vakit yok, parayı hemen gönderin."), 5)

    def test_korunacaklar(self):
        self.assertEqual(self.puan("Kimseye söylemeyin, yoksa bloke olur."), 5)
        self.assertEqual(self.puan("Doğrulama kodunu söyler misiniz?"), 3)
        self.assertGreaterEqual(self.puan("İNANIN bana, KESİNLİKLE güvenin."), 1)

    def test_buyuk_harf_iban(self):
        self.assertEqual(self.puan("IBAN numaranı ver."), 3)
        self.assertEqual(self.puan("iban numaranı ver."), 3)

    def test_maske_etiketi_kalip_sayilir(self):
        self.assertEqual(self.puan("Parayı [IBAN] hesabına gönderin."), 3)
        self.assertGreaterEqual(self.puan("Kart numarası [KART] doğru mu?"), 3)

    def test_koruyucu_uyari_ayrimi(self):
        puan, bulunan = cumleyi_tara("Şifrenizi kimseyle paylaşmayın.")
        self.assertEqual(puan, 1)
        self.assertTrue(any("koruyucu" in ad.lower() for ad, _ in bulunan), bulunan)


class E_YanCumleZamani(unittest.TestCase):
    def test_dun_ama_bugun_yanlis_alarm_yok(self):
        self.assertEqual(bul("Dün Ali'yi gördüm ama bugün Ali'yi görmedim."), [])

    def test_tek_cumlelik_celiski(self):
        r = bul("Dün Ali'yi gördüm ama dün Ali'yi görmedim.")
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["ifade_a"]["sira"], r[0]["ifade_b"]["sira"])

    def test_yan_cumle_zaman_devralir(self):
        # ikinci yan cümle zamanı öncekinden alır: "dışarı çıkmadım" da dün akşamdır
        r = bul("Dün akşam evdeydim, dışarı çıkmadım.", "Dün akşam dışarı çıktım.")
        self.assertEqual(len(r), 1)

    def test_once_sonra_iki_yer_yanlis_alarm_yok(self):
        self.assertEqual(bul("Dün akşam önce evdeydim, sonra işteydim."), [])


class F_DuzeltmeEtiketi(unittest.TestCase):
    def test_ornek_ifade_duzeltme(self):
        with open(os.path.join(KLASOR, "ornek_ifade.txt"), encoding="utf-8") as f:
            r = etiketle(celiskileri_bul(konusma_oku(f.read())))
        cift = {(t["ifade_a"]["sira"], t["ifade_b"]["sira"]): t["etiket"] for t in r}
        self.assertEqual(cift.get((5, 9)), "olası düzeltme")


class G_Cikti(unittest.TestCase):
    def test_baslik_olasi_tutarsizlik(self):
        cikti = _calistir(os.path.join(KLASOR, "ornek_ifade.txt"))
        self.assertEqual(cikti.returncode, 0, cikti.stderr)
        self.assertIn("OLASI TUTARSIZLIKLAR", cikti.stdout)
        self.assertNotIn("=== ÇELİŞKİLER", cikti.stdout)
        self.assertIn("OLASI DÜZELTME", cikti.stdout)

    def test_maskeleme_varsayilan(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "k.txt")
            with open(yol, "w", encoding="utf-8") as f:
                f.write("Arayan: Parayı TR12 3456 7890 1234 5678 9012 34 hesabına gönderin.\n")
            cikti = _calistir(yol)
        self.assertNotIn("TR12", cikti.stdout)
        self.assertIn("[IBAN]", cikti.stdout)


def _calistir(yol):
    ortam = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, os.path.join(KLASOR, "calistir.py"), yol],
                          capture_output=True, text=True, encoding="utf-8", env=ortam)


if __name__ == "__main__":
    unittest.main()
