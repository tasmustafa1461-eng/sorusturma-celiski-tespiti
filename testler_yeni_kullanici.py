"""Yeni kullanıcı canlı testinde bulunan hataların regresyon testleri."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import berturk
import capraz_analiz
import risk
from boru_hatti import analiz_et


class TestYeniKullaniciRegresyon(unittest.TestCase):
    def test_zaman_cizelgesi_dakika_yuvarlama_kaybi_yok(self):
        metin = (
            "Baz Kaydı: Ahmet'e ait hat dün saat 22:16'da banka baz istasyonundan sinyal verdi.\n"
            "Şüpheli: Dün 20:16 ile 22:46 arası evdeydim."
        )
        s = analiz_et(metin, maskele_acik=False)
        zamanlar = [z["zaman_metni"] for z in s["zaman_cizelgesi"]]
        self.assertIn("22:16", zamanlar)
        self.assertNotIn("22:15", zamanlar)
        self.assertIn("20:16-22:46", zamanlar)

    def test_risk_iban_para_gelmedi_yanlis_alarm_yok(self):
        puan, bulgular = risk.cumleyi_tara("Hesabıma [IBAN] IBAN numarasından para gelmedi.")
        self.assertEqual(puan, 0, f"Yanlış risk alarmı: {bulgular}")
        # Gerçek talep hâlâ riskli kalmalı
        puan_talep, _ = risk.cumleyi_tara("Hesabıma hemen 5000 TL yatırın, yoksa hesabınız bloke olacak.")
        self.assertGreaterEqual(puan_talep, 3)

    def test_evden_ciktim_ve_hala_evdeydim_celiskisi(self):
        metin = (
            "A: Sabah sekizde evden çıktım.\n"
            "A: Sabah sekizde hâlâ evdeydim, kapının önüne bile adım atmamıştım."
        )
        s = analiz_et(metin, maskele_acik=False)
        self.assertTrue(s["kendi_ici"], "Aynı saatte evden çıkma <-> hâlâ evde olma yakalanmalı")

    def test_farkli_saatte_evdeydim_sonra_evden_ciktim_yanlis_alarm_yok(self):
        metin = (
            "A: Sabah sekizde hâlâ evdeydim.\n"
            "A: Sabah dokuzda evden çıktım."
        )
        s = analiz_et(metin, maskele_acik=False)
        self.assertEqual(s["kendi_ici"], [], "Farklı saatlerde yanlış alarm üretilmemeli")

    def test_kart_yok_ve_kartla_odeme_celiskisi(self):
        metin = (
            "Şüpheli: Alışverişin tamamını nakit ödedim, hiç kart kullanmadım.\n"
            "Şüpheli: Dün saat 21:40'ta markette kredi kartımla ödeme yaptım."
        )
        s = analiz_et(metin, maskele_acik=False)
        self.assertTrue(s["kendi_ici"], "Kart kullanmadım <-> kredi kartımla ödeme yakalanmalı")

        metin2 = (
            "Şüpheli: Hiç kredi kartım yok, nakit bile taşımam.\n"
            "Şüpheli: Dün akşam restoranda hesabı kredi kartımla ödedim."
        )
        s2 = analiz_et(metin2, maskele_acik=False)
        self.assertTrue(s2["kendi_ici"], "Kredi kartım yok <-> kredi kartımla ödedim yakalanmalı")

    def test_cli_desteklenmeyen_uzanti_reddedilir(self):
        proje = Path(__file__).parent
        with tempfile.TemporaryDirectory() as d:
            json_dosya = os.path.join(d, "vaka.json")
            doc_dosya = os.path.join(d, "eski.doc")
            Path(json_dosya).write_text('{"a": 1}', encoding="utf-8")
            Path(doc_dosya).write_text("eski", encoding="utf-8")

            r1 = subprocess.run(
                [sys.executable, str(proje / "calistir.py"), json_dosya],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            self.assertNotEqual(r1.returncode, 0)
            self.assertIn("desteklenmeyen dosya türü", (r1.stdout + r1.stderr).lower())

            r2 = subprocess.run(
                [sys.executable, str(proje / "calistir.py"), doc_dosya],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            self.assertNotEqual(r2.returncode, 0)
            self.assertIn(".docx", (r2.stdout + r2.stderr).lower())

    def test_berturk_mevcut_mu_snapshot_yoksa_false(self):
        with mock.patch.object(berturk, "_berturk_snapshot_mevcut_mu", return_value=False):
            self.assertFalse(berturk.berturk_mevcut_mu())

    def test_az_kalsin_gerceklesmemis_eylem_yanlis_alarm_yok(self):
        metin = (
            "Tanık: Bu sabah otobüsü kaçırmadım.\n"
            "Tanık: Bu sabah otobüsü az kalsın kaçırıyordum."
        )
        s = analiz_et(metin, maskele_acik=False)
        self.assertEqual(s["kendi_ici"], [], "'az kalsın' gerçekleşmemiş eylemdir; çelişki sayılmamalı")

    def test_yorum_satiri_maske_sayacina_dahil_edilmez(self):
        metin = (
            "# Bu bir yorum satırıdır: 34 XYZ 999 ve TC 10000000146\n"
            "# Tarih: 2026-12-20\n"
            "Şüpheli: Dün saat 10:00'da evdeydim."
        )
        s = analiz_et(metin, maskele_acik=True)
        self.assertEqual(s["maske_sayac"], {}, "Yorum satırlarındaki örnek veriler maske sayacına girmemeli")
        self.assertEqual(s["cumleler"][0]["ifade_tarihi"], "2026-12-20")

    def test_varlik_ozeti_gunluk_kelime_kisi_sanilmaz(self):
        metin = (
            "Tanık: Merhaba, saat 21:00'de Ahmet Yılmaz'ı ve Selim'i parkta gördüm.\n"
            "Şüpheli (Ahmet Yılmaz): Benim arabam bozuktu. Arabam evin önündeydi. Bekarım, saat 21:00'de evdeydim."
        )
        s = analiz_et(metin, maskele_acik=False)
        kaynaklar = {k["konusmaci"]: k["kisiler"] for k in s["varlik_ozeti"]["kaynaklar"]}
        for yasak in ("Merhaba", "Benim", "Arabam", "Bekarım"):
            self.assertNotIn(yasak, kaynaklar["Şüpheli (Ahmet Yılmaz)"])
            self.assertNotIn(yasak, kaynaklar["Tanık"])
        self.assertIn("Selim", kaynaklar["Tanık"])
        self.assertIn("Ahmet Yılmaz", kaynaklar["Tanık"])
        self.assertIn("Ahmet Yılmaz", kaynaklar["Şüpheli (Ahmet Yılmaz)"])

    def test_saat_araligi_icinde_yakin_saat_degil(self):
        metin = (
            "Kamera Kaydı: 20.12.2026 saat 22.15'te şahıs markette görüldü.\n"
            "Şüpheli: 20.12.2026 saat 22.00 ile 23.00 arası evdeydim."
        )
        s = analiz_et(metin, maskele_acik=False)
        self.assertTrue(s["delil_ifade"])
        self.assertIn("saat aralığı içinde", s["delil_ifade"][0]["gerekce"])
        self.assertNotIn("yakın saatte", s["delil_ifade"][0]["gerekce"])

    def test_arayuz_port_hatasi_turkce_mesaj(self):
        proje = Path(__file__).parent
        r = subprocess.run(
            [sys.executable, str(proje / "arayuz.py"), "--port", "abc", "--no-browser"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("geçersiz port numarası", (r.stdout + r.stderr).lower())

        r2 = subprocess.run(
            [sys.executable, str(proje / "arayuz.py"), "--port"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertNotEqual(r2.returncode, 0)
        self.assertIn("port numarası gerektirir", (r2.stdout + r2.stderr).lower())

    def test_bilgi_tabani_telefon_kardes_evli_kurallari(self):
        s_tel = analiz_et(
            "Şüpheli: Telefonum hiç yok, yıllardır kullanmıyorum.\n"
            "Şüpheli: Dün akşam Ahmet'e WhatsApp'tan mesaj attım.",
            maskele_acik=False,
        )
        self.assertTrue(s_tel["kendi_ici"])

        s_kar = analiz_et(
            "Şüpheli: Benim kardeşim yok, tek çocuğum.\n"
            "Şüpheli: Dün akşam kardeşimle birlikte sinemaya gittik.",
            maskele_acik=False,
        )
        self.assertTrue(s_kar["kendi_ici"])

        s_evli = analiz_et(
            "Şüpheli: Bekarım, hiç evlenmedim.\n"
            "Şüpheli: Dün eşimle birlikte alışverişe çıktık.",
            maskele_acik=False,
        )
        self.assertTrue(s_evli["kendi_ici"])

    def test_varlik_ozeti_meydan_ve_ikamet_mekanlari(self):
        metin = (
            "PTS Kaydı: Dün saat 22:18'de 34 ABC 123 plakalı araç meydan çıkışından geçti.\n"
            "Şüpheli: Dün 20:00 ile 23:00 arası ikametimdeydim, ikametimden çıkmadım."
        )
        s = analiz_et(metin, maskele_acik=False)
        kaynaklar = {k["konusmaci"]: k["mekanlar"] for k in s["varlik_ozeti"]["kaynaklar"]}
        self.assertIn("meydan", kaynaklar["PTS Kaydı"])
        self.assertIn("ev", kaynaklar["Şüpheli"])

    def test_surum_24_tutarli(self):
        from boru_hatti import SURUM
        self.assertEqual(SURUM, "2.4.2")
        s = analiz_et("Şüpheli: Dün evdeydim.", maskele_acik=False)
        self.assertEqual(s["surum"], "2.4.2")

    def test_delil_ekfiilli_konum_marketteydi(self):
        metin = (
            "Kamera Kaydı: Dün saat 22:15'te şahıs marketteydi.\n"
            "Şüpheli: Dün saat 20:00 ile 23:00 arası evdeydim."
        )
        s = analiz_et(metin, maskele_acik=False)
        self.assertTrue(s["delil_ifade"], "Ek-fiilli 'marketteydi' delil satırı alibi çelişkisi üretmeli")
        self.assertIn("market", s["delil_ifade"][0]["gerekce"])
        self.assertIn("ev", s["delil_ifade"][0]["gerekce"])

    def test_saat_dakika_kisi_sayisi_sanilmaz(self):
        from celiski import iddialari_cikar
        for cumle in (
            "Dün saat 22:15'te şahıs marketteydi.",
            "Dün saat 21.15'te genç şahıs dışarı çıktı.",
            "Dün saat 15'te kişi olay yerindeydi.",
        ):
            ks = [i["deger"] for i in iddialari_cikar(cumle) if i.get("anahtar") == "kisi_sayisi"]
            self.assertEqual(ks, [], f"Saat ifadesi kişi sayısı sanılmamalı: {cumle} -> {ks}")

        # Gerçek kişi sayıları korunmalı
        ks_3 = [i["deger"] for i in iddialari_cikar("Dün saat 22:15'te 3 kişi bankaya girdi.") if i.get("anahtar") == "kisi_sayisi"]
        self.assertEqual(ks_3, ["3"])
        ks_15 = [i["deger"] for i in iddialari_cikar("Olay yerinde 15 kişi vardı.") if i.get("anahtar") == "kisi_sayisi"]
        self.assertEqual(ks_15, ["15"])

    def test_tarih_saat_satiri_konusmaci_sanilmaz_ve_coklu_baslik_ayrisir(self):
        metin = (
            "[ŞÜPHELİ - MURAT ŞAHİN - KOLLUK İFADE TUTANAĞI]\n"
            "Tarih: 10.10.2026\n"
            "Müşteki Burak Öz'ü hayatımda ilk kez burada gördüm, kendisini kesinlikle tanımıyorum.\n"
            "[ŞÜPHELİ - MURAT ŞAHİN - CUMHURİYET SAVCILIĞI EK İFADE TUTANAĞI]\n"
            "Tarih: 18.10.2026 Saat: 14:20\n"
            "Burak Öz'ü mahalleden simaen tanırım ama evine hiç girmedim, masadaki zarfa da dokunmadım.\n"
            "[ŞÜPHELİ - MURAT ŞAHİN - SULH CEZA HÂKİMLİĞİ SORGUSU]\n"
            "Tarih: 25.10.2026\n"
            "Burak Öz ile 2 yıldır ticari ilişkimiz var. Evine girip masadaki zarfı emanet olarak aldım."
        )
        s = analiz_et(metin, maskele_acik=False)
        konusmacilar = {c["konusmaci"] for c in s["cumleler"]}
        self.assertEqual(konusmacilar, {"Şüpheli (MURAT ŞAHİN)"})
        self.assertTrue(any(b["tur"] == "tanima_kaymasi" for b in s["kendi_ici"]))
        self.assertTrue(any(b["tur"] == "yer" for b in s["kendi_ici"]))

    def test_alkol_kapi_surucu_dijital_kripto_ve_alibi_celiskileri(self):
        m_alkol = (
            "[ŞÜPHELİ - KEMAL YILDIZ - İFADE TUTANAĞI]\n"
            "O akşam kesinlikle alkol almadım.\n"
            "[DELİL - ADLİ TIP / ALKOL RAPORU]\n"
            "Saat 22:45'te alınan kan örneğinde Kemal Yıldız'da 1,42 promil alkol tespit edilmiştir."
        )
        s1 = analiz_et(m_alkol, maskele_acik=False)
        self.assertTrue(any("alkol" in b["gerekce"] for b in s1["delil_ifade"]))

        m_kapi = (
            "[TANIK - FATMA ÖZTÜRK - İFADE TUTANAĞI]\n"
            "Olay yerine saat 22:30'da vardığımda dairenin giriş kapısı içeriden kilitliydi ve kilit sağlamdı.\n"
            "[DELİL - OLAY YERİ İNCELEME TUTANAĞI]\n"
            "Daire giriş kapısının kilit göbeğinin dışarıdan zorlanarak kırıldığı ve kapının açık vaziyette olduğu tespit edilmiştir."
        )
        s2 = analiz_et(m_kapi, maskele_acik=False)
        self.assertTrue(any("kapı/kilit" in b["gerekce"] for b in s2["delil_ifade"]))

        m_dijital = (
            "[ŞÜPHELİ - ZEYNEP AYDIN - İFADE TUTANAĞI]\n"
            "13.10.2026 günü saat 14:00'te telefonumu otobüste kaybettim. O saatten sonra kimseye mesaj atmadım.\n"
            "Kripto cüzdanım da hiç olmadı.\n"
            "[BİLİRKİŞİ RAPORU - DİJİTAL İNCELEME]\n"
            "13.10.2026 saat 16:15'te şüphelinin kendi telefon IMEI'si üzerinden 4 ayrı WhatsApp mesajı gönderildiği tespit edilmiştir.\n"
            "[DELİL - BANKA YAZIŞMASI]\n"
            "Zeynep Aydın adına kayıtlı aktif bir kripto borsası hesabı mevcuttur."
        )
        s3 = analiz_et(m_dijital, maskele_acik=False)
        self.assertTrue(any(b["tur"] == "delil_ifade_dijital" for b in s3["delil_ifade"]))
        self.assertTrue(any(b["tur"] == "delil_ifade_varlik" for b in s3["delil_ifade"]))

    def test_farkli_acik_tarih_ve_hipotetik_yanlis_alarm_yok(self):
        metin = (
            "[ŞÜPHELİ - KEMAL YILDIZ - İFADE TUTANAĞI]\n"
            "14.11.2026 günü saat 22:00'de evimde ailemle birlikteydim.\n"
            "15.11.2026 günü saat 22:00'de iş yerimde ofisteydim.\n"
            'Eşim bana saat 21:00\'de "Markete gideceğim, süt alacağım" dedi.\n'
            "Eğer olay yerinde olsaydım mutlaka kameralara yakalanırdım, zaten üzerimde ruhsatsız tabanca falan yoktu."
        )
        s = analiz_et(metin, maskele_acik=False)
        self.assertEqual(s["kendi_ici"], [])

    def test_ortuk_anlamsal_fiziksel_zarf_dil_hava_ve_yanlis_alarm(self):
        m_alci = (
            "[ŞÜPHELİ - TARIK AKSOY - İFADE TUTANAĞI]\n"
            "Geçen haftadan beri sağ kolum alçıda, parmaklarımı oynatamıyorum.\n"
            "Olay günü tutanağı sağ elimle imzaladım."
        )
        self.assertTrue(any(b["tur"] == "fiziksel_imkansizlik" for b in analiz_et(m_alci, maskele_acik=False)["kendi_ici"]))

        # Farklı taraf uzuv yanlış alarm vermemeli
        m_farkli_el = (
            "[ŞÜPHELİ - TARIK AKSOY - İFADE TUTANAĞI]\n"
            "Sağ kolum alçıda, kullanamıyorum.\n"
            "Tutanağı sol elimle imzaladım."
        )
        self.assertEqual(analiz_et(m_farkli_el, maskele_acik=False)["kendi_ici"], [])

        m_zarf = (
            "[ŞÜPHELİ - NİLÜFER KORKMAZ - İFADE TUTANAĞI]\n"
            "Masanın üzerindeki zarfa dokunmadım, ağzını açmadım.\n"
            "Zarfın içindeki kâğıdın mavi mürekkeple yazıldığını fark ettim."
        )
        self.assertTrue(any(b["tur"] == "onkosul_ihlali" for b in analiz_et(m_zarf, maskele_acik=False)["kendi_ici"]))

        m_dil = (
            "[ŞÜPHELİ - HAKAN ÖZDEMİR - İFADE TUTANAĞI]\n"
            "İngilizce bilmiyorum, tek kelime bile okuyup anlayamam.\n"
            "Gelen İngilizce sözleşmenin maddesini okudum ve onaylamadım."
        )
        self.assertTrue(any(b["tur"] == "dil_bilgisi_celiskisi" for b in analiz_et(m_dil, maskele_acik=False)["kendi_ici"]))

        m_hava = (
            "[TANIK - CANER TAŞ - İFADE TUTANAĞI]\n"
            "Tarih: 05.11.2026 Saat: 19:30\n"
            "Dışarıda şiddetli sağanak yağmur vardı, herkes sırılsıklam olmuştu.\n"
            "[ŞÜPHELİ - DENİZ POLAT - İFADE TUTANAĞI]\n"
            "Tarih: 05.11.2026 Saat: 19:30\n"
            "Aynı saatte hava tamamen açıktı, yerler kupkuruydu."
        )
        self.assertTrue(any(b["tur"] == "tanik_supheli_ortam" for b in analiz_et(m_hava, maskele_acik=False)["tanik_supheli"]))

        m_kontrol = (
            "[ŞÜPHELİ - KEREM YALÇIN - İFADE TUTANAĞI]\n"
            "Eskiden günde bir paket sigara içerdim ama üç yıldır ağzıma bile sürmüyorum.\n"
            "Raporun tamamını bitirmedim, yalnızca ilk taslağını hazırlayıp gönderdim.\n"
            "O akşam Mert beni üç kez aradı ama ben Mert'i hiç aramadım."
        )
        self.assertEqual(analiz_et(m_kontrol, maskele_acik=False)["kendi_ici"], [])


if __name__ == "__main__":
    unittest.main()
