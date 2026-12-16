"""Polis soruşturma ifadeleri testlerinde tespit edilen eksikler için doğrulama testleri."""
import unittest

from celiski import celiskileri_bul, delil_celiskileri_bul, tanik_supheli_celiskileri_bul, tum_celiskileri_bul
from on_isleme import cumlelere_ayir, konusma_oku
from risk import cumleyi_tara
from zaman import zaman_bul


class TestPolisSenaryoEksikleri(unittest.TestCase):
    def test_sayisal_tarih_bicimi(self):
        z = zaman_bul("14.12.2026 günü saat 21:00 sıralarında evdeydim.")
        self.assertEqual(z["gun"], ("takvim", (2026, 12, 14)))
        self.assertEqual(z["saat"], 21.0)

        z_iso = zaman_bul("2026-11-12 tarihinde saat 09:30'da geldim.")
        self.assertEqual(z_iso["gun"], ("takvim", (2026, 11, 12)))
        self.assertEqual(z_iso["saat"], 9.5)

        # Farklı sayısal tarihlerdeki beyanlar çelişmemeli
        k = konusma_oku(
            "Şüpheli: 12.11.2026 günü saat 21:00'de evdeydim.\n"
            "Şüpheli: 14.12.2026 günü saat 21:00'de parktaydım.\n"
        )
        self.assertEqual(celiskileri_bul(k), [])

    def test_saat_toleransi_delil_ifade_s2_s11(self):
        # 2 dk fark: 22:00 <-> 22:02 (tek kart, tekrar yok)
        k1 = konusma_oku(
            "Şüpheli: Saat 22:00'de evdeydim, dışarı çıkmadım.\n"
            "HTS Kaydı: Saat 22:02'de park baz istasyonundan sinyal verdi.\n"
        )
        d1 = delil_celiskileri_bul(k1)
        self.assertEqual(len(d1), 1)
        self.assertEqual(d1[0]["tur"], "delil_ifade_alibi")

        # S2: 02:30 <-> PTS 02:28
        k2 = konusma_oku(
            "Şüpheli: 14.12.2026 günü saat 02:30'da evdeydim.\n"
            "PTS Kaydı: 14.12.2026 günü saat 02:28'de köprü gişesinden geçiş tespit edildi.\n"
        )
        d2 = delil_celiskileri_bul(k2)
        self.assertTrue(any(x["tur"] == "delil_ifade_alibi" for x in d2))

        # S11: 23:00 <-> HTS 23:08 ve Müşteki 23:10
        k11 = konusma_oku(
            "Şüpheli: Saat 23:00'te evdeydim, dışarı çıkmadım. Hiçbir şekilde para almadım.\n"
            "HTS Kaydı: Saat 23:08'de park baz istasyonundan sinyal verdi.\n"
            "Müşteki: Saat 23:10'da cebimdeki 4.500 TL parayı aldı.\n"
        )
        t11 = tum_celiskileri_bul(k11)
        self.assertTrue(any(x["tur"] == "delil_ifade_alibi" for x in t11["delil_ifade"]))
        self.assertTrue(len(t11["tanik_supheli"]) >= 1)

        # Negatif: 60 dk fark (08:00 <-> 09:00) delil çelişkisi üretmemeli
        k_neg = konusma_oku(
            "Şüpheli: Saat 08:00'de evdeydim.\n"
            "HTS Kaydı: Saat 09:00'da park baz istasyonundan sinyal verdi.\n"
        )
        self.assertEqual(delil_celiskileri_bul(k_neg), [])

    def test_saat_araligi_alibi_ve_yalnizlik_s1(self):
        k = konusma_oku(
            "Şüpheli: 14.12.2026 günü saat 21:00 ile 23:00 arası evde tek başımaydım, dışarı hiç çıkmadım.\n"
            "Şüpheli: Saat 22:15 sıralarında parkta Ahmet ile karşılaştım.\n"
        )
        c = celiskileri_bul(k)
        turler = {x["tur"] for x in c}
        self.assertIn("yer", turler)
        self.assertIn("refakat", turler)

    def test_mantik_itibaren_ve_iki_cumle_s4(self):
        # 23:00'ten itibaren telefon kapalı <-> 23:40'ta eşimi arayıp
        k_tel = konusma_oku(
            "Şüpheli: Saat 23:00'ten itibaren telefonum tamamen kapalıydı.\n"
            "Şüpheli: Saat 23:40'ta eşimi arayıp eve geç kalacağımı söyledim.\n"
        )
        c_tel = celiskileri_bul(k_tel)
        self.assertTrue(any(x["tur"] == "mantik" for x in c_tel))

        # Zifiri karanlık <-> 30 metre öteden yüz/mavi mont teşhisi (iki ayrı cümle)
        k_kar = konusma_oku(
            "Tanık: Sokak zifiri karanlıktı.\n"
            "Tanık: 30 metre öteden şahsın yüzünü ve mavi montunu net gördüm.\n"
        )
        c_kar = celiskileri_bul(k_kar)
        self.assertTrue(any(x["tur"] == "mantik" for x in c_kar))

        # Negatif: ses duyma karanlıkla çelişmez
        k_ses = konusma_oku(
            "Tanık: Sokak zifiri karanlıktı.\n"
            "Tanık: 30 metre öteden bağırma sesini duydum.\n"
        )
        self.assertEqual(celiskileri_bul(k_ses), [])

    def test_para_tutari_ve_para_alimi_s3_s11(self):
        k3 = konusma_oku(
            "Müşteki: Şüpheliye 150.000 TL gönderdim.\n"
            "Şüpheli: Hesabıma 50.000 TL geldi.\n"
            "Şüpheli: Hiçbir şekilde para almadım.\n"
        )
        t3 = tum_celiskileri_bul(k3)
        self.assertTrue(any(x["tur"] == "durum" and "para_alimi" in x["gerekce"] for x in t3["kendi_ici"]))
        self.assertTrue(any(x["tur"] == "tanik_supheli_eskal" and "150000 TL" in x["gerekce"] for x in t3["tanik_supheli"]))

    def test_risk_kesinlikle_yanlis_alarm_yok(self):
        for cumle in (
            "Kesinlikle bıçak yoktu.",
            "Kesinlikle tanımam.",
            "Kesinlikle olay yerinde değildim.",
        ):
            puan, bulunan = cumleyi_tara(cumle)
            self.assertEqual(puan, 0, f"Yanlış alarm: {cumle} -> {bulunan}")

        puan_ok, _ = cumleyi_tara("Kesinlikle güvenli bir hesaptır.")
        self.assertGreaterEqual(puan_ok, 1)

    def test_tutanak_kisaltma_mh(self):
        cumleler = cumlelere_ayir("İkametim Çankaya Mh. Atatürk Sk. No. 12 adresindedir.")
        self.assertEqual(len(cumleler), 1)

    def test_govdeleme_olay_yeri_ve_is_yeri(self):
        k1 = konusma_oku(
            "Şüpheli: Dün olay yerindeydim.\n"
            "Şüpheli: Dün olay yerinde değildim.\n"
        )
        c1 = celiskileri_bul(k1)
        self.assertEqual(len(c1), 1)
        self.assertIn("olay yeri", c1[0]["gerekce"])
        self.assertNotIn('"yerin"', c1[0]["gerekce"])

        k2 = konusma_oku(
            "Şüpheli: Dün saat 22:00'de evdeydim.\n"
            "Şüpheli: Dün saat 22:00'de iş yerindeydim.\n"
        )
        c2 = celiskileri_bul(k2)
        self.assertEqual(len(c2), 1)
        self.assertIn("iş yeri", c2[0]["gerekce"])
        self.assertNotIn('"yerin"', c2[0]["gerekce"])

    def test_cift_alibi_karti_tekrari_yok(self):
        k = konusma_oku(
            "Şüpheli: Saat 22:00'de evdeydim, dışarı çıkmadım.\n"
            "Tanık: Saat 22:00'de şüpheliyi parkta gördüm.\n"
        )
        ts = tanik_supheli_celiskileri_bul(k)
        alibi_kartlar = [x for x in ts if x["tur"] == "tanik_supheli_alibi"]
        self.assertEqual(len(alibi_kartlar), 1)


if __name__ == "__main__":
    unittest.main()
