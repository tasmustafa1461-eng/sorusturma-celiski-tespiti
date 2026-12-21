"""v1.3 Soruşturma çalışma tezgâhı birim ve HTTP testleri (.udf, vaka farkı, takip soruları,
inceleme notları, ifade farkı, zaman boşlukları, varlık özeti ve temel zamir çözümleme)."""
import base64
import io
import json
import threading
import unittest
import urllib.request
import zipfile
from http.server import HTTPServer

import arayuz
from on_isleme import tutanak_oku, udf_metin_oku
from sorusturma_ek import (
    ifade_fark_analizi,
    varlik_iliski_ozeti,
    zamir_coz,
    zaman_bosluklari_bul,
)


def _sahte_udf_bytes(icerik_metni):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        xml = f'<?xml version="1.0" encoding="UTF-8"?><template><content><![CDATA[{icerik_metni}]]></content></template>'
        zf.writestr("content.xml", xml.encode("utf-8"))
    return buf.getvalue()


class TestV13Ozellikleri(unittest.TestCase):
    def test_uyap_udf_okuma_ve_hata(self):
        ham = _sahte_udf_bytes("Şüpheli: Dün saat 21:00'de evdeydim.\nGörgü Tanığı: Dün saat 21:00'de bankadaydı.")
        metin = udf_metin_oku(ham)
        self.assertIn("Şüpheli: Dün saat 21:00'de evdeydim.", metin)
        self.assertIn("Görgü Tanığı: Dün saat 21:00'de bankadaydı.", metin)

        with self.assertRaises(ValueError):
            udf_metin_oku(b"bu bir zip dosyasi degil")

    def test_takip_sorulari_ve_yeni_bulgu_farki(self):
        ilk = arayuz.analiz_et(arayuz.ORNEK_METIN, maskele_acik=True, ai_acik=False)
        self.assertTrue(ilk["delil_ifade"])
        for c in ilk["delil_ifade"]:
            self.assertTrue(c.get("kart_id"))
            self.assertTrue(c.get("takip_sorulari"))
            self.assertFalse(c.get("yeni_mi"))

        onceki_idler = [
            c["kart_id"]
            for kat in ("delil_ifade", "tanik_supheli", "capraz", "kendi_ici")
            for c in ilk[kat]
        ]
        # Yeni bir ifade ekleyip tekrar analiz edelim
        ekli_metin = arayuz.ORNEK_METIN + "\n\nŞüpheli: Dün saat 22:15'te bankadaydım."
        ikinci = arayuz.analiz_et(
            ekli_metin,
            maskele_acik=True,
            ai_acik=False,
            onceki_bulgu_idleri=onceki_idler,
        )
        self.assertGreater(ikinci["yeni_bulgu_sayisi"], 0)
        yeni_olanlar = [c for c in ikinci["kendi_ici"] if c.get("yeni_mi")]
        self.assertTrue(yeni_olanlar)

    def test_zamir_cozumleme_ve_belirsizlik_korumasi(self):
        metin = (
            "Tanık: Ahmet dün akşam parkta geldi.\n"
            "Onu hiç görmedim.\n"
            "O sırada yağmur yağıyordu."
        )
        konusma = tutanak_oku(metin)
        cozulmus, cozumler = zamir_coz(konusma)
        self.assertEqual(len(cozumler), 1)
        self.assertEqual(cozumler[0]["onceki_ad"], "Ahmet")
        self.assertIn("Ahmet'i", cozulmus[1]["cumle"])
        # "O sırada" kalıbı kişi zamiri olarak bozulmamalı
        self.assertEqual(cozulmus[2]["cumle"], "O sırada yağmur yağıyordu.")

        # İki farklı kişi adı varsa belirsizlikten dolayı çözümleme yapılmamalı
        belirsiz = tutanak_oku("Tanık: Ahmet ve Mehmet geldi.\nO kaçtı.")
        _, cz2 = zamir_coz(belirsiz)
        self.assertEqual(cz2, [])

    def test_on_ifade_ek_ifade_fark_analizi(self):
        metin = (
            "Şüpheli (Ön İfade): Dün akşam evdeydim. Tek başımaydım. Yanımda bıçak yoktu.\n"
            "Şüpheli (Ek İfade): Dün akşam kafedeydim. Arkadaşımla birlikteydim. Yanımda bıçak yoktu."
        )
        konusma = tutanak_oku(metin)
        farklar = ifade_fark_analizi(konusma)
        self.assertEqual(len(farklar), 1)
        f = farklar[0]
        self.assertEqual(f["konusmaci"], "Şüpheli")
        degisen_alanlar = [d["alan"] for d in f["degisen"]]
        self.assertIn("Refakat", degisen_alanlar)
        eklenen_alanlar = [e["alan"] for e in f["eklenen"]]
        self.assertIn("Yer: kafe", eklenen_alanlar)
        cikarilan_alanlar = [c["alan"] for c in f["cikarilan"]]
        self.assertIn("Yer: ev", cikarilan_alanlar)

    def test_zaman_bosluklari(self):
        cizelge = [
            {"sira": 1, "konusmaci": "Kamera", "zaman_metni": "19:00", "sira_saat": 19.0},
            {"sira": 2, "konusmaci": "PTS", "zaman_metni": "21:30", "sira_saat": 21.5},
            {"sira": 3, "konusmaci": "Tanık", "zaman_metni": "21:45", "sira_saat": 21.75},
        ]
        bosluklar = zaman_bosluklari_bul(cizelge, esik_saat=1.0)
        self.assertEqual(len(bosluklar), 1)
        self.assertEqual(bosluklar[0]["baslangic"], "19:00")
        self.assertEqual(bosluklar[0]["bitis"], "21:30")
        self.assertEqual(bosluklar[0]["sure_metni"], "2 saat 30 dk")

    def test_varlik_iliski_ozeti(self):
        konusma = tutanak_oku(
            "Kamera Kaydı: Saat 22:15'te 34 ABC 123 plakalı araç banka önünde görüldü.\n"
            "Görgü Tanığı: Saat 22:15'te 34 ABC 123 plakalı araç bankadan kaçtı."
        )
        ozet = varlik_iliski_ozeti(konusma)
        self.assertEqual(len(ozet["kaynaklar"]), 2)
        ortak_degerler = {(o["tur"], o["deger"]) for o in ozet["ortak_baglar"]}
        self.assertIn(("Mekân", "banka"), ortak_degerler)
        self.assertIn(("Plaka", "34 ABC 123"), ortak_degerler)
        self.assertIn(("Saat", "22:15"), ortak_degerler)

    def test_html_rapor_notlar_ve_http_udf(self):
        sonuc = arayuz.analiz_et(arayuz.ORNEK_METIN, maskele_acik=True, ai_acik=False)
        ilk_id = sonuc["delil_ifade"][0]["kart_id"]
        notlar = {ilk_id: {"durum": "onemli", "not": "HTS kaydıyla teyit edilecek"}}
        rapor = arayuz.html_rapor_olustur(sonuc, notlar=notlar)
        self.assertIn("ÖNEMLİ", rapor)
        self.assertIn("HTS kaydıyla teyit edilecek", rapor)
        self.assertIn("Doğrulama / Takip Sorusu Önerisi", rapor)
        self.assertIn("Kişi / Plaka / Mekân İlişki Özeti", rapor)

        # HTTP /api/dosya_oku (.udf) testi
        sunucu = HTTPServer(("127.0.0.1", 0), arayuz.ArayuzIsleyici)
        port = sunucu.server_address[1]
        t = threading.Thread(target=sunucu.serve_forever, daemon=True)
        t.start()
        try:
            udf_ham = _sahte_udf_bytes("Kamera Kaydı: Dün saat 22:15'te banka önündeydi.")
            istek = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/dosya_oku",
                data=json.dumps({"ad": "tutanak.udf", "b64": base64.b64encode(udf_ham).decode("ascii")}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-CSRF-Token": arayuz.CSRF_TOKEN},
                method="POST",
            )
            with urllib.request.urlopen(istek, timeout=5) as r:
                self.assertEqual(r.status, 200)
                cevap = json.loads(r.read().decode("utf-8"))
                self.assertIn("Kamera Kaydı", cevap["metin"])
        finally:
            sunucu.shutdown()
            sunucu.server_close()


if __name__ == "__main__":
    unittest.main()
