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
            self.assertEqual(veri["surum"], boru_hatti.SURUM)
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
                headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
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


class TestV203HataGiderme(unittest.TestCase):
    """v2.0.3 — Yeni deneme testlerinde bulunan 5 FP, 10 FN ve zamir ek üretimi düzeltmeleri."""

    # --- A) Yanlış Alarmlar (FP) ---

    def test_fp01_maskeleme_carpismasi_kisi_tel_iban_eposta_adres(self):
        # 1) Farklı kişi adları -> [KİŞİ_1] / [KİŞİ_2], yanlış alarm olmamalı
        r_kisi = boru_hatti.analiz_et(
            "Tanık: Dün Ahmet Yılmaz'ı gördüm.\nTanık: Dün Mehmet Kaya'yı görmedim.",
            kisi_adlari=["Ahmet Yılmaz", "Mehmet Kaya"],
        )
        self.assertEqual(r_kisi["kendi_ici"], [])
        self.assertIn("[KİŞİ_1]", r_kisi["cumleler"][0]["cumle"])
        self.assertIn("[KİŞİ_2]", r_kisi["cumleler"][1]["cumle"])

        # Aynı kişi adı tekrar geçtiğinde gerçek çelişki HÂLÂ yakalanmalı
        r_kisi_tp = boru_hatti.analiz_et(
            "Tanık: Dün Ahmet Yılmaz'ı gördüm.\nTanık: Dün Ahmet Yılmaz'ı görmedim.",
            kisi_adlari=["Ahmet Yılmaz", "Mehmet Kaya"],
        )
        self.assertEqual(len(r_kisi_tp["kendi_ici"]), 1)

        # 2) Farklı telefonlar
        r_tel = boru_hatti.analiz_et(
            "Tanık: Dün 05321234567 numarayı aradım.\nTanık: Dün 05449876543 numarayı aramadım."
        )
        self.assertEqual(r_tel["kendi_ici"], [])
        self.assertIn("[TELEFON_1]", r_tel["cumleler"][0]["cumle"])
        self.assertIn("[TELEFON_2]", r_tel["cumleler"][1]["cumle"])

        # Aynı telefon farklı yazımla (+90 / 0) -> aynı kimlik, gerçek çelişki yakalanmalı
        r_tel_tp = boru_hatti.analiz_et(
            "Tanık: Dün 05321234567 numarayı aradım.\nTanık: Dün +90 532 123 45 67 numarayı aramadım."
        )
        self.assertEqual(len(r_tel_tp["kendi_ici"]), 1)

        # 3) Farklı IBAN
        r_iban = boru_hatti.analiz_et(
            "Tanık: TR330006100519786457841326 hesabına para gönderdim.\n"
            "Tanık: TR120006100519786457841327 hesabına para göndermedim."
        )
        self.assertEqual(r_iban["kendi_ici"], [])

        # 4) Farklı e-posta
        r_mail = boru_hatti.analiz_et(
            "Tanık: ali@ornek.com adresine mail attım.\nTanık: veli@ornek.com adresine mail atmadım."
        )
        self.assertEqual(r_mail["kendi_ici"], [])

        # 5) Farklı adres/cadde
        r_adr = boru_hatti.analiz_et(
            "Tanık: Dün Atatürk Caddesi'ne gittim.\nTanık: Dün Cumhuriyet Caddesi'ne gitmedim."
        )
        self.assertEqual(r_adr["kendi_ici"], [])

    def test_fp02_nesne_dislama_kalibi_tutarli(self):
        kon = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Dün Ali'yi değil Veli'yi gördüm."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Dün Ali'yi görmedim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

    def test_fp03_baskasinin_silahi_vs_kendi_silahi(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ali'nin ruhsatlı silahı var."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Benim silahım yok."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

    def test_fp04_evde_silah_sahipligi_vs_olay_gunu_tasima(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Evde ruhsatlı silahım var."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Olay günü yanıma silah almadım."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

    def test_fp05_renk_ile_ayrilan_farkli_nesneler(self):
        kon = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Dün kırmızı arabayı gördüm."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Dün siyah arabayı görmedim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

    # --- B) Kaçırılan Gerçek Çelişkiler (FN) ---

    def test_fn01_nesne_dislama_celiskisi(self):
        kon = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Dün Ali'yi değil Veli'yi gördüm."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Dün Ali'yi gördüm."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["guc"], "yüksek")

    def test_fn02_mis_degilim_bilesik_olumsuz(self):
        kon = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Dün Ali'yi gördüm."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Dün Ali'yi görmüş değilim."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["guc"], "yüksek")

    def test_fn03_mutlak_gecmis_inkari_vs_belirli_gecmis(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Hayatımda hiç Ankara'ya gitmedim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Geçen yıl Ankara'ya gittim."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon)), 1)

    def test_fn04_yer_ek_fiili_vs_bulunmadim(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Olay günü evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Olay günü evde bulunmadım."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "yer")

    def test_fn05_surucu_direksiyon_kalip_varyasyonlari(self):
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Olay gecesi sürücü koltuğunda ben vardım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Olay gecesi aracı ben sürmedim."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon1)) >= 1)

        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "O gece aracı ben kullanmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O gece direksiyonda ben vardım."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon2)) >= 1)

    def test_fn06_telefon_kapaliydi_vs_arama(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Saat 10'da telefonum tamamen kapalıydı."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Saat 10'da Ali'yi telefonla aradım."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon)) >= 1)

    def test_fn07_mesaj_atmadim_vs_whatsapp_yazdim(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ona hiç mesaj atmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ona WhatsApp'tan yazdım."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon)) >= 1)

        # Farklı alıcılar: yanlış alarm olmamalı
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ali'ye hiç mesaj atmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Veli'ye WhatsApp'tan yazdım."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

    def test_fn08_tanimiyorum_vs_arkadaslik(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ali'yi hiç tanımıyorum."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ali ile 5 yıldır arkadaşız."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon)) >= 1)

    def test_fn09_elden_nakit_vs_banka_havalesi(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Parayı elden nakit verdim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Parayı banka havalesiyle gönderdim."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon)) >= 1)

    def test_fn10_kamera_imza_uyku_kurallari(self):
        kon_kam = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "O gün güvenlik kamerası bozuktu."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O günün güvenlik kamerası kaydını izledim."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon_kam)) >= 1)

        kon_imza = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "O sözleşmeyi kesinlikle imzalamadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O sözleşmede benim imzam var."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon_imza)) >= 1)

        kon_uyku = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Saat 22.00'de uyuyordum."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Saat 22.00'de markete gittim."},
        ]
        self.assertTrue(len(celiski.celiskileri_bul(kon_uyku)) >= 1)

    # --- C) Zamir çözümleme Türkçe ek uyumu ---

    def test_c01_zamir_cozumleme_ek_uyumu(self):
        coz, _ = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Mehmet dün geldi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Onu hiç tanımıyorum."},
        ])
        self.assertEqual(coz[1]["cumle"], "Mehmet'i hiç tanımıyorum.")

        self.assertEqual(sorusturma_ek._ad_ekle("Mehmet", "belirtme"), "Mehmet'i")
        self.assertEqual(sorusturma_ek._ad_ekle("Mehmet", "ayrilma"), "Mehmet'ten")
        self.assertEqual(sorusturma_ek._ad_ekle("Ali", "belirtme"), "Ali'yi")
        self.assertEqual(sorusturma_ek._ad_ekle("Ali", "ilgi"), "Ali'nin")
        self.assertEqual(sorusturma_ek._ad_ekle("Murat", "ayrilma"), "Murat'tan")
        self.assertEqual(sorusturma_ek._ad_ekle("Özgür", "belirtme"), "Özgür'ü")
        self.assertEqual(sorusturma_ek._ad_ekle("Yusuf", "bulunma"), "Yusuf'ta")


class TestV204HataGiderme(unittest.TestCase):
    """v2.0.4 — Yeni deneme testlerinde bulunan 1 FP, 11 FN ve 2 zamir çözümleme düzeltmesi."""

    # --- A) Yanlış Alarm (FP) ---

    def test_fp01_farkli_belge_turlerinde_imza_yanlis_alarm_olmamali(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "O sözleşmeyi imzalamadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Faturada benim imzam var."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

        kon_cek = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Makbuzu imzalamadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dilekçede benim imzam var."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_cek), [])

        # Aynı belge türü (fatura <-> fatura) hâlâ yakalanmalı
        kon_ayni = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "O faturayı imzalamadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Faturada benim imzam var."},
        ]
        self.assertEqual(len(celiski.celiskileri_bul(kon_ayni)), 1)

    # --- B) Kaçırılan Gerçek Çelişkiler (FN) ---

    def test_fn01_kredi_karti_vs_elden_nakit(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ödemeyi kredi kartıyla yaptım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ödemeyi elden nakit verdim."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["guc"], "yüksek")

    def test_fn02_evde_degildim_vs_evden_cikmadim(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Olay günü evde değildim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Olay günü evden hiç çıkmadım."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "yer")

        # Tutarlı beyan: evdeydim + evden çıkmadım -> 0 yanlış alarm
        kon_ok = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Olay günü evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Olay günü evden hiç çıkmadım."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_ok), [])

    def test_fn03_borcum_yok_vs_borcum_var(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ali'ye hiç borcum yok."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ali'ye 50 bin lira borcum var."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "varlik")

        # Farklı kişilere borç: yanlış alarm olmamalı
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ali'ye hiç borcum yok."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Veli'ye 50 bin lira borcum var."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

    def test_fn04_sifat_renk_dislama_celiskisi(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Araba kırmızı değil maviydi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Araba kırmızıydı."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "eskal")

        # Tutarlı: kırmızı değil maviydi <-> maviydi -> 0 yanlış alarm
        kon_ok = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Araba kırmızı değil maviydi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Araba maviydi."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_ok), [])

    def test_fn05_telefon_kullanmadim_vs_whatsapp_yazdim(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "O gün hiç telefon kullanmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O gün Ali'ye WhatsApp'tan yazdım."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertTrue(len(sonuc) >= 1)
        self.assertEqual(sonuc[0]["tur"], "mantik")

    def test_fn06_bu_hafta_kapsar_dun(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Bu hafta hiç dışarı çıkmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün markete gittim."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "yer")

        # Geçen hafta dün'ü kapsamamalı
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Geçen hafta hiç dışarı çıkmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün markete gittim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

    def test_fn07_gitmedim_vs_ugradim(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün hiç kafeye gitmedim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün kafeye uğradım."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "yer")

        # Farklı mekân: yanlış alarm olmamalı
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün hiç kafeye gitmedim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün markete uğradım."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

    def test_fn08_gormedim_vs_karsilastim(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi hiç görmedim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün Ali ile karşılaştım."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "eylem")

        # Tersi ("gördüm" vs "karşılaşmadım") çelişki olmamalı (uzaktan görmüş olabilir)
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi gördüm."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün Ali ile karşılaşmadım."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

    def test_fn09_sifremi_vermedim_vs_paylastim(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Şifremi kimseye vermedim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Şifremi arayan kişiyle paylaştım."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "eylem")

    def test_fn10_olay_gunu_zaman_anahtari_iki_yer(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Olay günü evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Olay günü işteydim."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "yer")

    def test_fn11_aramadim_vs_telefonda_konustum(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi hiç aramadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün Ali ile telefonda konuştum."},
        ]
        sonuc = celiski.celiskileri_bul(kon)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["guc"], "orta")

        # Yüz yüze konuşma: aramadım ile çelişmemeli
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün Ali'yi hiç aramadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün Ali ile yüz yüze konuştum."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

    # --- C) Zamir çözümleme pürüzleri ---

    def test_c01_iki_kelimeli_ad_soyad_zamir_cozumleme(self):
        coz, cz = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet Yılmaz dün geldi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Onu hiç görmedim."},
        ])
        self.assertEqual(len(cz), 1)
        self.assertEqual(cz[0]["onceki_ad"], "Ahmet Yılmaz")
        self.assertEqual(coz[1]["cumle"], "Ahmet Yılmaz'ı hiç görmedim.")

        # İki ayrı kişi ("Ahmet ve Mehmet") belirsiz kalmalı
        _, cz_iki = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet ve Mehmet dün geldi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Onu hiç görmedim."},
        ])
        self.assertEqual(cz_iki, [])

    def test_c02_mekan_adiyla_cakisan_kisi_adi(self):
        coz, cz = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Deniz dün geldi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Onu gördüm."},
        ])
        self.assertEqual(len(cz), 1)
        self.assertEqual(cz[0]["onceki_ad"], "Deniz")
        self.assertEqual(coz[1]["cumle"], "Deniz'i gördüm.")

        # Mekân kullanımı ("Deniz kenarında oturduk") kişi adı sanılmamalı
        _, cz_mekan = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Deniz kenarında oturduk."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Onu gördüm."},
        ])
        self.assertEqual(cz_mekan, [])


class TestV205Duzeltmeleri(unittest.TestCase):
    """v2.0.5: 6 modülde tespit edilen gerçekçi soruşturma senaryosu hataları için regresyon testleri."""

    # 1. Ön İfade <-> Ek İfade çelişkileri
    def test_01_on_ifade_ek_ifade_kendi_ici_celiski(self):
        konusma = on_isleme.tutanak_oku(
            "Şüpheli (Ön İfade): Dün evdeydim.\n"
            "Şüpheli (Ek İfade): Dün evde değildim."
        )
        tum = celiski.tum_celiskileri_bul(konusma)
        self.assertGreaterEqual(len(tum["kendi_ici"]), 1)
        self.assertEqual(tum["capraz"], [])

    # 2. Zaman ayrıştırma hataları
    def test_02_gece_yarisi_00_30_kaybolmaz(self):
        import zaman
        z = zaman.zaman_bul("Gece saat 00:30'da evdeydim.")
        self.assertEqual(z["dilim"], ("gece", 6))
        self.assertAlmostEqual(z["saat"], 0.5)

        z0 = zaman.zaman_bul("Gece saat 00:00'da evdeydim.")
        self.assertAlmostEqual(z0["saat"], 0.0)

    def test_03_12_24_saat_denkligi_ve_saat_kelimesiz_yazim(self):
        import zaman
        z_kelimesiz = zaman.zaman_bul("Dün 14:30'da kafedeydim.")
        self.assertAlmostEqual(z_kelimesiz["saat"], 14.5)

        konusma = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün saat 20:00'de evdeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam 8'de kafedeydim."},
        ]
        sonuc = celiski.celiskileri_bul(konusma)
        self.assertGreaterEqual(len(sonuc), 1)

    # 3. Zamir çözümlemede yanlış isim değiştirme
    def test_04_isaret_sifati_o_degistirilmez(self):
        coz, cz = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün Ali ile buluştum."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O araba çok hızlıydı ve o evde kimse yoktu."},
        ])
        self.assertEqual(cz, [])
        self.assertEqual(coz[1]["cumle"], "O araba çok hızlıydı ve o evde kimse yoktu.")

        # Gerçek kişi zamiri "O" yine de çözülmeli
        coz2, cz2 = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün Ali ile buluştum."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O bana hiçbir şey söylemedi."},
        ])
        self.assertEqual(len(cz2), 1)
        self.assertEqual(coz2[1]["cumle"], "Ali bana hiçbir şey söylemedi.")

    def test_05_cumle_basi_zarf_ve_kurum_adi_kisi_sanilmaz(self):
        coz1, cz1 = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Maalesef dün eve geç döndüm."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O bana hiçbir şey söylemedi."},
        ])
        self.assertEqual(cz1, [])
        self.assertEqual(coz1[1]["cumle"], "O bana hiçbir şey söylemedi.")

        coz2, cz2 = sorusturma_ek.zamir_coz([
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün Garanti bankasına uğradım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O bana para verdi."},
        ])
        self.assertEqual(cz2, [])
        self.assertEqual(coz2[1]["cumle"], "O bana para verdi.")

    # 4. Anlamsal kurallar ve mantık motorunda yanlış alarmlar
    def test_06_farkli_odeme_kalemi_yanlis_alarm_yok(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Kirayı elden nakit ödedim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Elektrik faturasını kredi kartıyla ödedim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

        # Aynı kalemde çelişki yine yakalanmalı
        kon_tp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Kirayı elden nakit ödedim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Kirayı kredi kartıyla ödedim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_tp)), 1)

    def test_07_farkli_yerlerde_erken_cikma_yanlis_alarm_yok(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Okuldan erken çıktım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Mesai bitene kadar işteydim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

        kon_tp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "İşten erken çıktım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Mesai bitene kadar işteydim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_tp)), 1)

    def test_08_kesme_isaretsiz_alici_mesaj_yanlis_alarm_yok(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmete hiç mesaj atmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Mehmete WhatsApp'tan yazdım."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

    def test_09_mantik_vucut_atesi_ve_ekmek_firini_yanlis_alarm_yok(self):
        kon_ates = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ateşim 39 dereceydi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Kardeşimle kayak yaptık."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_ates), [])

        kon_firin = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Evde elektrik kesikti."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Sabah fırından ekmek aldım."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_firin), [])

        # Gerçek ev fırını çelişkisi yine yakalanmalı
        kon_firin_tp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Evde elektrik kesikti."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Fırında yemek pişirdim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_firin_tp)), 1)

    # 5. Kişisel veri maskeleme hataları
    def test_10_plaka_birim_korumasi_ve_bosluklu_telefon(self):
        import maskeleme
        m1, _ = maskeleme.maskele("Pakette 20 KG 500 gram şeker vardı.")
        self.assertEqual(m1, "Pakette 20 KG 500 gram şeker vardı.")

        m2, _ = maskeleme.maskele("Fatura 34 TL 50 kuruş tuttu.")
        self.assertEqual(m2, "Fatura 34 TL 50 kuruş tuttu.")

        m3, _ = maskeleme.maskele("Telefon 16 GB 256 modeldi.")
        self.assertEqual(m3, "Telefon 16 GB 256 modeldi.")

        m4, _ = maskeleme.maskele("Beni 0 (532) 123 45 67 numarasından aradı.")
        self.assertEqual(m4, "Beni [TELEFON] numarasından aradı.")

        # Gerçek plaka yine maskelenmeli
        m5, _ = maskeleme.maskele("Araç 34 ABC 123 plakalıydı.")
        self.assertEqual(m5, "Araç [PLAKA] plakalıydı.")

    # 6. Risk modülü hataları
    def test_11_risk_hitap_zarf_fiil_ve_masum_ifadeler(self):
        import risk
        self.assertEqual(risk.cumleyi_tara("Kargo gelmeyince havale yaptım.")[0], 0)
        self.assertEqual(risk.cumleyi_tara("Doktor randevusu bugün içinde mi?")[0], 0)
        self.assertEqual(risk.cumleyi_tara("EFT saatleri dokuzda başlıyor.")[0], 0)
        self.assertEqual(risk.cumleyi_tara("Polis, bu tür aramalarda telefonu kapatmanızı öneriyor.")[0], 0)

    def test_12_risk_dolandiricilik_kaliplari(self):
        import risk
        self.assertGreaterEqual(
            risk.cumleyi_tara("Ekranınıza gelen kodu söylerseniz iadeniz hemen yapılacak.")[0], 2
        )
        self.assertGreaterEqual(
            risk.cumleyi_tara("Polis merkezinden arıyoruz, kimliğiniz bir suçta kullanılmış.")[0], 2
        )
        self.assertGreaterEqual(
            risk.cumleyi_tara("Uzaktan erişim uygulamasını indirip bana bağlantı numarasını verin.")[0], 2
        )


class TestTurkceDilIncelikleriV206(unittest.TestCase):
    """Türkçe dil yapısına uygun 18 hata + 1 yan bulgu için regresyon testleri (v2.0.6)."""

    def test_01_fp_kosul_kipi(self):
        import morfoloji
        coz = morfoloji.cozumle("olsaydım")
        self.assertIsNotNone(coz)
        self.assertEqual(coz["zaman"], "koşul")

        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Saat 20:00'de ofiste olsaydım kameraya yakalanırdım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ben saat 20:00'de evdeydim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon), [])

        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Eğer saat 20:00'de kafede olsaydım, onu görürdüm."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Saat 20:00'de evdeydim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon2), [])

    def test_02_fp_goreli_gun_ve_butun_gun(self):
        import zaman
        z3 = zaman.zaman_bul("Üç gün önce bütün gün ofisteydim.")
        self.assertEqual(z3["gun"], ("göreli", -3))

        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Üç gün önce bütün gün ofisteydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Evvelsi gün bütün gün evdeydim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

        # "İki gün önce" == "Evvelsi gün" (-2): aynı gün olduğu için yakalanmalı
        kon_tp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "İki gün önce bütün gün ofisteydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Evvelsi gün bütün gün evdeydim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_tp)), 1)

    def test_03_zam_gece_yarisi_ve_oglen(self):
        kon_gece = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Gece yarısı ofisteydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Saat 00:00'da evdeydim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_gece)), 1)

        kon_oglen = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Öğlen 12:00'de bankadaydım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Öğlen evdeydim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_oglen)), 1)

    def test_04_zam_ceyrek_hafta_sonu_ve_aralik(self):
        import zaman
        self.assertAlmostEqual(zaman.zaman_bul("Beşe çeyrek kala ofisteydim.")["saat"], 4.75)
        self.assertAlmostEqual(zaman.zaman_bul("Üçü çeyrek geçe kafedeydim.")["saat"], 3.25)

        kon_ceyrek1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Beşe çeyrek kala ofisteydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Saat 04:45'te evdeydim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_ceyrek1)), 1)

        kon_ceyrek2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Üçü çeyrek geçe kafedeydim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Saat 03:15'te evdeydim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_ceyrek2)), 1)

        kon_hs = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Geçen hafta sonu hiç evden çıkmadım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Geçen cumartesi kafedeydim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_hs)), 1)

        # Yan bulgu: zaman_bul aralık bitiş saatini kaybetmemeli
        z_aralik = zaman.zaman_bul("14:00 ile 18:00 arasında ofisteydim.")
        self.assertEqual(z_aralik["aralik"], (14.0, 18.0))
        self.assertIn("14:00-18:00", z_aralik["metin"])

    def test_05_devrik_cumle_ve_belirtme_eki(self):
        kon_dev = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Gitmedim ben o gün ofise."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ofisteydim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_dev)), 1)

        kon_para = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet'e elden parayı verdim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ahmet'e tek kuruş para vermedim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_para)), 1)

    def test_06_simdiki_gecmis_aliskanlik(self):
        kon1 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Her gün o kafeye gidiyorum."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "O kafeye hiç gitmedim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon1)), 1)

        kon2 = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Herkese şifremi söylüyorum."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Şifremi kimseye söylemedim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon2)), 1)

        # FP koruması: zamanlı geçmiş olumsuz şimdiki zamanla çelişmez
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Şu an o kafeye gidiyorum."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün o kafeye gitmedim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

    def test_07_edilgen_etken_cati(self):
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Sözleşme tarafımdan imzalandı."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Sözleşmeyi hiç imzalamadım."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon)), 1)

    def test_08_yokluk_eki_ve_zarf_fiil(self):
        kon_yokluk = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Belgeyi imzasız teslim ettim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Belgeyi imzalayıp teslim ettim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_yokluk)), 1)

        kon_zarf = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Sözleşmeyi okumadan imzaladım."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Sözleşmeyi baştan sona okudum."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_zarf)), 1)

    def test_09_yaziyla_para_tutari(self):
        kon_tp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet'e beş bin lira verdim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ahmet'e on bin lira verdim."},
        ]
        self.assertGreaterEqual(len(celiski.celiskileri_bul(kon_tp)), 1)

        # Aynı tutarın yazıyla ve rakamla yazımı yanlış alarm vermemeli
        kon_fp = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Ahmet'e beş bin lira verdim."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Ahmet'e 5000 TL verdim."},
        ]
        self.assertEqual(celiski.celiskileri_bul(kon_fp), [])

    def test_10_rol_pts_ve_musteki_supheli(self):
        kon_pts = [
            {"sira": 1, "konusmaci": "PTS Kaydı", "cumle": "Araç saat 21:00'de köprüden geçti."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Saat 21:00'de aracımla hiç dışarı çıkmadım, evdeydim."},
        ]
        self.assertGreaterEqual(len(celiski.delil_celiskileri_bul(kon_pts)), 1)

        kon_mus = [
            {"sira": 1, "konusmaci": "Müşteki", "cumle": "Şüpheli bana 20.000 TL borcunu hiç ödemedi."},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Müştekiye 20.000 TL borcumu elden ödedim."},
        ]
        self.assertGreaterEqual(len(celiski.tanik_supheli_celiskileri_bul(kon_mus)), 1)

    def test_11_zamir_cansiz_nesne_tuzagi(self):
        kon = [
            {"sira": 1, "konusmaci": "Tanık", "cumle": "Ahmet odaya girdi."},
            {"sira": 2, "konusmaci": "Tanık", "cumle": "Telefonu masaya bıraktım."},
            {"sira": 3, "konusmaci": "Tanık", "cumle": "Onu kimse almadı, hâlâ masada duruyor."},
        ]
        coz, cozumler = sorusturma_ek.zamir_coz(kon)
        self.assertEqual(cozumler, [])
        self.assertEqual(coz[2]["cumle"], "Onu kimse almadı, hâlâ masada duruyor.")

    def test_12_maskeleme_tarih_plaka_fp(self):
        import maskeleme
        m1, _ = maskeleme.maskele("Sözleşme süresi 12 AY 2024 olarak kaydedildi.")
        self.assertEqual(m1, "Sözleşme süresi 12 AY 2024 olarak kaydedildi.")
        m2, _ = maskeleme.maskele("Toplam 10 YIL 2025 sonuna kadar geçerlidir.")
        self.assertEqual(m2, "Toplam 10 YIL 2025 sonuna kadar geçerlidir.")


class TestStresTestiDuzeltmeleri(unittest.TestCase):
    """Farklı ifade yapıları stres testinde ortaya çıkan hata ve kör nokta düzeltmeleri."""

    def test_01_zaman_damgali_satir_ve_saatli_devam_satiri(self):
        metin = (
            "[14:20] Şüpheli: Dün hiç evden çıkmadım.\n"
            "[14:21] Şüpheli: Dün akşam bankaya gittim.\n"
            "1. Tanık (Ayşe): Şüpheliyi bankada gördüm."
        )
        sonuc = boru_hatti.analiz_et(metin)
        self.assertEqual([c["konusmaci"] for c in sonuc["cumleler"]], ["Şüpheli", "Şüpheli", "1. Tanık (Ayşe)"])
        self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)

        metin2 = (
            "Şüpheli: Dün evdeydim, hiç dışarı çıkmadım.\n"
            "Saat 21:30'da markete gittim."
        )
        sonuc2 = boru_hatti.analiz_et(metin2)
        self.assertEqual([c["konusmaci"] for c in sonuc2["cumleler"]], ["Şüpheli", "Şüpheli"])

    def test_02_nli_kalkan_farkli_ozel_isim_nesnesi(self):
        import anlamsal
        self.assertTrue(
            anlamsal._deterministik_elensin_mi(
                "Ahmet'i çok iyi tanıyorum, çocukluk arkadaşım.",
                "Mehmet'i hayatımda hiç görmedim, tanımıyorum.",
            )
        )
        # Aynı kişi adı olduğunda elenmemeli
        self.assertFalse(
            anlamsal._deterministik_elensin_mi(
                "Ahmet'i çok iyi tanıyorum, çocukluk arkadaşım.",
                "Ahmet'i hayatımda hiç görmedim, tanımıyorum.",
            )
        )

    def test_03_risk_kurumsal_it_anydesk_fp_yok(self):
        import risk
        puan, bulunan = risk.cumleyi_tara(
            "İş yerindeki bilgisayarım donunca şirketin bilgi işlem ekibi AnyDesk ile bağlanıp sorunu çözdü."
        )
        self.assertEqual(puan, 0)
        self.assertEqual(bulunan, [])
        # Saldırganın AnyDesk istemesi hâlâ yakalanmalı
        puan_tp, _ = risk.cumleyi_tara("Hesabınızı korumak için telefona AnyDesk indirip kodu söyleyin.")
        self.assertGreaterEqual(puan_tp, 3)

    def test_04_para_tutari_odeme_fiili_yaziyla_rakamla(self):
        sonuc = boru_hatti.analiz_et(
            "Şüpheli: Mağdura sadece beş bin lira borç verdim.\n"
            "Şüpheli: Mağdura 50.000 TL ödedim."
        )
        self.assertGreaterEqual(len(sonuc["kendi_ici"]), 1)

    def test_05_ucak_modu_ve_hts_delil_mantik(self):
        s1 = boru_hatti.analiz_et(
            "Şüpheli: Olay anında telefonum uçak modundaydı, hiç kimseyle konuşmadım.\n"
            "Şüpheli: Saat 22:15'te kardeşimi arayıp eve geç kalacağımı söyledim."
        )
        self.assertGreaterEqual(len(s1["kendi_ici"]), 1)

        s2 = boru_hatti.analiz_et(
            "Şüpheli: Olay günü saat 19:00'dan sabaha kadar telefonum tamamen kapalıydı.\n"
            "HTS: Şüphelinin hattından saat 21:40'ta 4 dakikalık sesli arama yapıldığı görüldü."
        )
        self.assertGreaterEqual(len(s2["delil_ifade"]), 1)

    def test_06_capraz_maske_yuzu_tamamen_acik(self):
        s = boru_hatti.analiz_et(
            "Tanık 1: Saldırganlar üç kişiydi, yüzlerinde siyah maske vardı ve kırmızı arabayla kaçtılar.\n"
            "Tanık 2: Tek bir kişi vardı, yüzü tamamen açıktı ve beyaz motosikletle uzaklaştı."
        )
        gerekceler = " ".join(c.get("gerekce", "") for c in s["capraz"])
        self.assertEqual(len(s["capraz"]), 4)
        self.assertIn("maske", gerekceler)

    def test_07_musteki_supheli_borc_varligi(self):
        s = boru_hatti.analiz_et(
            "Müşteki: Şüpheli ile iki yıldır iş ortağıyız, bana 100.000 TL borcu var.\n"
            "Şüpheli: Müştekiyi hayatımda ilk defa karakolda gördüm, hiçbir borcum yok."
        )
        self.assertGreaterEqual(len(s["tanik_supheli"]), 1)


class TestV206HataGiderme(unittest.TestCase):
    """Gerçek kod hataları (gece yarısı aralığı, sabaha kadar, tarih normalizasyonu, çoklu oturum NLI),
    yeni yanlış alarmlar (N1, N3, M4, M2) ve yeni kaçırmalar (R3, HTS, X2, X4, T3, T5, T7) regresyon testleri."""

    # --- 1. Gerçek Kod Hataları ---

    def test_01_gece_yarisini_gecen_saat_araligi_t4(self):
        s = boru_hatti.analiz_et(
            "Şüpheli: Gece saat 23:30'dan 02:00'ye kadar evde uyuyordum.\n"
            "Şüpheli: Saat 00:45'te benzinlikten yakıt aldım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s["kendi_ici"]), 1)

    def test_02_sabaha_kadar_acik_bitisli_aralik_tutanak(self):
        metin = (
            "Şüpheli: 12 Mart gecesi saat 21:00'den sabaha kadar evdeydim, hiç dışarı çıkmadım.\n"
            "Kamera: 12 Mart saat 22:15'te şüphelinin kırmızı aracı sokaktan geçerken tespit edildi.\n"
            "Şüpheli: Pardon, 12 Mart akşamı saat 22:15'te markete gitmiştim."
        )
        s = boru_hatti.analiz_et(metin, maskele_acik=False)
        self.assertGreaterEqual(len(s["delil_ifade"]), 1)
        self.assertGreaterEqual(len(s["kendi_ici"]), 1)

    def test_03_farkli_tarih_yazimlari_esitligi_t2(self):
        s = boru_hatti.analiz_et(
            "Şüpheli: 14.03.2026 tarihinde İstanbul'dan hiç ayrılmadım.\n"
            "Şüpheli: 14 Mart 2026 günü Ankara'da toplantıya katıldım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s["kendi_ici"]), 1)

    def test_04_coklu_oturum_ifade_tarihi_nli_kalkani_n7(self):
        import nli_katmani
        kon = [
            {"sira": 1, "konusmaci": "Şüpheli", "cumle": "Dün evdeydim.", "ifade_tarihi": "2026-03-10"},
            {"sira": 2, "konusmaci": "Şüpheli", "cumle": "Dün akşam bankaya gittim.", "ifade_tarihi": "2026-03-15"},
        ]
        sahte_puanlayici = lambda a, b: {"contradiction": 0.95, "entailment": 0.02, "neutral": 0.03}
        sonuc = nli_katmani.nli_analiz(kon, puanlayici=sahte_puanlayici)
        self.assertEqual(sonuc["tutarsizliklar"], [])

    # --- 2. Yanlış Alarmlar (FP) ---

    def test_05_nli_nakit_vs_banka_vadeli_hesap_n1(self):
        import anlamsal
        self.assertTrue(
            anlamsal._deterministik_elensin_mi(
                "Evde hiç nakit para tutmam.",
                "Bankada vadeli hesabım var.",
            )
        )

    def test_06_nli_tirnaksiz_dolayli_aktarma_n3(self):
        import anlamsal
        self.assertTrue(
            anlamsal._deterministik_elensin_mi(
                "Müdür benim toplantıya gelmediğimi raporlamış.",
                "Ben toplantıya katıldım.",
            )
        )

    def test_07_risk_anne_kira_gonderimi_fp_yok_m4(self):
        import risk
        puan, bulunan = risk.cumleyi_tara(
            "Oğlum kirayı ödemen için hesabına 15.000 TL gönderdim, güle güle harca."
        )
        self.assertEqual(puan, 0)
        self.assertEqual(bulunan, [])

    def test_08_risk_avukat_icra_itiraz_dilekcesi_fp_yok_m2(self):
        import risk
        puan, bulunan = risk.cumleyi_tara(
            "İcra dosyanız için yarın adliyeye gidip itiraz dilekçesi vereceğiz, panik yapmayın."
        )
        self.assertEqual(puan, 0)
        self.assertEqual(bulunan, [])

    # --- 3. Yeni Kaçırmalar (FN) ---

    def test_09_risk_sahte_kredi_iptali_yonlendirme_r3(self):
        import risk
        puan, _ = risk.cumleyi_tara(
            "Adınıza izinsiz 150.000 TL kredi başvurusu yapılmış, iptal etmek için mobil bankacılığa girip yönlendirmelerimi uygulayın."
        )
        self.assertGreaterEqual(puan, 5)

    def test_10_hts_telefon_yaklasik_saat_toleransi(self):
        s = boru_hatti.analiz_et(
            "Şüpheli: Saat 22:00 civarı telefonum tamamen kapalıydı.\n"
            "HTS: 12 Mart saat 22:20'de 3 dakikalık sesli arama yapıldığı tespit edildi.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s["delil_ifade"]), 1)

    def test_11_kriminal_parmak_izi_vs_hic_dokunmadim_x2(self):
        s = boru_hatti.analiz_et(
            "Kriminal: Bıçak üzerinde şüphelinin parmak izi tespit edildi.\n"
            "Şüpheli: O bıçağa hayatımda hiç dokunmadım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s["delil_ifade"]), 1)

        # Farklı nesne (bıçak vs kapı) -> yanlış alarm olmamalı
        s_fp = boru_hatti.analiz_et(
            "Kriminal: Bıçak üzerinde şüphelinin parmak izi tespit edildi.\n"
            "Şüpheli: Kapıya hayatımda hiç dokunmadım.",
            maskele_acik=False,
        )
        self.assertEqual(s_fp["delil_ifade"], [])

    def test_12_taniklar_arasi_gorus_karanlik_x4(self):
        s = boru_hatti.analiz_et(
            "Tanık 1: Sokak lambaları yanıyordu, yüzünü net gördüm.\n"
            "Tanık 2: Sokak zifiri karanlıktı, hiçbir şey görünmüyordu.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s["capraz"]), 1)

    def test_13_saf_python_t3_t5_t7(self):
        # T3: iletişim kurmadım <-> WhatsApp'tan mesaj attım
        s3 = boru_hatti.analiz_et(
            "Şüpheli: Onunla hiç iletişim kurmadım.\n"
            "Şüpheli: WhatsApp'tan mesaj attım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s3["kendi_ici"]), 1)

        # T5: 500 metre uzaktaydım <-> 1 metre mesafedeydim
        s5 = boru_hatti.analiz_et(
            "Şüpheli: Olay yerine 500 metre uzaktaydım.\n"
            "Şüpheli: Şüpheliye 1 metre mesafedeydim.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s5["kendi_ici"]), 1)

        # T7: bıçak çekmedim <-> çakıyı çıkarıp üzerine yürüdüm
        s7 = boru_hatti.analiz_et(
            "Şüpheli: Ben kimseye bıçak çekmedim.\n"
            "Şüpheli: Çakıyı çıkarıp üzerine yürüdüm.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s7["kendi_ici"]), 1)

    def test_14_gece_yarisi_ertesi_gun_gecisi(self):
        # 12 Mart 23:30-02:00 aralığı <-> 13 Mart 00:45 ertesi gün eşleşmeli
        s = boru_hatti.analiz_et(
            "Şüpheli: 12 Mart gecesi saat 23:30'dan 02:00'ye kadar evde uyuyordum.\n"
            "Şüpheli: 13 Mart saat 00:45'te benzinlikten yakıt aldım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s["kendi_ici"]), 1)

        # 14 Mart 00:45 (2 gün sonra) -> yanlış alarm olmamalı
        s_fp = boru_hatti.analiz_et(
            "Şüpheli: 12 Mart gecesi saat 23:30'dan 02:00'ye kadar evde uyuyordum.\n"
            "Şüpheli: 14 Mart saat 00:45'te benzinlikten yakıt aldım.",
            maskele_acik=False,
        )
        self.assertEqual(s_fp["kendi_ici"], [])

    def test_15_konusma_dili_dakika_ve_yeni_mekanlar(self):
        import zaman
        z1 = zaman.zaman_bul("Saat dokuzu yirmi geçe adliyedeydim.")
        self.assertAlmostEqual(z1["saat"], 9.0 + 20.0 / 60.0)
        z2 = zaman.zaman_bul("Saat ona beş kala noterdeydim.")
        self.assertAlmostEqual(z2["saat"], 9.0 + 55.0 / 60.0)

        s = boru_hatti.analiz_et(
            "Şüpheli: Dün saat 10:00'da adliyedeydim.\n"
            "Şüpheli: Dün saat 10:00'da karakoldaydım.",
            maskele_acik=False,
        )
        self.assertGreaterEqual(len(s["kendi_ici"]), 1)

    def test_16_risk_avukat_haciz_fp_ve_yeni_dolandiricilik_fn(self):
        import risk
        p_fp, b_fp = risk.cumleyi_tara(
            "Haciz ihbarnamesine yarın adliyede itiraz dilekçesi vereceğiz, panik yapmayın."
        )
        self.assertEqual(p_fp, 0)
        self.assertEqual(b_fp, [])

        p_kargo, _ = risk.cumleyi_tara(
            "Kargo teslimat adresinizi güncellemek için bağlantıya tıklayıp kart bilgilerinizi doğrulayın."
        )
        self.assertGreaterEqual(p_kargo, 3)

        p_yatirim, _ = risk.cumleyi_tara(
            "Günlük yüksek kazanç için özel uygulamamızı kurup hesabınıza yatırım yapın."
        )
        self.assertGreaterEqual(p_yatirim, 3)


if __name__ == "__main__":
    unittest.main()
