"""Anlamsal yapay zekâ katmanı birim testleri (ağ çağrısı olmadan çalışır)."""
import json
import os
import tempfile
import unittest

import anlamsal
from on_isleme import konusma_oku


class TestAnlamsalKatman(unittest.TestCase):
    def test_konusma_metni_numarali_hazirlanir(self):
        konusma = konusma_oku("Kişi: Dün dışarıdaydım.\nKişi: Dün hiç çıkmadım.")
        metin = anlamsal.konusma_metni_hazirla(konusma)
        self.assertIn("#1 [Kişi]: Dün dışarıdaydım.", metin)
        self.assertIn("#2 [Kişi]: Dün hiç çıkmadım.", metin)

    def test_sahte_model_tutarsizlik_ve_risk_cozumler(self):
        konusma = konusma_oku(
            "Kişi: Bugün okula gittim ve derse girdim.\n"
            "Kişi: Bu esnada internet kafede oyun oynarken kola içiyordum.\n"
            "Kişi: Gazozun tadı çok lezzetliydi."
        )
        sahte_yanit = json.dumps({
            "tutarsizliklar": [
                {
                    "sira_a": 1,
                    "sira_b": 2,
                    "konusmaci": "Kişi",
                    "etiket": "olası tutarsızlık",
                    "guc": "yüksek",
                    "gerekce": "Aynı anda hem okulda derste hem internet kafede olunamaz.",
                },
                {
                    "sira_a": 2,
                    "sira_b": 3,
                    "konusmaci": "Kişi",
                    "etiket": "olası tutarsızlık",
                    "guc": "orta",
                    "gerekce": "Önce kola içtiğini söyleyip devamında gazozun tadından söz ediyor.",
                },
            ],
            "riskler": [],
        }, ensure_ascii=False)

        sonuc = anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: sahte_yanit)
        self.assertEqual(len(sonuc["tutarsizliklar"]), 2)
        self.assertEqual(sonuc["tutarsizliklar"][0]["ifade_a"]["sira"], 1)
        self.assertEqual(sonuc["tutarsizliklar"][0]["ifade_b"]["sira"], 2)
        self.assertEqual(sonuc["tutarsizliklar"][0]["kaynak"], "yapay_zeka")
        self.assertEqual(sonuc["riskler"], [])

    def test_capraz_tanik_beyan_farki_cozumlenir(self):
        konusma = konusma_oku(
            "tanık1: 4 kişiydiler, mavi araba ile kaçtılar.\n"
            "tanık2: 2 kişiydiler, siyah motorla kaçtılar."
        )
        sahte_yanit = json.dumps({
            "tutarsizliklar": [
                {
                    "sira_a": 1,
                    "sira_b": 2,
                    "etiket": "çapraz beyan farkı",
                    "guc": "yüksek",
                    "gerekce": "Kişi sayısı farklı: tanık1 4, tanık2 2 kişi diyor.",
                },
                {
                    "sira_a": 1,
                    "sira_b": 2,
                    "etiket": "çapraz beyan farkı",
                    "guc": "yüksek",
                    "gerekce": "Araç farklı: tanık1 mavi araba, tanık2 siyah motor diyor.",
                },
            ],
            "riskler": [],
        }, ensure_ascii=False)
        sonuc = anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: sahte_yanit)
        self.assertEqual(len(sonuc["tutarsizliklar"]), 2)
        self.assertEqual(sonuc["tutarsizliklar"][0]["konusmaci"], "tanık1 ↔ tanık2")
        self.assertEqual(sonuc["tutarsizliklar"][0]["etiket"], "çapraz beyan farkı")

    def test_tanik_supheli_etiketi_atanir(self):
        konusma = konusma_oku(
            "Görgü Tanığı: Dün saat 22:00'de onu bankanın önünde gördüm.\n"
            "Şüpheli: Dün 20:00 ile 23:00 arası evdeydim."
        )
        sahte_yanit = json.dumps({
            "tutarsizliklar": [
                {
                    "sira_a": 1,
                    "sira_b": 2,
                    "etiket": "tanık-şüpheli çelişkisi",
                    "guc": "yüksek",
                    "gerekce": "Tanık şüpheliyi 22:00'de banka önünde gördüğünü söylerken şüpheli evde olduğunu söylüyor.",
                },
            ],
            "riskler": [],
        }, ensure_ascii=False)
        sonuc = anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: sahte_yanit)
        self.assertEqual(len(sonuc["tutarsizliklar"]), 1)
        self.assertEqual(sonuc["tutarsizliklar"][0]["konusmaci"], "Görgü Tanığı ↔ Şüpheli")
        self.assertEqual(sonuc["tutarsizliklar"][0]["etiket"], "tanık-şüpheli çelişkisi")

    def test_farkli_konusmaci_kapaliysa_ve_gecersiz_satir_elenir(self):
        konusma = konusma_oku("Ali: Evdeydim.\nVeli: Evde değildim.")
        sahte_yanit = json.dumps({
            "tutarsizliklar": [
                {"sira_a": 1, "sira_b": 2, "gerekce": "Farklı konuşmacılar elenmeli"},
                {"sira_a": 1, "sira_b": 99, "gerekce": "Olmayan satır elenmeli"},
                {"sira_a": 1, "sira_b": 1, "gerekce": "Aynı satır elenmeli"},
            ],
            "riskler": [
                {"sira": 99, "seviye": "YÜKSEK", "neden": "Olmayan satır elenmeli"},
            ],
        }, ensure_ascii=False)

        sonuc = anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: sahte_yanit, capraz_dahil=False)
        self.assertEqual(sonuc["tutarsizliklar"], [])
        self.assertEqual(sonuc["riskler"], [])

    def test_kod_blogu_sarili_json_cozulur(self):
        konusma = konusma_oku("Arayan: Savcılıktan arıyorum, hemen kodu söyleyin.")
        sahte_yanit = '```json\n{"tutarsizliklar": [], "riskler": [{"sira": 1, "seviye": "YÜKSEK", "kategori": "Otorite taklidi", "neden": "Savcılık adına kod isteniyor."}]}\n```'
        sonuc = anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: sahte_yanit)
        self.assertEqual(len(sonuc["riskler"]), 1)
        self.assertEqual(sonuc["riskler"][0]["seviye"], "YÜKSEK")

    def test_dusuk_guclu_bulgu_varsayilan_olarak_elenir(self):
        konusma = konusma_oku("Kişi: Hocam yüksek puan verdi.\nKişi: Oyundaki bölümü geçemedim.")
        sahte_yanit = json.dumps({
            "tutarsizliklar": [
                {"sira_a": 1, "sira_b": 2, "guc": "düşük", "gerekce": "Farklı konuya geçiş."},
            ],
            "riskler": [],
        }, ensure_ascii=False)
        self.assertEqual(anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: sahte_yanit)["tutarsizliklar"], [])
        self.assertEqual(
            len(anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: sahte_yanit, min_guc="düşük")["tutarsizliklar"]),
            1,
        )

    def test_env_dosyasindan_anahtar_okur(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, ".env"), "w", encoding="utf-8") as f:
                f.write("# yorum\nGEMINI_API_KEY=test-anahtar-123\n")
            self.assertEqual(anlamsal._env_dosyasindan_oku("GEMINI_API_KEY", d), "test-anahtar-123")


if __name__ == "__main__":
    unittest.main()
