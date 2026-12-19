"""NLI cross-encoder katmanı birim testleri (saf Python, sahte puanlayıcıyla çevrimdışı)."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

import anlamsal
import boru_hatti
import calistir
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

    def test_v2010_genel_nli_yanlis_alarm_kalkanlari(self):
        cagri_sayisi = [0]

        def sahte(a, b):
            cagri_sayisi[0] += 1
            return {"contradiction": 0.99, "entailment": 0.005, "neutral": 0.005}

        # 1) Yardım ettim / Para vermedim (uyumlu farklı eylem)
        s81 = nli_katmani.cift_puanla("Yardım ettim.", "Para vermedim.", kalkan_acik=True, puanlayici=sahte)
        self.assertEqual(s81["sinif"], "tutarli")
        self.assertTrue(s81["elendi"])

        # 2) Yalın olumsuz bütün + aynı fiilin kısmi nesnesi (Kitabı okumadım / Kitabın arka kapağını okudum)
        s85 = nli_katmani.cift_puanla("Kitabı okumadım.", "Kitabın arka kapağını okudum.", kalkan_acik=True, puanlayici=sahte)
        self.assertEqual(s85["sinif"], "tutarli")
        self.assertTrue(s85["elendi"])

        # 3) Olumlu tanıma + güncel görüşmeme (Ahmet'i tanıyorum / Ahmet'le uzun zamandır görüşmüyorum)
        s88 = nli_katmani.cift_puanla("Ahmet'i tanıyorum.", "Ahmet'le uzun zamandır görüşmüyorum.", kalkan_acik=True, puanlayici=sahte)
        self.assertEqual(s88["sinif"], "tutarli")
        self.assertTrue(s88["elendi"])

        # 4) Farklı özne + olumlu + ortak içerik yok (ilgisiz çift koruması)
        s91 = nli_katmani.cift_puanla("Arabamı tamire verdim.", "Kızım piyano dersi alıyor.", kalkan_acik=True, puanlayici=sahte)
        self.assertEqual(s91["sinif"], "tutarli")
        self.assertTrue(s91["elendi"])
        self.assertEqual(cagri_sayisi[0], 0)

        # Pozitif korumalar: gerçek çelişkiler elenmemeli
        for c1, c2 in (
            ("Kitabı hiç okumadım.", "Kitabın arka kapağını okudum."),
            ("Sözleşmeyi imzalamadım.", "Sözleşmenin ilk sayfasını imzaladım."),
            ("Ahmet'i hiç tanımıyorum.", "Ahmet'le dün görüştük."),
            ("Paketi açmadım.", "Paketin içindekileri tek tek kontrol ettim."),
            ("Evde kimse yoktu.", "Eşim evde uyuyordu."),
        ):
            sonuc = nli_katmani.cift_puanla(c1, c2, kalkan_acik=True, puanlayici=sahte)
            self.assertFalse(sonuc["elendi"], f"Gerçek çelişki yanlışlıkla elendi: {c1} | {c2}")
            self.assertEqual(sonuc["sinif"], "celiski")

        # Açık bütünlük belirteci ("tamamını") varsa imzalama da tutarlı olarak elenir
        s_tamam = nli_katmani.cift_puanla(
            "Sözleşmenin tamamını imzalamadım.",
            "Sözleşmenin ilk sayfasını imzaladım.",
            kalkan_acik=True,
            puanlayici=sahte,
        )
        self.assertTrue(s_tamam["elendi"])
        self.assertEqual(s_tamam["sinif"], "tutarli")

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
        # Kural motorunun yakalayamadığı açık dünya anlamsal çifti NLI yakalar
        var, kaynak, hata = degerlendir._tahmin_ayrintili(
            "Hayatımda hiç kırmızı et yemedim.",
            "Dün akşam lokantada iki porsiyon kuzu pirzola yedim.",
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

    def test_boru_hatti_ai_nli_ve_tekillestirme(self):
        metin = (
            "Şüpheli: Dün evdeydim.\n"
            "Şüpheli: Dün evde değildim.\n"
            "Şüpheli: Hayatımda hiç kırmızı et yemedim.\n"
            "Şüpheli: Dün akşam lokantada iki porsiyon kuzu pirzola yedim.\n"
        )

        def sahte_nli(a, b):
            if ("evde" in a and "evde" in b) or ("pirzola" in a + b and "kırmızı et" in a + b):
                return {"contradiction": 0.91, "entailment": 0.04, "neutral": 0.05}
            return {"contradiction": 0.05, "entailment": 0.15, "neutral": 0.80}

        sonuc = boru_hatti.analiz_et(metin, maskele_acik=False, ai_nli=True, ai_cagirici=sahte_nli)
        self.assertIsNone(sonuc["ai_hata"])
        self.assertIsNotNone(sonuc["ai"])
        self.assertEqual(sonuc["ai"]["saglayici"], "nli")
        self.assertTrue(sonuc["ai"]["cevrimdisi"])
        # Evdeydim/evde değildim kural motoru tarafından tekilleştirilir, Zarf çifti yeni NLI bulgusu olarak kalır
        self.assertEqual(sonuc["ai"]["tekillestirilen_sayisi"], 1)
        self.assertEqual(len(sonuc["ai"]["tutarsizliklar"]), 1)
        self.assertEqual(sonuc["ai"]["tutarsizliklar"][0]["kaynak"], "nli_cross_encoder")
        self.assertTrue(any(c.get("ai_teyitli") for c in sonuc["kendi_ici"]))

    def test_cli_ai_nli_bayragi_ve_cakisma_kontrolu(self):
        with tempfile.TemporaryDirectory() as tmp:
            girdi = os.path.join(tmp, "ifade.txt")
            json_out = os.path.join(tmp, "sonuc.json")
            with open(girdi, "w", encoding="utf-8") as f:
                f.write(
                    "Şüpheli: Hayatımda hiç kırmızı et yemedim.\n"
                    "Şüpheli: Dün akşam lokantada iki porsiyon kuzu pirzola yedim.\n"
                )

            sahte_sonuc = {
                "tutarsizliklar": [
                    {
                        "konusmaci": "Şüpheli",
                        "ifade_a": {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Hayatımda hiç kırmızı et yemedim."},
                        "ifade_b": {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam lokantada iki porsiyon kuzu pirzola yedim."},
                        "etiket": "olası tutarsızlık",
                        "guc": "yüksek",
                        "gerekce": "NLI cross-encoder yüksek çelişki skoru (ort=0.92).",
                        "nli_skor": 0.92,
                        "sinif": "celiski",
                        "kaynak": "nli_cross_encoder",
                    }
                ],
                "riskler": [],
                "model": nli_katmani.VARSAYILAN_NLI_MODEL,
                "saglayici": "nli",
                "cevrimdisi": True,
                "parca_sayisi": 1,
            }

            cikti = io.StringIO()
            with mock.patch("nli_katmani.nli_analiz", return_value=sahte_sonuc) as m_nli:
                with redirect_stdout(cikti):
                    calistir.main([girdi, "--ai-nli", "--nli-esik", "0.75", "--nli-min-yon", "0.45", "--json", json_out])
                m_nli.assert_called_once()
                _, kwargs = m_nli.call_args
                self.assertAlmostEqual(kwargs["esik_orta"], 0.75)
                self.assertAlmostEqual(kwargs["min_yon_esik"], 0.45)

            self.assertIn("ÇEVRİMDIŞI NLI CROSS-ENCODER", cikti.getvalue())
            with open(json_out, "r", encoding="utf-8") as f:
                veri = json.load(f)
            self.assertEqual(veri["ai"]["saglayici"], "nli")
            self.assertEqual(len(veri["ai"]["tutarsizliklar"]), 1)

            # --ai-yerel ve --ai-nli birlikte verilirse hata dönmeli
            with self.assertRaises(SystemExit):
                calistir.main([girdi, "--ai-yerel", "--ai-nli"])

            # Aralık dışı --nli-esik / --nli-min-yon model yüklenmeden hata vermeli
            with mock.patch("nli_katmani.nli_analiz") as m_nli_yok:
                for gecersiz in (
                    [girdi, "--ai-nli", "--nli-esik", "1.5"],
                    [girdi, "--ai-nli", "--nli-min-yon", "-0.2"],
                    [girdi, "--ai-nli", "--nli-esik", "nan"],
                ):
                    with self.assertRaises(SystemExit):
                        calistir.main(gecersiz)
                m_nli_yok.assert_not_called()

            # --ai-nli verilmeden --nli-esik verilirse stderr'e uyarı yazılmalı
            hata_cikti = io.StringIO()
            stdout_cikti = io.StringIO()
            with redirect_stdout(stdout_cikti), mock.patch("sys.stderr", hata_cikti):
                calistir.main([girdi, "--nli-esik", "0.65"])
            self.assertIn("--ai-nli", hata_cikti.getvalue())

    def test_nli_esik_aralik_dogrulamasi(self):
        with self.assertRaises(ValueError):
            nli_katmani.cift_puanla("A", "B", esik_orta=1.5, puanlayici=lambda a, b: {})
        with self.assertRaises(ValueError):
            nli_katmani.cift_puanla("A", "B", min_yon_esik=-0.1, puanlayici=lambda a, b: {})
        with self.assertRaises(ValueError):
            nli_katmani.nli_analiz([{"sira": 1, "konusmaci": "A", "cumle": "X"}], esik_orta=2.0)


if __name__ == "__main__":
    unittest.main()
