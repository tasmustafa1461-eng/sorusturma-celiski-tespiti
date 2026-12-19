"""İleri seviye özellikler için birim ve performans testleri:
  1. Satırlar arası zaman mirası (zaman.zaman_mirasi_uygula)
  2. Zincirleme çıkarım / Multi-hop mantık grafı (mantik.zincir_celiskileri_bul)
  3. OCR / Mojibake / ASCII Türkçe normalizasyonu (on_isleme.ocr_ve_ascii_norm)
  4. Karmaşık zamir çözümleme (sorusturma_ek.zamir_coz)
  5. Dünya-bilgisi genişletmeleri (bilgi_tabani.json + mantik.py)
  6. NLI aday seçici (500+ satır performans), kontrollü çapraz konuşmacı ve yeni FP kalkanları
"""
import time
import unittest

import anlamsal
import celiski
import nli_katmani
import on_isleme
import sorusturma_ek
import zaman


class TestZamanMirasi(unittest.TestCase):
    def test_ertesi_sabah_mirasi_ve_celiski_yakalama(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "12 Mart gecesi evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ertesi sabah İzmir'deydim."},
            {"sira": 3, "konusmaci": "Şüpheli", "cumle": "13 Mart sabahı Ankara'daydım."},
        ]
        mirasli, kayitlar = zaman.zaman_mirasi_uygula(kon)
        self.assertEqual(len(kayitlar), 1)
        self.assertIn("13 Mart sabah", mirasli[1]["cumle"])

        bulgular = celiski.celiskileri_bul(kon)
        self.assertEqual(len(bulgular), 1)
        self.assertEqual(bulgular[0]["ifade_a"]["sira"], 2)
        self.assertEqual(bulgular[0]["ifade_b"]["sira"], 3)
        # Kartta orijinal cümle korunmalı
        self.assertEqual(bulgular[0]["ifade_a"]["cumle"], "Ertesi sabah İzmir'deydim.")

    def test_ayni_gece_ve_onceki_gun_mirasi(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "14.03.2026 günü İstanbul'daydım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Aynı gece evden hiç çıkmadım."},
            {"sira": 3, "konusmaci": "Şüpheli", "cumle": "14.03.2026 gece kafedeydim."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        self.assertTrue(any(b["ifade_a"]["sira"] == 2 and b["ifade_b"]["sira"] == 3 for b in bulgular))

    def test_gun_kaydir_takvim_ve_ay_sonu(self):
        self.assertEqual(zaman.gun_kaydir(("takvim", (2026, 3, 31)), 1), ("takvim", (2026, 4, 1)))
        self.assertEqual(zaman.gun_kaydir(("tarih", (3, 12)), -1), ("tarih", (3, 11)))


class TestMultiHopZincir(unittest.TestCase):
    def test_ulasim_zinciri_uc_cumle(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün arabam tamirdeydi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün taksiye binmedim."},
            {"sira": 3, "konusmaci": "Şüpheli", "cumle": "Dün kendi aracımla İzmir'e gittim."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        zincirler = [b for b in bulgular if b["tur"] == "mantik_zincir"]
        self.assertEqual(len(zincirler), 1)
        self.assertEqual(len(zincirler[0]["zincir_ifadeler"]), 3)

    def test_ulasim_zinciri_uzak_yer_uc_hop(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün arabam servisteydi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün otobüse binmedim."},
            {"sira": 3, "konusmaci": "Şüpheli", "cumle": "Dün İzmir'e gittim."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        self.assertTrue(any(b["tur"] == "mantik_zincir" for b in bulgular))

    def test_odeme_kaynagi_zinciri_uc_hop(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "O gün nakit param yoktu."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O gün kart kullanmadım."},
            {"sira": 3, "konusmaci": "Şüpheli", "cumle": "O gün hesabı ödedim."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        self.assertTrue(any(b["tur"] == "mantik_zincir" for b in bulgular))

    def test_tekil_anahtar_erisim_zinciri(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Evin anahtarı sadece Ahmet'teydi."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Ahmet o gece şehir dışındaydı."},
            {"sira": 3, "konusmaci": "Delil (Olay Yeri)", "cumle": "Eve o gece anahtarla girildi."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        self.assertTrue(any(b["tur"] == "mantik_zincir" and len(b["zincir_ifadeler"]) == 3 for b in bulgular))

    def test_gecisli_konum_birliktelik_zinciri(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün bütün gece Kemal ile birlikteydim."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Dün gece Kemal Ankara'daydı."},
            {"sira": 3, "konusmaci": "Şüpheli", "cumle": "Dün gece İstanbul'daydım."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        self.assertTrue(any(b["tur"] == "mantik_zincir" for b in bulgular))

    def test_farkli_gunlerde_zincir_fp_olmaz(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün arabam tamirdeydi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün taksiye binmedim."},
            {"sira": 3, "konusmaci": "Şüpheli", "cumle": "Bugün kendi aracımla İzmir'e gittim."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        self.assertEqual(bulgular, [])


class TestOcrAsciiVeZamir(unittest.TestCase):
    def test_ascii_ve_ocr_norm_celiski_yakalar(self):
        kon = [
            {"sira": 1, "konusmaci": "Supheli", "cumle": "Dun aksam evden hic cikmadim."},
            {"sira": 2, "konusmaci": "Supheli", "cumle": "Dun aksam kafedeyd1m."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        self.assertEqual(len(bulgular), 1)
        # Orijinal metin kartta korunmalı
        self.assertEqual(bulgular[0]["ifade_a"]["cumle"], "Dun aksam evden hic cikmadim.")

    def test_mojibake_onarimi(self):
        bozuk = "ÅžÃ¼pheli dÃ¼n akÅŸam dÄ±ÅŸarÄ± Ã§Ä±kmadÄ±m."
        temiz = on_isleme.ocr_ve_ascii_norm(bozuk)
        self.assertEqual(temiz, "Şüpheli dün akşam dışarı çıkmadım.")

    def test_karmasik_zamir_cogul_sirali_kismi_ve_belirsiz(self):
        # Çoğul
        coz1, _ = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet ve Mehmet geldi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "İkisini de görmedim."},
        ])
        self.assertEqual(coz1[1]["cumle"], "Ahmet'i ve Mehmet'i görmedim.")

        # Sıralı
        coz2, _ = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet ve Mehmet geldi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "İlki eve girdi, diğeri dışarıda kaldı."},
        ])
        self.assertEqual(coz2[1]["cumle"], "Ahmet eve girdi, Mehmet dışarıda kaldı.")

        # Kısmi eleme
        coz3, _ = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet ve Mehmet geldi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ahmet gitti ama onu görmedim."},
        ])
        self.assertEqual(coz3[1]["cumle"], "Ahmet gitti ama Mehmet'i görmedim.")

        # Gerçekten belirsiz: dokunma, işaretle
        coz4, _ = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet ve Mehmet geldi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Onu görmedim."},
        ])
        self.assertEqual(coz4[1]["cumle"], "Onu görmedim.")
        self.assertEqual(coz4[1].get("belirsiz_zamir"), ["Ahmet", "Mehmet"])


class TestDunyaBilgisiVeNli(unittest.TestCase):
    def test_dunya_bilgisi_kumar_ve_kutu(self):
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Hayatımda hiç kumar oynamadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Geçen ay iddaa oynadım."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon1)), 1)

        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Kutuyu hiç açmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Kutunun içindeki saati taktım."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon2)), 1)

        # Farklı nesne -> FP olmamalı
        kon3 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Kutuyu hiç açmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Zarfın içindeki belgeyi aldım."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon3), [])

    def test_yeni_nli_fp_kalkanlari_ironi_mecra_ve_capraz_kisisel(self):
        # İroni/mecaz
        self.assertTrue(anlamsal._deterministik_elensin_mi(
            "Dün yorgunluktan öldüm.", "Dün sağ salim eve döndüm."
        ))
        # Farklı finansal/hukuki mecra
        self.assertTrue(anlamsal._deterministik_elensin_mi(
            "Vergi borcum yok.", "Kredi kartı borcum var."
        ))
        self.assertTrue(anlamsal._deterministik_elensin_mi(
            "Elden ödeme yapmadım.", "Havale ile ödeme yaptım."
        ))
        # Çapraz konuşmacı: iki farklı kişinin kendi kişisel durumu elenmeli
        self.assertTrue(anlamsal._deterministik_elensin_mi(
            "Dün akşam evdeydim.", "Dün akşam okuldaydım.", farkli_konusmaci=True
        ))
        # Çapraz konuşmacı: Tanık gözlemi vs Şüpheli alibi elenmemeli
        self.assertFalse(anlamsal._deterministik_elensin_mi(
            "Dün saat 22:00'de onu bankanın önünde gördüm.",
            "Dün 20:00 ile 23:00 arası evdeydim.",
            farkli_konusmaci=True,
        ))

    def test_buyuk_tutanak_500_satir_aday_secici_hiz_ve_isabet(self):
        konusma = []
        for i in range(1, 501):
            if i == 17:
                konusma.append({"sira": i, "konusmaci": "Şüpheli", "cumle": "Kırmızı ceketli şahsı hiç tanımıyorum."})
            elif i == 412:
                konusma.append({"sira": i, "konusmaci": "Şüpheli", "cumle": "Kırmızı ceketli şahısla dün kafede oturduk."})
            else:
                konusma.append({"sira": i, "konusmaci": "Şüpheli", "cumle": f"Tutanak maddesi {i} kapsamında olağan bilgi verildi."})

        t0 = time.perf_counter()
        adaylar = nli_katmani.aday_ciftleri_sec(konusma, capraz_dahil=False, maks_aday=200)
        sure = time.perf_counter() - t0

        self.assertLessEqual(len(adaylar), 200)
        self.assertLess(sure, 1.0)
        cift_siralar = {(a["sira"], b["sira"]) for a, b, _ in adaylar}
        self.assertIn((17, 412), cift_siralar)

    def test_capraz_nli_delil_ifade_etiketi(self):
        kon = [
            {"sira": 1, "konusmaci": "Delil (Kamera)", "cumle": "Kamera kaydında şüpheli elinde bıçakla görüldü."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Elimde hiçbir zaman bıçak yoktu."},
        ]
        sahte_puan = lambda a, b: {"contradiction": 0.92, "entailment": 0.03, "neutral": 0.05}
        sonuc = nli_katmani.nli_analiz(kon, capraz_dahil=True, puanlayici=sahte_puan)
        self.assertEqual(len(sonuc["tutarsizliklar"]), 1)
        self.assertEqual(sonuc["tutarsizliklar"][0]["etiket"], "delil-ifade çelişkisi")


class TestArayuzRaporPdfVeMorfoloji(unittest.TestCase):
    def _minimal_pdf(self, satirlar, sikistir=True):
        import zlib
        icerik_satir = [b"BT /F1 12 Tf 72 720 Td"]
        for s in satirlar:
            hex_veri = (b"\xfe\xff" + s.encode("utf-16-be")).hex().encode("ascii")
            icerik_satir.append(b"<" + hex_veri + b"> Tj 0 -18 Td")
        icerik_satir.append(b"ET")
        akis = b"\n".join(icerik_satir)
        if sikistir:
            akis = zlib.compress(akis)
            filtre = b"/Filter /FlateDecode "
        else:
            filtre = b""
        return (
            b"%PDF-1.4\n"
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
            b"3 0 obj << /Type /Page /Parent 2 0 R /Contents 4 0 R >> endobj\n"
            b"4 0 obj << " + filtre + f"/Length {len(akis)} >>\nstream\n".encode("ascii")
            + akis
            + b"\nendstream\nendobj\n%%EOF"
        )

    def test_pdf_metin_oku_flatedecode_ve_turkce(self):
        pdf_bytes = self._minimal_pdf([
            "Kamera Kaydı: Dün saat 22:15'te şüpheli banka önünde görüldü.",
            "Şüpheli: Dün saat 22:15'te evdeydim.",
        ], sikistir=True)
        metin = on_isleme.pdf_metin_oku(pdf_bytes)
        self.assertIn("Kamera Kaydı", metin)
        self.assertIn("banka önünde görüldü", metin)
        self.assertIn("Şüpheli", metin)

    def test_pdf_taranmis_bos_uyari(self):
        bos_pdf = b"%PDF-1.4\n1 0 obj << /Length 0 >>\nstream\n\nendstream\nendobj\n%%EOF"
        with self.assertRaises(ValueError) as ctx:
            on_isleme.pdf_metin_oku(bos_pdf)
        self.assertIn("taranmış görüntü", str(ctx.exception))

    def test_coklu_dosya_pdf_ve_txt_capraz_karsilastirma(self):
        import tempfile, os
        import boru_hatti
        pdf_bytes = self._minimal_pdf([
            "Dün saat 22:15'te şüpheli bankada görüldü."
        ], sikistir=True)
        with tempfile.TemporaryDirectory() as td:
            p_pdf = os.path.join(td, "Kamera.pdf")
            p_txt = os.path.join(td, "Şüpheli.txt")
            with open(p_pdf, "wb") as f:
                f.write(pdf_bytes)
            with open(p_txt, "w", encoding="utf-8") as f:
                f.write("Dün saat 22:15'te evdeydim, hiç çıkmadım.")
            sonuc = boru_hatti.dosyalari_analiz_et([p_pdf, p_txt], maskele_acik=False)
            self.assertGreaterEqual(len(sonuc["delil_ifade"]), 1)
            kaynaklar = {c.get("kaynak_dosya") for c in sonuc["cumleler"]}
            self.assertEqual(kaynaklar, {"Kamera.pdf", "Şüpheli.txt"})

    def test_boru_hatti_ve_html_rapor_zincir_belirsiz_zamir_ocr(self):
        import boru_hatti, rapor_html
        metin = (
            "Şüpheli: Dün arabam tamirdeydi.\n"
            "Şüpheli: Dün taksiye de otobüse de binmedim.\n"
            "Şüpheli: Dün havalimanına gittim.\n"
            "Tanık: Ahmet ve Mehmet geldi.\n"
            "Tanık: Onu tanımıyorum.\n"
            "Tanık: Dun aksam cikmadim.\n"
        )
        sonuc = boru_hatti.analiz_et(metin, maskele_acik=False)
        self.assertTrue(any(c.get("tur") == "mantik_zincir" for c in sonuc["kendi_ici"]))
        self.assertEqual(len(sonuc["belirsiz_zamirler"]), 1)
        self.assertEqual(sonuc["belirsiz_zamirler"][0]["adaylar"], ["Ahmet", "Mehmet"])
        self.assertGreaterEqual(len(sonuc["ocr_duzeltmeleri"]), 1)

        html_out = rapor_html.html_rapor_olustur(sonuc)
        self.assertIn("ZİNCİR (3 İFADE)", html_out)
        self.assertIn("Belirsiz Zamir Uyarıları", html_out)
        self.assertIn("OCR / ASCII Türkçe Normalizasyon Bilgisi", html_out)

    def test_morfoloji_ettirgen_farki(self):
        import morfoloji
        ett, kok = morfoloji.ettirgen_mi("yıkat")
        self.assertTrue(ett)
        self.assertEqual(kok, "yık")
        self.assertTrue(morfoloji.ettirgen_etken_farkli_mi("yık", "yıkat"))
        self.assertTrue(morfoloji.ettirgen_etken_farkli_mi("yap", "yaptır"))
        self.assertFalse(morfoloji.ettirgen_etken_farkli_mi("git", "git"))

    def test_yeni_genel_kurallar_dil_ucretsiz_yalnizlik_cihaz(self):
        import celiski
        vaka1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Almanca tek kelime bile bilmem."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Müşteriyle bir saat Almanca sözleşme konuştum."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(vaka1)), 1)

        vaka2 = [
            {"sira": 1, "konusmaci": "Arayan", "cumle": "Bu işlem tamamen ücretsizdir."},
            {"sira": 2, "konusmaci": "Arayan", "cumle": "İşlem için sigorta ücreti yatırmanız gerekiyor."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(vaka2)), 1)

        vaka3 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Hiçbir banka hesabım yok."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün maaş hesabımdan arkadaşıma havale yaptım."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(vaka3)), 1)


class TestCanliTestRegresyon(unittest.TestCase):
    """Canlı stres testlerinde tespit edilip giderilen FP/FN vakalarının kalıcı regresyon testleri."""

    def test_silah_sesi_fp_yok_ve_coklu_silah_yakalanir(self):
        import boru_hatti
        fp = boru_hatti.analiz_et("Şüpheli: Silah sesini duydum ama silah görmedim.", maskele_acik=False)
        self.assertEqual(fp["kendi_ici"], [])

        tp = boru_hatti.analiz_et(
            "Şüpheli: Olay sırasında üzerimde kesinlikle bıçak veya herhangi bir silah yoktu.\n"
            "Şüpheli: Tartışma büyüyünce belimdeki bıçağı çıkarıp salladım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(tp["kendi_ici"]), 1)

    def test_ucuncu_sahis_yurt_disi_ve_unvan_yer_fp_yok(self):
        import boru_hatti
        sonuc = boru_hatti.analiz_et(
            "Şüpheli: Ertesi sabah saat 08:00'de işe gittim.\n"
            "Şüpheli: Kasanın tek anahtarı müdür Kemal Bey'deydi.\n"
            "Şüpheli: Kemal Bey o gün yurt dışındaydı.",
            maskele_acik=False,
        )
        self.assertEqual(sonuc["kendi_ici"], [])

    def test_yan_cumle_tutar_ve_geri_odeme_fp_yok(self):
        import boru_hatti
        fp = boru_hatti.analiz_et(
            "Şüpheli: Marketten 200 TL'lik gıda aldım, benzinliğe 1500 TL ödedim.\n"
            "Şüpheli: O gün bana 500 TL borç verdi, ertesi hafta 500 TL geri ödedim.",
            maskele_acik=False,
        )
        self.assertEqual(fp["kendi_ici"], [])

        tp = boru_hatti.analiz_et(
            "Şüpheli: Mağdurun çantasından 500 TL aldım.\n"
            "Şüpheli: Çantadan 5000 TL para çıkardım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(tp["kendi_ici"]), 1)

    def test_saat_itibaren_gece_sabah_aralik_ve_ayin_gunu(self):
        import boru_hatti
        import zaman
        zb = zaman.zaman_bul("Dün akşam saat 20:00'de uyudum ve sabaha kadar hiç uyanmadım.")
        self.assertEqual(zb["aralik"], (20.0, 6.0))

        s_uyku = boru_hatti.analiz_et(
            "Şüpheli: Dün akşam saat 20:00'de uyudum ve sabaha kadar hiç uyanmadım.\n"
            "Şüpheli: Dün gece saat 01:30'da arkadaşımla telefonda yarım saat konuştum.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s_uyku["kendi_ici"]), 1)

        s_delil = boru_hatti.analiz_et(
            "Şüpheli: 12.05.2025 günü akşam saat 20:00'den itibaren evdeydim, hiç dışarı çıkmadım.\n"
            "Delil (PTS/Kamera): 12.05.2025 saat 21:45'te şüphelinin aracı iş yeri önünde tespit edildi.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s_delil["delil_ifade"]), 1)

        s_gun = boru_hatti.analiz_et(
            "Şüpheli: Ayın 3. günü ofiste çalıştım.\n"
            "Şüpheli: 15.06.2025 günü hiç dışarı çıkmadım, bütün gün evdeydim.",
            maskele_acik=False,
        )
        self.assertEqual(s_gun["kendi_ici"], [])

    def test_deyimsel_eylem_ocr_tani_ve_yalin_cogul_zamir(self):
        import boru_hatti
        s1 = boru_hatti.analiz_et(
            "Şüpheli: Sözleşmeyi kesinlikle imzalamadım.\n"
            "Şüpheli: Noterde sözleşmeye imza attım.\n"
            "Şüpheli: Parayı hiç kimseye göndermedim.\n"
            "Şüpheli: Kuzenimin hesabına 10.000 TL havale yaptım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s1["kendi_ici"]), 2)

        s2 = boru_hatti.analiz_et(
            "Supheli: Ahmet i hic tanimiyorum, omrumde gormedim.\n"
            "Supheli: Ahmet ile gecen hafta kafede bulusup konustuk.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s2["kendi_ici"]), 1)

        s3 = boru_hatti.analiz_et(
            "Şüpheli: Ali ve Veli olay yerine geldi. İkisi de depoya girmedi.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s3["zamir_cozumleri"]), 1)
        self.assertIn("Ali ve Veli", s3["zamir_cozumleri"][0]["cozulmus"])

    def test_risk_masum_bloke_uyap_ve_musait_iban_fp_yok(self):
        import risk
        for cumle in (
            "Hiç nakit param yoktu, kartım da bloke olmuştu.",
            "İcra dosyanızla ilgili bilgiyi e-Devlet veya UYAP Vatandaş Portalı üzerinden kontrol edebilirsiniz.",
            "IBAN numaramı attım, akşam yemeğinin kendi payını müsait olunca gönderirsin.",
        ):
            puan, _ = risk.cumleyi_tara(cumle)
            self.assertEqual(puan, 0, f"Yanlış risk alarmı: {cumle}")

    def test_aksesuar_suc_aleti_plaka_sedan_ve_gece_yarisi_sonrasi(self):
        import boru_hatti
        # 1) Kuyumcu + kapüşon + levye + demir kesici (duyum)
        s1 = boru_hatti.analiz_et(
            "# Tarih: 2026-12-19\n"
            "Kamera Kaydı: Dün saat 03:40'ta kuyumcu önünde kapüşonlu 2 kişi beyaz kamyonet ile görüntülendi.\n"
            "Kriminal Rapor: Olay yerinde levye vardı.\n"
            "Görgü Tanığı: Duyduğuma göre elinde demir kesici vardı.\n"
            "Şüpheli: Dün 01:00 ile 05:00 arası ikametimdeydim, ikametimden çıkmadım.\n"
            "Tek başımaydım, kapüşon takmadım ve yanımda levye yoktu.\n"
            "Herhangi bir suretle demir kesici yoktu.",
            maskele_acik=True,
        )
        gerekceler_1 = " ".join(c["gerekce"] for c in s1["delil_ifade"] + s1["tanik_supheli"])
        self.assertIn("kuyumcu", gerekceler_1)
        self.assertIn("kapüşon", gerekceler_1)
        self.assertIn("levye", gerekceler_1)
        self.assertIn("demir kesici", gerekceler_1)

        # 2) Sedan==araba FP yok, 23:57 vs 21:00-23:45 FP yok, plaka + gece yarısından sonra + çakı/kesici alet TP
        s2 = boru_hatti.analiz_et(
            "Tarih: 2026-12-19\n"
            "Kamera Kaydı: Dün saat 23:57'de döviz bürosu önünde bere takan 2 kişi koyu lacivert sedan ile görüntülendi.\n"
            "PTS Kaydı: Bugün saat 00:02'de 34 MNP 812 plakalı koyu lacivert sedan tünel çıkışından geçti.\n"
            "Kriminal Rapor: Olay yerinde kırık kelepçe ve bir adet çakı vardı.\n"
            "Görgü Tanığı: Yüzü örtülüydü, en az 3 kişiydiler ve 34 MNP 821 plakalı siyah otomobille uzaklaştılar.\n"
            "Şüpheli: Dün 21:00 ile 23:45 arası ikametimdeydim, gece yarısından sonra ise kesinlikle dışarı çıkmadım.\n"
            "Eşim hariç kimseyle değildim, başımda şapka yoktu ve üzerimde herhangi bir kesici alet bulunmuyordu.",
            maskele_acik=True,
        )
        delil_g = [c["gerekce"] for c in s2["delil_ifade"]]
        self.assertFalse(any("araç türü" in g for g in delil_g))
        self.assertFalse(any("döviz" in g for g in delil_g))
        self.assertTrue(any("araç plakası" in g for g in delil_g))
        self.assertTrue(any("tünel" in g for g in delil_g))
        self.assertTrue(any("çakı" in g for g in delil_g))

    def test_tur2_mojibake_konusmaci_sifatli_kisi_sayisi_ve_gecisli_konum(self):
        import boru_hatti
        # 1) Mojibake konuşmacı adı onarımı + delil-alibi
        s_moj = boru_hatti.analiz_et(
            "ÅžÃ¼pheli: DÃ¼n akÅŸam saat 22.00'den itibaren evdeyd1m, hic disari cikmadim.\n"
            "Kamera KaydÄ±: DÃ¼n saat 22.45'te ÅŸÃ¼pheli market Ã¶nÃ¼nde gÃ¶rÃ¼ldÃ¼.\n",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s_moj["delil_ifade"]), 1)

        # 2) Araya sıfat giren kişi sayısı ("2 maskeli kişi" vs "4 kişi")
        s_cap = boru_hatti.analiz_et(
            "Görgü Tanığı 1: Dün akşam saat 21:00'de 2 maskeli kişi gördüm.\n"
            "Görgü Tanığı 2: Dün akşam saat 21:00'de 4 kişi gördüm.\n",
            maskele_acik=False,
        )
        self.assertTrue(any("kişi sayısı" in c["gerekce"] for c in s_cap["capraz"]))

        # 3) Büyük harfle başlayan 3-hop geçişli konum + fırından sıcak ekmek FP yok
        s_3h = boru_hatti.analiz_et(
            "Şüpheli: Bütün gece Cem ile birlikteydim.\n"
            "Şüpheli: Cem o gece Ankara'daydı.\n"
            "Şüpheli: Ben o gece İzmir'deydim.\n",
            maskele_acik=False,
        )
        self.assertTrue(any(c["tur"] == "mantik_zincir" for c in s_3h["kendi_ici"]))

        s_firin = boru_hatti.analiz_et(
            "Şüpheli: Mahallede bütün gün elektrikler kesikti.\n"
            "Şüpheli: Fırından sıcak ekmek aldım.\n",
            maskele_acik=False,
        )
        self.assertEqual(s_firin["kendi_ici"], [])

    def test_soru_cevap_zamir_deyimsel_gorme_selektor_ve_galeri(self):
        import boru_hatti
        # 1) Soru->cevap zamir, fark ettim / görme şansım yoktu, selektör <-> arabam servisteydi
        s6 = boru_hatti.analiz_et(
            "Tanık: Dün akşamüstü Selin'i otoparkın çıkışında fark ettim.\n"
            "Tanık: Selin'i görünce farlarla selektör yaptım.\n"
            "Memur: Peki Selin ile konuştunuz mu?\n"
            "Tanık: Yüz yüze bir kelime bile etmedim, zaten o gün onu görme şansım yoktu.\n"
            "Tanık: Aslında dün akşamüstü arabam servisteydi, otobüsle döndüm.\n"
            "Tanık: Bugün ise Selin'le ne görüştüm ne de haberleştim.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s6["zamir_cozumleri"]), 1)
        self.assertGreaterEqual(len(s6["kendi_ici"]), 2)

        # 2) Sanat galerisi, mont, yanında bir kişi daha, cam kesici, duyum sprey
        s8 = boru_hatti.analiz_et(
            "# Tarih: 2026-12-19\n"
            "Kamera Kaydı: Evvelsi gün saat 18:10'da sanat galerisi önünde siyah montlu 1 kişi beyaz panelvan yanında görüntülendi.\n"
            "Kriminal Rapor: Sergi salonunda parmak izi tespit edilen cam kesme elması vardı.\n"
            "Görgü Tanığı: 17 Aralık akşamı şahsı galerinin hemen karşısında müşahade ettim.\n"
            "Koyu renk kabanlıydı, yanında bir kişi daha bekliyordu ve gümüş renkli minibüse binip gittiler.\n"
            "Bana anlatıldığı kadarıyla çantasında yangın söndürücü sprey taşıyormuş.\n"
            "Şüpheli: İki gün önce 17:30 ile 19:00 arası spor salonundaydım, galeriye hiç uğramadım.\n"
            "Yalnızdım, mont giymedim ve cam kesici alet taşımam söz konusu değildir.\n"
            "Çantamda ne sprey ne de zararlı bir madde vardı.",
            maskele_acik=True,
        )
        g8 = " ".join(c["gerekce"] for c in s8["delil_ifade"] + s8["tanik_supheli"])
        self.assertIn("galeri", g8)
        self.assertIn("mont", g8)
        self.assertIn("cam kesici", g8)
        self.assertIn("sprey", g8)
        self.assertIn("duyum", g8)


if __name__ == "__main__":
    unittest.main()
