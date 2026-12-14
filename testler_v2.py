"""v2.0 birim ve entegrasyon testleri.

Kapsam:
  1. kart_kimligi: aynı cümle çiftinden farklı gerekçeyle çıkan kartların benzersiz kart_id alması
  2. morfoloji: -malı/-meli gereklilik kipi (olumlu/olumsuz) ve ad koruması
  3. bilgi_tabani + mantik: yeni polis soruşturması kuralları (ehliyet, uyku, kırık kol, gözlük, kamera)
  4. anlam_kurallari: erken çıkış, direksiyon/sürücü, kurum aidiyeti, aciliyet, güvenlik-aksiyon, bilgi/şifre/kod talebi
  5. zamir_coz: 2 cümlelik zamir hafızası ve çoklu isimde belirsizlik sıfırlama
  6. on_isleme.docx_metin_oku: w:br ve w:tab ayrımı
  7. boru_hatti & calistir.py: --kisi, --html, --json bayrakları
  8. arayuz.py: ThreadingHTTPServer, /api/saglik, otomatik boş port seçimi, kişi adı maskeleme entegrasyonu
"""
import io
import json
import os
import tempfile
import threading
import unittest
import urllib.request
import zipfile

import arayuz
import boru_hatti
import calistir
import celiski
import morfoloji
import on_isleme
import sorusturma_ek


class TestV20Yenilikler(unittest.TestCase):

    def test_kart_kimligi_ayni_cumle_farkli_gerekce_cakismaz(self):
        kayit_a = {
            "konusmaci": "Tanık ↔ Şüpheli",
            "tur": "tanik_supheli_eskal",
            "gerekce": "araç rengi çelişkisi: mavi ve siyah",
            "ifade_a": {"sira": 1, "cumle": "Mavi araba ile kaçtı."},
            "ifade_b": {"sira": 2, "cumle": "Siyah motorla gittim."},
        }
        kayit_b = {
            "konusmaci": "Tanık ↔ Şüpheli",
            "tur": "tanik_supheli_eskal",
            "gerekce": "araç türü çelişkisi: araba ve motor",
            "ifade_a": {"sira": 1, "cumle": "Mavi araba ile kaçtı."},
            "ifade_b": {"sira": 2, "cumle": "Siyah motorla gittim."},
        }
        id_a = sorusturma_ek.kart_kimligi("tanik_supheli", kayit_a)
        id_b = sorusturma_ek.kart_kimligi("tanik_supheli", kayit_b)
        self.assertNotEqual(id_a, id_b)

    def test_morfoloji_gereklilik_kipi(self):
        r1 = morfoloji.cozumle("gitmeliyim")
        self.assertIsNotNone(r1)
        self.assertEqual((r1["anahtar"], r1["olumlu"], r1["zaman"], r1["kisi"]), ("git", True, "gereklilik", "1t"))

        r2 = morfoloji.cozumle("gitmemeliyim")
        self.assertIsNotNone(r2)
        self.assertEqual((r2["anahtar"], r2["olumlu"], r2["zaman"], r2["kisi"]), ("git", False, "gereklilik", "1t"))

        r3 = morfoloji.cozumle("yapmalısınız")
        self.assertIsNotNone(r3)
        self.assertEqual((r3["anahtar"], r3["olumlu"], r3["zaman"], r3["kisi"]), ("yap", True, "gereklilik", "2ç"))

        # Ad koruması
        self.assertIsNone(morfoloji.cozumle("elmalı"))
        self.assertIsNone(morfoloji.cozumle("yamalı"))

    def test_bilgi_tabani_yeni_sorusturma_kurallari(self):
        senaryolar = [
            ("Ehliyetim yok, araba kullanmayı bilmiyorum.", "Dün akşam arabayı sürdüm."),
            ("O saatte derin uykudaydım.", "O saatte telefonla konuştum."),
            ("Sol kolum alçıda.", "Kapıda ona yumruk attım."),
            ("Gözlüğüm yoktu, gözlüksüz göremiyorum.", "Uzaktan yüzünü net gördüm."),
            ("Olay yerindeki kamera bozuk.", "Şüpheli kamera görüntüsünde var."),
        ]
        for c1, c2 in senaryolar:
            konusma = [
                {"sira": 1, "konusmaci": "Şüpheli", "cumle": c1},
                {"sira": 2, "konusmaci": "Şüpheli", "cumle": c2},
            ]
            bulgular = celiski.celiskileri_bul(konusma)
            self.assertTrue(any(b["tur"] == "mantik" for b in bulgular), f"Kaçırıldı: {c1} <-> {c2}")

    def test_anlam_kurallari_yakalama(self):
        ciftler = [
            ("İşten erken çıktım.", "Mesai bitene kadar işteydim."),
            ("Arabayı ben kullanıyordum.", "Direksiyonda Ali vardı."),
            ("Ben bankadan arıyorum.", "Bankayla bir ilgim yok, aracı firmadanım."),
            ("Sizden hiçbir bilgi istemiyoruz.", "Kart numaranızı söyler misiniz?"),
            ("Şifrenizi asla sormayız.", "Şifrenizi doğrulamamız gerekiyor, söyler misiniz?"),
            ("Paranız tamamen güvende.", "Paranızı hemen başka hesaba aktarmanız lazım."),
            ("Bugün içinde işlem yapmalısınız.", "Acelesi yok, ne zaman isterseniz."),
            ("Kodu bana söylemeyin.", "Gelen kodu bana okur musunuz?"),
        ]
        for c1, c2 in ciftler:
            konusma = [
                {"sira": 1, "konusmaci": "A", "cumle": c1},
                {"sira": 2, "konusmaci": "A", "cumle": c2},
            ]
            bulgular = celiski.celiskileri_bul(konusma)
            self.assertTrue(len(bulgular) >= 1, f"Kaçırıldı: {c1} <-> {c2}")

    def test_zamir_cozumleme_iki_cumle_hafiza(self):
        konusma = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Dün akşam Kemal parkta bekliyordu."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Hava oldukça soğuktu."},
            {"sira": 3, "konusmaci": "Tanık", "cumle": "Onu saat 22:00'de bankada gördüm."},
        ]
        cozulmus, cozumler = sorusturma_ek.zamir_coz(konusma)
        self.assertEqual(len(cozumler), 1)
        self.assertIn("Kemal", cozulmus[2]["cumle"])

    def test_docx_br_ve_tab_destegi(self):
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p>'
            '<w:r><w:t>Şüpheli:</w:t><w:tab/><w:t>Evdeydim.</w:t><w:br/><w:t>Hiç dışarı çıkmadım.</w:t></w:r>'
            '</w:p></w:body></w:document>'
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("word/document.xml", xml.encode("utf-8"))
        metin = on_isleme.docx_metin_oku(buf.getvalue())
        self.assertIn("Şüpheli: Evdeydim.", metin)
        self.assertIn("\nHiç dışarı çıkmadım.", metin)

    def test_cli_html_json_ve_kisi_maskeleme(self):
        with tempfile.TemporaryDirectory() as tmp:
            girdi = os.path.join(tmp, "ifade.txt")
            html_out = os.path.join(tmp, "rapor.html")
            json_out = os.path.join(tmp, "sonuc.json")
            with open(girdi, "w", encoding="utf-8") as f:
                f.write("Şüpheli: Dün Ahmet ile evdeydim.\nŞüpheli: Dün evde değildim.\n")
            calistir.main([girdi, "--kisi", "Ahmet", "--html", html_out, "--json", json_out])
            self.assertTrue(os.path.isfile(html_out))
            self.assertTrue(os.path.isfile(json_out))
            with open(json_out, "r", encoding="utf-8") as f:
                veri = json.load(f)
            self.assertEqual(veri["surum"], "2.0")
            self.assertEqual(veri["maske_sayac"].get("KİŞİ"), 1)
            self.assertGreaterEqual(len(veri["kendi_ici"]), 1)
            with open(html_out, "r", encoding="utf-8") as f:
                html_icerik = f.read()
            self.assertIn("[KİŞİ]", html_icerik)
            self.assertNotIn("Ahmet", html_icerik)

    def test_arayuz_saglik_port_fallback_ve_kisi_maskeleme(self):
        sunucu1, port1 = arayuz.sunucu_olustur(port=0, deneme=1)
        # Dolu port durumunda bir sonraki boş portu seçmeli
        dolu_port = sunucu1.server_address[1]
        sunucu2, port2 = arayuz.sunucu_olustur(port=dolu_port, deneme=5)
        try:
            self.assertNotEqual(port2, dolu_port)
            t = threading.Thread(target=sunucu2.serve_forever, daemon=True)
            t.start()
            base = f"http://127.0.0.1:{port2}"
            with urllib.request.urlopen(base + "/api/saglik") as r:
                saglik = json.loads(r.read().decode("utf-8"))
                self.assertEqual(saglik["durum"], "ok")
                self.assertEqual(saglik["surum"], boru_hatti.SURUM)

            req = urllib.request.Request(
                base + "/api/analiz",
                data=json.dumps({
                    "metin": "Şüpheli: Dün Mehmet ile bankaya gittim.\nŞüpheli: Dün hiç dışarı çıkmadım.",
                    "maskele": True,
                    "kisi_adlari": "Mehmet",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req) as r:
                sonuc = json.loads(r.read().decode("utf-8"))
                self.assertEqual(sonuc["maske_sayac"].get("KİŞİ"), 1)
                self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)
        finally:
            sunucu2.shutdown()
            sunucu2.server_close()
            sunucu1.server_close()


class TestV20HataGidermeRegresyon(unittest.TestCase):
    """v2.0 doğrulama testlerinde yakalanan 9 kritik ve orta öncelikli hatanın regresyon testleri."""

    def test_web_ve_cli_cok_satirli_tutanakta_ayni_sonuc(self):
        metin = (
            "Şüpheli: Dün akşam evdeydim.\n"
            "Hiç dışarı çıkmadım.\n"
            "Yanımda bıçak yoktu.\n"
            "Şüpheli: Dün akşam bankaya gittim.\n"
            "Yanımda bıçak vardı.\n"
        )
        web_sonuc = boru_hatti.analiz_et(metin, maskele_acik=False)
        with tempfile.TemporaryDirectory() as tmp:
            yol = os.path.join(tmp, "tutanak.txt")
            with open(yol, "w", encoding="utf-8") as f:
                f.write(metin)
            cli_sonuc = boru_hatti.dosyalari_analiz_et([yol], maskele_acik=False)

        self.assertEqual(web_sonuc["cumle_sayisi"], 5)
        self.assertEqual(cli_sonuc["cumle_sayisi"], web_sonuc["cumle_sayisi"])
        self.assertEqual(len(cli_sonuc["kendi_ici"]), len(web_sonuc["kendi_ici"]))
        self.assertGreaterEqual(len(cli_sonuc["kendi_ici"]), 2)
        self.assertEqual(cli_sonuc["atlanan"], [])

    def test_bozuk_docx_ve_udf_value_error_firlatir_system_exit_degil(self):
        with tempfile.TemporaryDirectory() as tmp:
            bozuk_docx = os.path.join(tmp, "bozuk.docx")
            bozuk_udf = os.path.join(tmp, "bozuk.udf")
            with open(bozuk_docx, "wb") as f:
                f.write(b"bu gecerli bir zip degil")
            with open(bozuk_udf, "wb") as f:
                f.write(b"bu da gecerli bir udf degil")
            with self.assertRaises(ValueError):
                boru_hatti.dosyalari_analiz_et([bozuk_docx])
            with self.assertRaises(ValueError):
                boru_hatti.dosyalari_analiz_et([bozuk_udf])

    def test_baslat_bat_python_yedegi_iceriyor(self):
        bat_yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Baslat.bat")
        with open(bat_yol, "r", encoding="utf-8") as f:
            icerik = f.read()
        self.assertIn("py -3 --version", icerik)
        self.assertIn("python --version", icerik)
        self.assertIn("PY_CMD=python", icerik)

    def test_kisi_maskeleme_ile_direksiyon_kurali_ve_zamir_cozumleme(self):
        metin = (
            "Şüpheli: Arabayı ben kullanıyordum.\n"
            "Şüpheli: Direksiyonda Ahmet vardı.\n"
        )
        sonuc = boru_hatti.analiz_et(metin, maskele_acik=True, kisi_adlari="Ahmet")
        self.assertEqual(sonuc["maske_sayac"].get("KİŞİ"), 1)
        self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)

        # Zamir çözümleme de [KİŞİ] etiketini özel ad olarak tanımalı
        konusma = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Dün akşam [KİŞİ] parkta bekliyordu."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Onu saat 22:00'de bankada gördüm."},
        ]
        cozulmus, cozumler = sorusturma_ek.zamir_coz(konusma)
        self.assertEqual(len(cozumler), 1)
        self.assertIn("[KİŞİ]", cozulmus[1]["cumle"])

    def test_direksiyon_kurali_nesnelerde_yanlis_alarm_vermez(self):
        for nesne in ("kılıf", "leke", "kan", "çizik", "boşluk"):
            konusma = [
                {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Arabayı ben kullanıyordum."},
                {"sira": 2, "konusmaci": "Şüpheli", "cumle": f"Direksiyonda {nesne} vardı."},
            ]
            bulgular = celiski.celiskileri_bul(konusma)
            self.assertEqual(bulgular, [], f"Nesne için yanlış alarm: {nesne}")

    def test_tirnak_ici_aktarma_yanlis_alarm_vermez(self):
        self.assertEqual(celiski.iddia_cikarilmaz('Ali "işten erken çıktım" dedi.'), "aktarma")
        konusma = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Mesai bitene kadar işteydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": 'Ali "işten erken çıktım" dedi.'},
        ]
        bulgular = celiski.celiskileri_bul(konusma)
        self.assertEqual(bulgular, [])

    def test_kurum_aidiyeti_hicbir_ilgim_yok_yakalar(self):
        konusma = [
            {"sira": 1, "konusmaci": "Arayan", "cumle": "BANKADAN ARIYORUZ, hesabınız risk altında."},
            {"sira": 2, "konusmaci": "Arayan", "cumle": "Bankayla hiçbir ilgim yok."},
        ]
        bulgular = celiski.celiskileri_bul(konusma)
        self.assertGreaterEqual(len(bulgular), 1)

    def test_zaman_bosluklari_gece_yarisi_ve_farkli_tarih(self):
        # 1) Gece yarısı geçişi: 23:30 -> 00:15 yalnızca 45 dk (sahte 23 saat 15 dk boşluk üretmemeli)
        gece_metin = (
            "Kamera: Saat 23:30'da sokaktan geçti.\n"
            "Kamera: Saat 00:15'te geri döndü.\n"
        )
        s_gece = boru_hatti.analiz_et(gece_metin, maskele_acik=False)
        self.assertEqual(s_gece["zaman_bosluklari"], [])

        # Gece yarısı geçişinde gerçek 2 saat 30 dk boşluk doğru yönde (23:30 -> 02:00) raporlanmalı
        gece_bosluk_metin = (
            "Kamera: Saat 23:30'da sokaktan geçti.\n"
            "Kamera: Saat 02:00'de geri döndü.\n"
        )
        s_gece2 = boru_hatti.analiz_et(gece_bosluk_metin, maskele_acik=False)
        self.assertEqual(len(s_gece2["zaman_bosluklari"]), 1)
        self.assertEqual(s_gece2["zaman_bosluklari"][0]["baslangic"], "23:30")
        self.assertEqual(s_gece2["zaman_bosluklari"][0]["bitis"], "02:00")
        self.assertEqual(s_gece2["zaman_bosluklari"][0]["sure_metni"], "2 saat 30 dk")

        # 2) Farklı tarihler: 2026-12-10 09:00 ile 2026-12-12 22:00 aynı günmüş gibi boşluk üretmemeli
        tarih_metin = (
            "# Tarih: 2026-12-10\n"
            "Tanık: Saat 09:00'da evden çıktım.\n"
            "# Tarih: 2026-12-12\n"
            "Tanık: Saat 22:00'de eve döndüm.\n"
        )
        s_tarih = boru_hatti.analiz_et(tarih_metin, maskele_acik=False)
        self.assertEqual(s_tarih["zaman_bosluklari"], [])

    def test_web_index_sifir_cumle_kaynak_panel_korumasi(self):
        html_yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "index.html")
        with open(html_yol, "r", encoding="utf-8") as f:
            html_icerik = f.read()
        # 0 cümlede kaynakMetinPanel null hatası vermemeli ve null kontrolü bulunmalı
        self.assertIn("if (panel) panel.classList.toggle('gizli')", html_icerik)
        self.assertIn("Analiz edilecek cümle bulunamadı.", html_icerik)
        # Boş/yalnız yorum metni API'den 0 cümle ile hatasız dönmeli
        sonuc = boru_hatti.analiz_et("# Yalnızca yorum satırı\n", maskele_acik=False)
        self.assertEqual(sonuc["cumle_sayisi"], 0)
        self.assertEqual(sonuc["cumleler"], [])


class V202HataGidermeTestleri(unittest.TestCase):
    """v2.0.2: 6 yanlış alarm (FP) ve 8 kaçırılan vaka / çözümleme (FN) hatasının regresyon testleri."""

    # --- 1. Yanlış Alarm (False Positive) Düzeltmeleri ---

    def test_01_ne_ne_cifte_olumsuzluk(self):
        # Aynı anlamda iki cümle: yanlış alarm olmamalı
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün ne Ali'yi gördüm ne de Veli'yi aradım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi görmedim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

        # Gerçek çelişki: yakalanmalı
        kon_tp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün ne Ali'yi gördüm ne de Veli'yi aradım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi gördüm."},
        ]
        bulgular = celiski.celiskileri_bul(kon_tp)
        self.assertEqual(len(bulgular), 1)
        self.assertEqual(bulgular[0]["guc"], "yüksek")

        # Tek fiilli "ne ... ne ..." yapısında da gerçek çelişki yakalanmalı
        kon_tek_fiil = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün ne Ali'yi ne de Veli'yi gördüm."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi gördüm."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon_tek_fiil)) >= 1)

    def test_02_mantik_olumsuz_durum_ve_madan_meden(self):
        # Örnek 1: Olumsuzlanan durum ("elektrik kesik değildi") -> yanlış alarm olmamalı
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün akşam elektrik kesik değildi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam televizyon izledim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon1), [])

        # Örnek 2: -madan/-meden zarf-fiili ("açmadan") -> yanlış alarm olmamalı
        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün elektrik kesikti."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Televizyonu açmadan uyudum."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon2), [])

    def test_03_devrik_cumle_nesne_baglami(self):
        # Farklı nesneler: yanlış alarm olmamalı
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Gördüm Ali'yi dün akşam."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Görmedim Veli'yi dün akşam."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

        # Aynı nesne: gerçek çelişki yakalanmalı
        kon_tp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Gördüm Ali'yi dün akşam."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Görmedim Ali'yi dün akşam."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon_tp)), 1)

    def test_04_silah_olumsuz_eylem_varligi_inkar_etmez(self):
        # "Belimdeki silahı çıkarmadım" silahın varlığını kabul eder -> Tanık ile çelişki olmamalı
        kon_fp = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Şüphelinin elinde silah vardı."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Belimdeki silahı çıkarmadım."},
        ]
        self.assertEqual(celiski.tanik_supheli_celiskileri_bul(kon_fp), [])

        # Gerçek inkâr: "Yanımda silah taşımadım" -> çelişki yakalanmalı
        kon_tp = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Şüphelinin elinde silah vardı."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Yanımda hiç silah taşımadım."},
        ]
        self.assertEqual(len(celiski.tanik_supheli_celiskileri_bul(kon_tp)), 1)

    def test_05_tirnaksiz_dolayli_aktarim_ve_belirsizlik_zarflari(self):
        # Tırnaksız dolaylı aktarım -> yanlış alarm olmamalı
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Komşum dün akşam evdeydim diye anlattı."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam evde değildim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon1), [])

        # Belirsizlik zarfları ("yanılmıyorsam", "hatırladığım kadarıyla") -> kesin beyan sayılmamalı
        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Yanılmıyorsam dün akşam evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam kafedeydim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon2), [])

        kon3 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Hatırladığım kadarıyla dün akşam evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam kafedeydim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon3), [])

    def test_06_zamir_cozumleyici_cansiz_nesne_korumasi(self):
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Masayı temizledim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Onu kenara ittim."},
        ]
        coz1, kayit1 = sorusturma_ek.zamir_coz(kon1)
        self.assertEqual(kayit1, [])
        self.assertEqual(coz1[1]["cumle"], "Onu kenara ittim.")

        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Telefonu masaya bıraktım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Onu bir daha elime almadım."},
        ]
        coz2, kayit2 = sorusturma_ek.zamir_coz(kon2)
        self.assertEqual(kayit2, [])
        self.assertEqual(coz2[1]["cumle"], "Onu bir daha elime almadım.")

    # --- 2. Çelişki Kaçıran (False Negative) ve Çözümleme Düzeltmeleri ---

    def test_07_tdk_noktali_saat_ve_genis_araliklar(self):
        import zaman
        self.assertEqual(zaman.zaman_bul("Saat 21.30'da şüpheli kafede görüldü.")["saat"], 21.5)
        self.assertEqual(celiski._saat_noktali_bul("saat 21.30'da görüldü"), 21.5)
        self.assertIsNone(celiski._saat_noktali_bul("13.12.2026 tarihinde geldi"))
        self.assertIsNone(celiski._saat_noktali_bul("12.50 lira ödedi"))
        self.assertEqual(celiski._saat_araligi_bul("saat 20.00 ile 23.00 arası evdeydim"), (20.0, 23.0))
        self.assertEqual(celiski._saat_araligi_bul("20:00'den 23:00'e kadar evdeydim"), (20.0, 23.0))
        self.assertEqual(celiski._saat_araligi_bul("19:00-22:00 evdeydim"), (19.0, 22.0))

        kon = [
            {"sira": 1, "konusmaci": "Kamera", "cumle": "Saat 21.30'da şüpheli kafede görüldü."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Saat 20.00 ile 23.00 arası evdeydim."},
        ]
        delil = celiski.delil_celiskileri_bul(kon)
        self.assertEqual(len(delil), 1)
        self.assertEqual(delil[0]["tur"], "delil_ifade_alibi")

    def test_08_morfoloji_olumsuz_bilesik_genis_olumlu_bildirme(self):
        import morfoloji
        g1 = morfoloji.cozumle("gitmeyecektim")
        self.assertEqual((g1["anahtar"], g1["olumlu"], g1["zaman"]), ("git", False, "geçmiş"))

        g2 = morfoloji.cozumle("gitmezdim")
        self.assertEqual((g2["anahtar"], g2["olumlu"], g2["zaman"]), ("git", False, "geçmiş"))

        for fiil, beklenen_kok in (("giderim", "git"), ("içerim", "iç"), ("bilirim", "bil"), ("görürüm", "gör")):
            r = morfoloji.cozumle(fiil)
            self.assertIsNotNone(r, fiil)
            self.assertEqual((r["anahtar"], r["olumlu"], r["zaman"], r["kisi"]), (beklenen_kok, True, "geniş", "1t"))

        b1 = morfoloji.cozumle("görmüştür")
        self.assertEqual((b1["anahtar"], b1["olumlu"], b1["kisi"]), ("gör", True, "3t"))
        b2 = morfoloji.cozumle("gitmemiştir")
        self.assertEqual((b2["anahtar"], b2["olumlu"], b2["kisi"]), ("git", False, "3t"))

        # Geniş zaman olumlu <-> geniş zaman olumsuz çelişkisi
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Her akşam alkol içerim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ben alkol içmem."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon)) >= 1)

    def test_09_ve_baglaci_nesne_zinciri(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi ve Veli'yi gördüm."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi görmedim."},
        ]
        bulgular = celiski.celiskileri_bul(kon)
        self.assertEqual(len(bulgular), 1)
        self.assertEqual(bulgular[0]["guc"], "yüksek")

    def test_10_unsuz_yumusamasi_bicak_ve_kayak(self):
        # bıçağı <-> bıçak
        kon_bicak = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Şüphelinin elinde bıçağı vardı."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Üzerimde bıçak yoktu."},
        ]
        self.assertEqual(len(celiski.tanik_supheli_celiskileri_bul(kon_bicak)), 1)

        # kayağa <-> kayak (mantik.py)
        kon_kayak = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün hava 47 dereceydi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün kayağa gittim."},
        ]
        bulgular = celiski.celiskileri_bul(kon_kayak)
        self.assertTrue(any(b["tur"] == "mantik" for b in bulgular))

    def test_11_birinci_tekil_ve_cogul_kisi_uyumu(self):
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün akşam evdeydik."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam evde değildim."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon1)), 1)

        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Evden hiç çıkmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Markete gittik."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon2)), 1)

    def test_12_pekistirme_mi_soru_sayilmaz(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün kırmızı mı kırmızı bir araba gördüm."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün hiç araba görmedim."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon)), 1)

    def test_13_rivayet_ek_fiil_olumsuzu(self):
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün akşam evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam evde değilmişim."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon1)), 1)

        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün akşam evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam evde yokmuşum."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon2)), 1)

    def test_14_anlam_kurallari_kelime_sirasi_ve_ek_varyasyonlari(self):
        # "Ben arabayı kullanıyordum" <-> "Direksiyonda Ali vardı"
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ben arabayı kullanıyordum."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Direksiyonda Ali vardı."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon1)) >= 1)

        # "mesai bitimine kadar işteydim" <-> "işten erken çıktım"
        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün işten erken çıktım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün mesai bitimine kadar işteydim."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon2)) >= 1)


if __name__ == "__main__":
    unittest.main()
