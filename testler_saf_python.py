"""Saf Python çelişki motoru (Adım 1–4) birim testleri — internetsiz, yapay zekâsız."""
import unittest

import celiski
import morfoloji
import zaman


def _konusma(*cumleler):
    return [{"sira": i + 1, "konusmaci": "Tanık", "cumle": c} for i, c in enumerate(cumleler)]


class TestAdim1GenisZaman(unittest.TestCase):
    def test_genis_zaman_olumsuz_cozumle(self):
        m = morfoloji.cozumle("içmem")
        self.assertIsNotNone(m)
        self.assertEqual((m["anahtar"], m["olumlu"], m["zaman"], m["kisi"]), ("iç", False, "geniş", "1t"))

    def test_mis_tek_basina_cozumle(self):
        m = morfoloji.cozumle("görmemişim")
        self.assertIsNotNone(m)
        self.assertEqual((m["anahtar"], m["olumlu"], m["zaman"], m["kisi"]), ("gör", False, "geçmiş", "1t"))

    def test_hic_icmem_vs_dun_ictim(self):
        c = celiski.celiskileri_bul(_konusma("Hiç sigara içmem.", "Dün iki sigara içtim."))
        self.assertEqual(len(c), 1)

    def test_mutlak_inkar_olmadan_yanlis_alarm_yok(self):
        c = celiski.celiskileri_bul(_konusma("Normalde kahve içmem.", "Dün bir fincan kahve içtim."))
        self.assertEqual(len(c), 0)

    def test_daha_once_gormemistim_vs_gecen_yil(self):
        c = celiski.celiskileri_bul(_konusma(
            "Ali'yi daha önce hiç görmemiştim.",
            "Ali'yi geçen yıl bir düğünde görmüştüm.",
        ))
        self.assertEqual(len(c), 1)


class TestAdim2MekanVeEszamanlilik(unittest.TestCase):
    def test_disaridaydim_vs_hic_cikmadim(self):
        c = celiski.celiskileri_bul(_konusma("Dün dışarıdaydım.", "Dün hiç çıkmadım."))
        self.assertEqual(len(c), 1)

    def test_butun_gun_evdeydim_vs_markete_gittim(self):
        c = celiski.celiskileri_bul(_konusma("Bütün gün evdeydim.", "Öğlen markete gittim."))
        self.assertEqual(len(c), 1)

    def test_eszamanli_okul_ve_kafe(self):
        c = celiski.celiskileri_bul(_konusma("Dün okula gittim.", "Bu esnada internet kafede kola içiyordum."))
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["tur"], "yer")

    def test_farkli_saatlerde_iki_yer_yanlis_alarm_yok(self):
        self.assertEqual(zaman.zaman_bul("Sabah dokuzda bankadaydım.")["saat"], 9.0)
        self.assertEqual(zaman.zaman_bul("Sabah onda markette bulundum.")["saat"], 10.0)
        c = celiski.celiskileri_bul(_konusma("Sabah dokuzda bankadaydım.", "Sabah onda markette bulundum."))
        self.assertEqual(len(c), 0)


class TestAdim3EsAnlamVeKategori(unittest.TestCase):
    def test_gorusmedim_vs_bulustum(self):
        c = celiski.celiskileri_bul(_konusma("Dün akşam kimseyle görüşmedim.", "Dün akşam Ali'yle buluştum."))
        self.assertEqual(len(c), 1)

    def test_alkol_kullanmam_vs_bira_icmistim(self):
        c = celiski.celiskileri_bul(_konusma("Hiç alkol kullanmam.", "O akşam iki bira içmiştim."))
        self.assertEqual(len(c), 1)

    def test_araba_kullanmayi_bilmem_vs_surdum(self):
        c = celiski.celiskileri_bul(_konusma("Hiç araba kullanmayı bilmem.", "Eve arabayı ben sürdüm."))
        self.assertEqual(len(c), 1)

    def test_kola_vs_gazoz_ve_araba_vs_otobus(self):
        c1 = celiski.celiskileri_bul(_konusma(
            "Bu esnada internet kafede kola içiyordum.",
            "İnternet kafede gazoz içiyordum.",
        ))
        self.assertEqual(len(c1), 1)
        c2 = celiski.celiskileri_bul(_konusma(
            "Dün bankaya arabayla gittim.",
            "Dün bankaya otobüsle gittim.",
        ))
        self.assertEqual(len(c2), 1)


class TestAdim4DurumVarlikKimlik(unittest.TestCase):
    def test_hesap_guvende_vs_tehlikede(self):
        c = celiski.celiskileri_bul(_konusma("Hesabım güvende.", "Hesabım tehlikede."))
        self.assertEqual(len(c), 1)

    def test_arabam_yoktu_vs_arabamla_dondum(self):
        c = celiski.celiskileri_bul(_konusma("Arabam yoktu.", "Arabamla eve döndüm."))
        self.assertEqual(len(c), 1)

    def test_polis_vs_banka_gorevlisi(self):
        c = celiski.celiskileri_bul(_konusma("Ben polis memuruyum.", "Ben banka görevlisiyim."))
        self.assertEqual(len(c), 1)

    def test_tanimiyorum_vs_arkadasim_ve_kardesim_vs_akraba_yok(self):
        c1 = celiski.celiskileri_bul(_konusma("Ali'yi tanımıyorum.", "Ali benim eski iş arkadaşım."))
        self.assertEqual(len(c1), 1)
        c2 = celiski.celiskileri_bul(_konusma("Ali benim kardeşim.", "Ali'yle akrabalığım yok."))
        self.assertEqual(len(c2), 1)


class TestAdim5SembolikMantikVeGelecekPlan(unittest.TestCase):
    def test_47_derece_kurak_ve_kayak(self):
        c = celiski.celiskileri_bul(_konusma(
            "Dışarısı 47 derece bir haftadır kurak ama kayak yapmaya gideceğim."
        ))
        self.assertTrue(any(x["tur"] == "mantik" for x in c))

    def test_gun_boyu_havuz_ve_kahve_plani(self):
        c = celiski.celiskileri_bul(_konusma(
            "Yarın arkadaşlarla kahve içmeye gideceğim.",
            "Gün boyu havuzda olacağım.",
        ))
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["tur"], "yer")

    def test_elektrik_kesik_ve_firin(self):
        c = celiski.celiskileri_bul(_konusma(
            "Dün bütün akşam elektrikler kesikti.",
            "Dün akşam fırında börek pişirdim.",
        ))
        self.assertTrue(any(x["tur"] == "mantik" for x in c))

    def test_elektrik_kesik_olumsuz_eylem_yanlis_alarm_yok(self):
        c = celiski.celiskileri_bul(_konusma(
            "Elektrikler kesikti, bu yüzden televizyon izleyemedim.",
        ))
        self.assertEqual(len(c), 0)

    def test_farkli_gunlerde_elektrik_kesintisi_yanlis_alarm_yok(self):
        c = celiski.celiskileri_bul(_konusma(
            "Dün elektrikler kesikti.",
            "Bugün televizyon izledim.",
        ))
        self.assertEqual(len(c), 0)


if __name__ == "__main__":
    unittest.main()
