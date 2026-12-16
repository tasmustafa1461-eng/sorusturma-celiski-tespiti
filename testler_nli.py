"""NLI cross-encoder katmanı birim testleri (saf Python, sahte puanlayıcıyla çevrimdışı)."""
import unittest

import anlamsal
import degerlendir
import nli_katmani


class NliKatmaniTest(unittest.TestCase):
    def test_etiket_indeksleri_farkli_siralamalar(self):
        # Standart MNLI/XNLI (DeBERTa-v3)
        idx1 = nli_katmani._etiket_indeksleri_bul({0: "entailment", 1: "neutral", 2: "contradiction"})
        self.assertEqual(idx1, {"entailment": 0, "neutral": 1, "contradiction": 2})
        # Ters sıralama (bazı RoBERTa modelleri)
        idx2 = nli_katmani._etiket_indeksleri_bul({0: "CONTRADICTION", 1: "NEUTRAL", 2: "ENTAILMENT"})
        self.assertEqual(idx2, {"contradiction": 0, "neutral": 1, "entailment": 2})

    def test_simetrik_puanlama_yuksek_orta_ve_zayif_yon_korumasi(self):
        # Her iki yön de yüksek çelişki -> yüksek
        s1 = nli_katmani.cift_puanla(
            "Zarfı hiç açmadan çöpe attım.",
            "Zarfın içinden çıkan faturayı muhasebeye verdim.",
            kalkan_acik=False,
            puanlayici=lambda a, b: {"contradiction": 0.92, "entailment": 0.03, "neutral": 0.05},
        )
        self.assertEqual(s1["sinif"], "celiski")
        self.assertEqual(s1["guc"], "yüksek")
        self.assertAlmostEqual(s1["celiski_olasiligi"], 0.92)

        # Ortalama orta, her iki yön >= min_yon_esik -> orta
        s2 = nli_katmani.cift_puanla(
            "Cümle A.",
            "Cümle B.",
            kalkan_acik=False,
            puanlayici=lambda a, b: {"contradiction": 0.76, "entailment": 0.10, "neutral": 0.14},
        )
        self.assertEqual(s2["sinif"], "celiski")
        self.assertEqual(s2["guc"], "orta")

        # Tek yön çok yüksek (0.95), ters yön çok düşük (0.20) -> zayıf yön koruması eler
        def asimetrik(a, b):
            if a == "A":
                return {"contradiction": 0.95, "entailment": 0.02, "neutral": 0.03}
            return {"contradiction": 0.20, "entailment": 0.10, "neutral": 0.70}

        s3 = nli_katmani.cift_puanla("A", "B", kalkan_acik=False, puanlayici=asimetrik)
        self.assertNotEqual(s3["sinif"], "celiski")

    def test_deterministik_kalkanlar_nli_oncesi_eler(self):
        cagri_sayisi = [0]

        def sahte(a, b):
            cagri_sayisi[0] += 1
            return {"contradiction": 0.99, "entailment": 0.005, "neutral": 0.005}

        # Bağlam yetersiz: tahmin -> belirsiz, model çağrılmaz
        s_belirsiz = nli_katmani.cift_puanla(
            "Sanırım dün faturayı ödemedim.",
            "Dün faturayı ödedim.",
            kalkan_acik=True,
            puanlayici=sahte,
        )
        self.assertEqual(s_belirsiz["sinif"], "belirsiz")
        self.assertTrue(s_belirsiz["elendi"])

        # Parça-bütün uyumlu -> tutarli, model çağrılmaz
        s_tutarli = nli_katmani.cift_puanla(
            "Kitabın tamamını okumadım.",
            "Kitabın giriş bölümünü okudum.",
            kalkan_acik=True,
            puanlayici=sahte,
        )
        self.assertEqual(s_tutarli["sinif"], "tutarli")
        self.assertTrue(s_tutarli["elendi"])
        self.assertEqual(cagri_sayisi[0], 0)

    def test_anlamsal_analiz_nli_saglayici_yonlendirmesi(self):
        konusma = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Zarfı hiç açmadan çöpe attım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Zarfın içinden çıkan faturayı inceledim."},
        ]
        sonuc = anlamsal.anlamsal_analiz(
            konusma,
            saglayici="nli",
            capraz_dahil=False,
            cagirici=lambda a, b: {"contradiction": 0.91, "entailment": 0.04, "neutral": 0.05},
        )
        self.assertEqual(sonuc["saglayici"], "nli")
        self.assertTrue(sonuc["cevrimdisi"])
        self.assertEqual(len(sonuc["tutarsizliklar"]), 1)
        self.assertEqual(sonuc["tutarsizliklar"][0]["kaynak"], "nli_cross_encoder")
        self.assertEqual(sonuc["tutarsizliklar"][0]["guc"], "yüksek")

    def test_degerlendir_hibrit_nli_akisi(self):
        # Kural motorunun yakalayamadığı anlamsal çifti NLI yakalar
        var, kaynak, hata = degerlendir._tahmin_ayrintili(
            "Zarfı hiç açmadan çöpe attım.",
            "Zarfın içinden çıkan faturayı muhasebeye verdim.",
            ai_nli=True,
            ai_cagirici=lambda a, b: {"contradiction": 0.89, "entailment": 0.05, "neutral": 0.06},
        )
        self.assertTrue(var)
        self.assertEqual(kaynak, "nli")
        self.assertIsNone(hata)

        # Kural motorunun yakaladığı çiftte NLI çağrılmaz
        cagirildi = [False]

        def sahte(a, b):
            cagirildi[0] = True
            return {"contradiction": 0.01, "entailment": 0.98, "neutral": 0.01}

        var2, kaynak2, _ = degerlendir._tahmin_ayrintili(
            "Dün evdeydim.",
            "Dün evde değildim.",
            ai_nli=True,
            ai_cagirici=sahte,
        )
        self.assertTrue(var2)
        self.assertEqual(kaynak2, "kural")
        self.assertFalse(cagirildi[0])


if __name__ == "__main__":
    unittest.main()
