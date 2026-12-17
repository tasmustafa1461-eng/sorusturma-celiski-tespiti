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

    def test_env_dosyasindan_ayar_okur(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, ".env"), "w", encoding="utf-8") as f:
                f.write("# yorum\nYEREL_LLM_MODEL=gemma3:4b\n")
            self.assertEqual(anlamsal._env_dosyasindan_oku("YEREL_LLM_MODEL", d), "gemma3:4b")

    def test_bulut_saglayici_reddedilir(self):
        konusma = konusma_oku("Şüpheli: Evdeydim.\nŞüpheli: Evde değildim.")
        with self.assertRaises(ValueError):
            anlamsal.anlamsal_analiz(konusma, saglayici="gemini")
        with self.assertRaises(ValueError):
            anlamsal.anlamsal_analiz(konusma, saglayici="openai")

    def test_yerel_adres_dis_ag_reddedilir(self):
        self.assertEqual(anlamsal._yerel_adres_dogrula("http://127.0.0.1:11434/"), "http://127.0.0.1:11434")
        self.assertEqual(anlamsal._yerel_adres_dogrula("localhost:11434"), "http://localhost:11434")
        with self.assertRaises(ValueError):
            anlamsal._yerel_adres_dogrula("https://api.openai.com/v1")
        with self.assertRaises(ValueError):
            anlamsal._yerel_adres_dogrula("http://192.168.1.50:11434")

    def test_think_blogu_ve_metin_icindeki_json_cozulur(self):
        ham = (
            "<think>Önce cümleleri inceleyeyim...</think>\n"
            "Analiz sonucu aşağıdadır:\n"
            '{"tutarsizliklar": [{"sira_a": 1, "sira_b": 2, "guc": "yüksek", '
            '"gerekce": "Aynı saatte iki farklı yerde."}], "riskler": []}\n'
            "İyi çalışmalar."
        )
        konusma = konusma_oku("Şüpheli: Saat 21:00'de evdeydim.\nŞüpheli: Saat 21:00'de kafedeydim.")
        sonuc = anlamsal.anlamsal_analiz(
            konusma,
            saglayici="yerel",
            model="qwen3:8b",
            cagirici=lambda _: ham,
        )
        self.assertTrue(sonuc["cevrimdisi"])
        self.assertEqual(sonuc["saglayici"], "yerel")
        self.assertEqual(sonuc["model"], "qwen3:8b")
        self.assertEqual(len(sonuc["tutarsizliklar"]), 1)

    def test_turkce_model_onceligi_secilir(self):
        self.assertEqual(
            anlamsal._turkce_model_sec(["phi3:mini", "qwen2.5:7b", "gemma3:4b"]),
            "gemma3:4b",
        )
        self.assertEqual(
            anlamsal._turkce_model_sec(["phi3:mini", "qwen2.5:7b"]),
            "qwen2.5:7b",
        )
        self.assertEqual(anlamsal._turkce_model_sec(["ozel-model:latest"]), "ozel-model:latest")

    def test_sahte_yerel_ollama_sunucusu_ile_cevrimdisi_analiz(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        istek_kaydi = {}

        class SahteOllama(BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_GET(self):
                if self.path == "/api/tags":
                    govde = json.dumps({"models": [{"name": "gemma3:4b"}]}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(govde)

            def do_POST(self):
                uz = int(self.headers.get("Content-Length", "0"))
                istek_kaydi["yol"] = self.path
                istek_kaydi["govde"] = json.loads(self.rfile.read(uz).decode("utf-8"))
                yanit_json = json.dumps({
                    "tutarsizliklar": [{
                        "sira_a": 1,
                        "sira_b": 2,
                        "guc": "yüksek",
                        "gerekce": "Aynı anda dışarı çıkmadığını ve kafede olduğunu söylüyor.",
                    }],
                    "riskler": [],
                }, ensure_ascii=False)
                govde = json.dumps({"message": {"role": "assistant", "content": yanit_json}}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(govde)

        sunucu = HTTPServer(("127.0.0.1", 0), SahteOllama)
        port = sunucu.server_address[1]
        t = threading.Thread(target=sunucu.serve_forever, daemon=True)
        t.start()
        try:
            url = f"http://127.0.0.1:{port}"
            bilgi = anlamsal.yerel_modelleri_listele(url)
            self.assertTrue(bilgi["hazir"])
            self.assertEqual(bilgi["onerilen_model"], "gemma3:4b")

            konusma = konusma_oku("Şüpheli: Dün hiç dışarı çıkmadım.\nŞüpheli: Dün öğlen kafedeydim.")
            sonuc = anlamsal.anlamsal_analiz(konusma, saglayici="yerel", yerel_url=url)
            self.assertTrue(sonuc["cevrimdisi"])
            self.assertEqual(sonuc["model"], "gemma3:4b")
            self.assertEqual(len(sonuc["tutarsizliklar"]), 1)
            self.assertEqual(istek_kaydi["yol"], "/api/chat")
            self.assertEqual(istek_kaydi["govde"]["model"], "gemma3:4b")
            self.assertGreaterEqual(istek_kaydi["govde"]["options"]["num_ctx"], anlamsal.VARSAYILAN_NUM_CTX)
        finally:
            sunucu.shutdown()
            sunucu.server_close()

    def test_sahte_openai_uyumlu_yerel_sunucu_ile_cevrimdisi_analiz(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class SahteOpenAI(BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_POST(self):
                uz = int(self.headers.get("Content-Length", "0"))
                _ = self.rfile.read(uz)
                yanit_json = json.dumps({
                    "tutarsizliklar": [{
                        "sira_a": 1,
                        "sira_b": 2,
                        "guc": "orta",
                        "gerekce": "Kola içtiğini söyleyip gazozun tadından bahsediyor.",
                    }],
                    "riskler": [],
                }, ensure_ascii=False)
                govde = json.dumps({
                    "choices": [{"message": {"role": "assistant", "content": yanit_json}}]
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(govde)

        sunucu = HTTPServer(("127.0.0.1", 0), SahteOpenAI)
        port = sunucu.server_address[1]
        t = threading.Thread(target=sunucu.serve_forever, daemon=True)
        t.start()
        try:
            url = f"http://127.0.0.1:{port}/v1"
            konusma = konusma_oku("Kişi: Kafede kola içiyordum.\nKişi: Gazozun tadı çok güzeldi.")
            sonuc = anlamsal.anlamsal_analiz(
                konusma,
                saglayici="yerel",
                model="qwen2.5:7b",
                yerel_url=url,
            )
            self.assertTrue(sonuc["cevrimdisi"])
            self.assertEqual(sonuc["model"], "qwen2.5:7b")
            self.assertEqual(len(sonuc["tutarsizliklar"]), 1)
        finally:
            sunucu.shutdown()
            sunucu.server_close()

    def test_uzun_tutanak_parcalanir_ve_ortusen_bulgu_tekillestirilir(self):
        satirlar = "\n".join(f"Şüpheli: Satır {i} normal ifade cümlesidir." for i in range(1, 26))
        konusma = konusma_oku(satirlar)
        parcalar = anlamsal.konusma_parcala(konusma, maks_satir=10, ortusme=3, maks_karakter=9000)
        self.assertGreaterEqual(len(parcalar), 3)
        # Örtüşme kontrolü: 1. parçanın son 3 satırı 2. parçanın başında olmalı
        self.assertEqual([s["sira"] for s in parcalar[0][-3:]], [s["sira"] for s in parcalar[1][:3]])

        cagri_sayisi = [0]

        def sahte_parca_cagirici(metin):
            cagri_sayisi[0] += 1
            # Hem 1. hem 2. parçada ortak olan #8 ve #10 satırlarını farklı güçle döndür
            tut = []
            if "#8 [" in metin and "#10 [" in metin:
                guc = "orta" if cagri_sayisi[0] == 1 else "yüksek"
                tut.append({
                    "sira_a": 8,
                    "sira_b": 10,
                    "guc": guc,
                    "gerekce": "Örtüşen parçada aynı çelişki yakalandı.",
                })
            if "#20 [" in metin and "#22 [" in metin:
                tut.append({
                    "sira_a": 20,
                    "sira_b": 22,
                    "guc": "orta",
                    "gerekce": "Son parçadaki ayrı çelişki.",
                })
            return json.dumps({"tutarsizliklar": tut, "riskler": []}, ensure_ascii=False)

        sonuc = anlamsal.anlamsal_analiz(
            konusma,
            saglayici="yerel",
            cagirici=sahte_parca_cagirici,
            parca_maks_satir=10,
            parca_ortusme=3,
        )
        self.assertEqual(sonuc["parca_sayisi"], len(parcalar))
        self.assertEqual(len(sonuc["tutarsizliklar"]), 2)
        cift_8_10 = [t for t in sonuc["tutarsizliklar"] if t["ifade_a"]["sira"] == 8 and t["ifade_b"]["sira"] == 10]
        self.assertEqual(len(cift_8_10), 1)
        self.assertEqual(cift_8_10[0]["guc"], "yüksek")

    def test_boru_hatti_kural_ve_ai_tekillestirir_ve_zenginlestirir(self):
        import boru_hatti

        metin = (
            "Şüpheli: Dün evdeydim.\n"
            "Şüpheli: Dün evde değildim.\n"
            "Şüpheli: Paketi hiç açmadım.\n"
            "Şüpheli: Paketin içindekileri tek tek kontrol ettim.\n"
        )
        sahte_yanit = json.dumps({
            "tutarsizliklar": [
                {
                    "sira_a": 1,
                    "sira_b": 2,
                    "guc": "yüksek",
                    "gerekce": "Kural motorunun da yakaladığı yer çelişkisi.",
                },
                {
                    "sira_a": 3,
                    "sira_b": 4,
                    "guc": "yüksek",
                    "gerekce": "Paketi açmadan içindekileri kontrol etmek fiziksel olarak çelişkilidir.",
                },
            ],
            "riskler": [
                {
                    "sira": 4,
                    "seviye": "ORTA",
                    "kategori": "Anlamsal risk",
                    "neden": "Test amaçlı AI risk kaydı.",
                }
            ],
        }, ensure_ascii=False)

        sonuc = boru_hatti.analiz_et(
            metin,
            maskele_acik=False,
            ai_acik=True,
            ai_saglayici="yerel",
            ai_model="gemma3:4b",
            ai_cagirici=lambda _: sahte_yanit,
        )
        # #1 <-> #2 kural motorunda var, AI listesinde çift kart olmamalı; kural kartında ai_teyitli=True olmalı
        self.assertTrue(any(c.get("ai_teyitli") for c in sonuc["kendi_ici"]))
        self.assertEqual(sonuc["ai"]["tekillestirilen_sayisi"], 1)
        self.assertEqual(len(sonuc["ai"]["tutarsizliklar"]), 1)
        yeni_ai = sonuc["ai"]["tutarsizliklar"][0]
        self.assertEqual((yeni_ai["ifade_a"]["sira"], yeni_ai["ifade_b"]["sira"]), (3, 4))
        self.assertTrue(bool(yeni_ai.get("kart_id")))
        self.assertTrue(len(yeni_ai.get("takip_sorulari") or []) >= 1)

    def test_degerlendir_hibrit_ai_yerel_olcumu(self):
        import io
        from contextlib import redirect_stdout
        import degerlendir

        with tempfile.TemporaryDirectory() as d:
            csv_yol = os.path.join(d, "mini.csv")
            with open(csv_yol, "w", encoding="utf-8", newline="") as f:
                f.write("id,kategori,etiket,cumle_1,cumle_2\n")
                f.write("1,yer,celiski,Dün evdeydim.,Dün evde değildim.\n")
                f.write("2,anlamsal,celiski,Paketi hiç açmadım.,İçindekileri kontrol ettim.\n")
                f.write("3,tutarli,tutarli,Sabah kahve içtim.,Akşam yürüyüş yaptım.\n")

            def sahte_llm(metin):
                if "Paketi hiç açmadım" in metin:
                    return json.dumps({
                        "tutarsizliklar": [{
                            "sira_a": 1,
                            "sira_b": 2,
                            "guc": "yüksek",
                            "gerekce": "Paketi açmadan içindekiler kontrol edilemez.",
                        }],
                        "riskler": [],
                    }, ensure_ascii=False)
                return json.dumps({"tutarsizliklar": [], "riskler": []}, ensure_ascii=False)

            buf = io.StringIO()
            with redirect_stdout(buf):
                ozet = degerlendir.celiski_olc(csv_yol, ayrintili=False, ai_yerel=True, ai_cagirici=sahte_llm)
            self.assertEqual(ozet["tp"], 2)
            self.assertEqual(ozet["fp"], 0)
            self.assertEqual(ozet["fn"], 0)
            self.assertEqual(ozet["tn"], 1)
            self.assertEqual(ozet["kural_tp"], 1)
            self.assertEqual(ozet["ai_tp"], 1)
            self.assertIn("HİBRİT: KURAL + YEREL LLM", buf.getvalue())

    def test_html_rapor_ai_risk_cevrimdisi_ve_hata_gosterir(self):
        import boru_hatti
        from rapor_html import html_rapor_olustur

        metin = "Şüpheli: Dün evdeydim.\nŞüpheli: Dün evde değildim.\nŞüpheli: Paketi açmadım.\nŞüpheli: İçindekileri saydım."
        sahte_yanit = json.dumps({
            "tutarsizliklar": [
                {"sira_a": 1, "sira_b": 2, "guc": "yüksek", "gerekce": "Yer çelişkisi."},
                {"sira_a": 3, "sira_b": 4, "guc": "yüksek", "gerekce": "Paket açılmadan sayılamaz."},
            ],
            "riskler": [
                {"sira": 4, "seviye": "YÜKSEK", "kategori": "Baskı", "neden": "Anlamsal baskı işareti."}
            ],
        }, ensure_ascii=False)
        sonuc = boru_hatti.analiz_et(
            metin,
            maskele_acik=False,
            ai_acik=True,
            ai_saglayici="yerel",
            ai_model="gemma3:4b",
            ai_cagirici=lambda _: sahte_yanit,
        )
        html_cikti = html_rapor_olustur(sonuc)
        self.assertIn("Çevrimdışı Yerel", html_cikti)
        self.assertIn("AI TEYİTLİ", html_cikti)
        self.assertIn("Yapay Zekâ Anlamsal Riskli Kalıplar", html_cikti)
        self.assertIn("Anlamsal baskı işareti.", html_cikti)

        # ai_hata varsa rapora basılmalı
        sonuc_hata = boru_hatti.analiz_et(
            metin,
            maskele_acik=False,
            ai_acik=True,
            ai_saglayici="yerel",
            ai_cagirici=lambda _: (_ for _ in ()).throw(RuntimeError("Sunucu kapalı")),
        )
        html_hata = html_rapor_olustur(sonuc_hata)
        self.assertIn("Katman çalıştırılamadı", html_hata)
        self.assertIn("Sunucu kapalı", html_hata)

    def test_arayuz_yerel_llm_ozel_url_ve_guvenlik_siniri(self):
        import threading
        import urllib.parse
        import urllib.request
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import arayuz

        class SahteLMStudio(BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_GET(self):
                if self.path == "/v1/models":
                    govde = json.dumps({"data": [{"id": "qwen2.5-7b-instruct"}]}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(govde)

        sahte_llm = HTTPServer(("127.0.0.1", 0), SahteLMStudio)
        llm_port = sahte_llm.server_address[1]
        t_llm = threading.Thread(target=sahte_llm.serve_forever, daemon=True)
        t_llm.start()

        web_sunucu, web_port = arayuz.sunucu_olustur(port=0, deneme=1)
        t_web = threading.Thread(target=web_sunucu.serve_forever, daemon=True)
        t_web.start()
        try:
            ozel_url = f"http://127.0.0.1:{llm_port}/v1"
            q = urllib.parse.urlencode({"url": ozel_url})
            with urllib.request.urlopen(f"http://127.0.0.1:{web_port}/api/yerel_llm?{q}", timeout=3) as r:
                veri = json.loads(r.read().decode("utf-8"))
            self.assertTrue(veri["hazir"])
            self.assertEqual(veri["protokol"], "openai_uyumlu")
            self.assertEqual(veri["onerilen_model"], "qwen2.5-7b-instruct")

            q_dis = urllib.parse.urlencode({"url": "https://example.com/v1"})
            with urllib.request.urlopen(f"http://127.0.0.1:{web_port}/api/yerel_llm?{q_dis}", timeout=3) as r:
                veri_dis = json.loads(r.read().decode("utf-8"))
            self.assertFalse(veri_dis["hazir"])
            self.assertIn("güvenlik sınırı", veri_dis["hata"])
        finally:
            web_sunucu.shutdown()
            web_sunucu.server_close()
            sahte_llm.shutdown()
            sahte_llm.server_close()

    def test_zaman_ayrikligi_kilidi_farkli_zamanlari_eler_kapsamliyi_korur(self):
        # Kesin ayrık zamanlar elenmeli
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Dün aramadım.", "Bugün aradım."))
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Bu sabah kapıyı unuttum.", "Akşam kapıyı kilitledim."))
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Eskiden sigara içerdim.", "Artık içmiyorum."))
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Arabayı satmayı düşünüyorum.", "Arabayı henüz satmadım."))
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Toplantıya katılacağım.", "Dünkü toplantıya katılmadım."))
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Hafta sonu dışarı çıkmadım.", "Cuma akşamı dışarı çıktım."))
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Hafta içi spor yapmadım.", "Pazar sabahı spor yaptım."))
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Kargo henüz gelmedi.", "Kargo yarın gelecekmiş."))
        # Kapsayıcı/evrensel zaman belirteci ve saat aralığı korunmalı
        self.assertFalse(anlamsal._zamanlar_kesin_ayrik_mi("Dün bütün gün evden çıkmadım.", "Dün öğlen markete gittim."))
        self.assertFalse(anlamsal._zamanlar_kesin_ayrik_mi("Hayatımda hiç uçağa binmedim.", "Geçen yaz uçakla gittim."))
        self.assertFalse(anlamsal._zamanlar_kesin_ayrik_mi("Dün saat 22:00'de oradaydım.", "Dün 20:00 ile 23:00 arası evdeydim."))

    def test_morfolojik_ozne_ve_nesne_kilidi_calisir(self):
        # 1. kişi vs 3. kişi aynı fiil -> elenmeli
        self.assertTrue(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("Kadın dün markete gitti.", "Ben dün markete gitmedim."))
        self.assertTrue(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("Kardeşim beni aradı.", "Ben kardeşimi aramadım."))
        # Aynı fiil, zıt kutup, tamamen farklı nesneler -> elenmeli
        self.assertTrue(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("Kirayı yatırmadım.", "Faturayı yatırdım."))
        self.assertTrue(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("Telefonumu kaybettim.", "Cüzdanımı kaybetmedim."))
        # Aynı özne ve aynı nesne -> korunmalı
        self.assertFalse(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("Kirayı yatırdım.", "Kirayı yatırmadım."))
        self.assertFalse(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("O akşam hiç alkol içmedim.", "O akşam iki kadeh şarap içtim."))

    def test_ikinci_asama_dogrulama_tutarli_ve_belirsizi_eler(self):
        konusma = konusma_oku(
            "Kişi: Paketi açmadım.\n"
            "Kişi: Paketin içindekileri kontrol ettim."
        )
        pass1 = json.dumps({
            "tutarsizliklar": [{
                "sira_a": 1,
                "sira_b": 2,
                "guc": "yüksek",
                "gerekce": "Paketi açmadan içi kontrol edilemez.",
            }],
            "riskler": [],
        }, ensure_ascii=False)
        pass2_onay = json.dumps({"farkli_kisi_mi": False, "farkli_nesne_mi": False, "neden": "Fiziksel çelişki.", "sinif": "celiski"})
        pass2_ret = json.dumps({"farkli_kisi_mi": False, "farkli_nesne_mi": False, "neden": "Birlikte mümkün.", "sinif": "tutarli"})
        pass2_kisi = json.dumps({"farkli_kisi_mi": True, "farkli_nesne_mi": False, "neden": "Farklı kişi.", "sinif": "celiski"})

        s_onay = anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: pass1, dogrulama_cagirici=lambda _: pass2_onay)
        self.assertEqual(len(s_onay["tutarsizliklar"]), 1)

        s_ret = anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: pass1, dogrulama_cagirici=lambda _: pass2_ret)
        self.assertEqual(s_ret["tutarsizliklar"], [])

        s_kisi = anlamsal.anlamsal_analiz(konusma, cagirici=lambda _: pass1, dogrulama_cagirici=lambda _: pass2_kisi)
        self.assertEqual(s_kisi["tutarsizliklar"], [])

    def test_v207_yeni_yanlis_alarm_kalkanlari_ve_baglam_yetersiz(self):
        # Farklı yıl + "hiç" tuzağı elenmeli; "hayatımda hiç" korunmalı
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Bu yıl hiç tatile çıkmadım.", "Geçen yıl iki kez tatile çıktım."))
        self.assertFalse(anlamsal._zamanlar_kesin_ayrik_mi("Hayatımda hiç yurt dışına çıkmadım.", "İki yıl önce Münih'te fuara katıldım."))
        # Parça-bütün uyumlu çiftler elenmeli; ikisi de tamamı olan çelişki korunmalı
        self.assertTrue(anlamsal._parca_butun_uyumlu_mu("Borcun tamamını kapatmadım.", "Borcun ilk iki taksitini ödedim."))
        self.assertTrue(anlamsal._parca_butun_uyumlu_mu("Toplantının tamamına katılmadım.", "İlk on beş dakikasında salondaydım."))
        self.assertFalse(anlamsal._parca_butun_uyumlu_mu("Ödemenin tamamını elden nakit yaptım.", "Ödemenin tamamını kredi kartımla ödedim."))
        # Alt-nesne tamlaması: aynı baş-isim ama farklı niteleyici
        self.assertTrue(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("Dış kapıyı kilitledim.", "Balkon kapısını kilitlemedim."))
        self.assertFalse(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("Dün kapıyı kilitledim.", "Dün kapıyı kilitlemedim."))
        # Genel alışkanlık vs tekil istisna
        self.assertTrue(anlamsal._aliskanlik_vs_istisna_mi("Normalde gece geç yatmam.", "Dün gece iş yetiştirmek için geç yattım."))
        self.assertFalse(anlamsal._aliskanlik_vs_istisna_mi("Hiç geç yatmam.", "Dün gece geç yattım."))
        # Bağlam yetersiz: tahmin, belirsiz "O", olumlu geniş + olumsuz dar
        self.assertTrue(anlamsal._baglam_yetersiz_mi("Sanırım dün faturayı ödemedim.", "Dün faturayı ödedim."))
        self.assertTrue(anlamsal._baglam_yetersiz_mi("O dün belgeleri getirmedi.", "O dün belgeleri getirdi."))
        self.assertTrue(anlamsal._baglam_yetersiz_mi("Dün Mert'le görüştüm.", "Dün akşam Mert'le görüşmedim."))
        # İki kelimeli yazıyla saat ayrıklığı, ortak lokatif + farklı nesne, plan vs vazgeçme
        self.assertTrue(anlamsal._zamanlar_kesin_ayrik_mi("Saat on ikide bankadaydım.", "Saat on altıda noterdedim."))
        self.assertTrue(anlamsal._ayni_fiil_farkli_ozne_veya_nesne_mi("Kahvaltıda ekmek yemedim.", "Kahvaltıda peynir ve zeytin yedim."))
        self.assertTrue(anlamsal._plan_ve_vazgecme_mi("Evden çıkmayı planladım.", "Yağmur başlayınca vazgeçip evde kaldım."))

    def test_v207_kural_motoru_yeni_genel_yapilar(self):
        from celiski import celiskileri_bul

        ciftler = [
            ("Geçen ay Emre'ye elli bin lira havale ettim.", "Geçen ay Emre'ye hiç para havale etmedim."),
            ("Bu projede taşeron firmayla hiç çalışmadık.", "Bu projede taşeron firmayla geçen ay sözleşme imzalayıp çalıştık."),
            ("Dün gün boyu evden hiç çıkmadım.", "Dün öğleden sonra pazara gidip sebze aldım."),
            ("O gece evde tamamen yalnızdım.", "O gece ablam ve eniştem bizde misafir olarak kaldı."),
            ("Hiçbir derneğe ya da vakfa üye değilim.", "Üç yıldır yerel spor derneğinin yönetim kurulu üyesiyim."),
            ("Ödemenin tamamını elden nakit yaptım.", "Ödemenin tamamını kredi kartımla tek çekim olarak ödedim."),
            ("Sizi emniyet genel müdürlüğünden arıyorum.", "Ben bankanızın kart güvenlik merkezinden yetkiliyim."),
            ("Bu sigorta yenileme işlemi tamamen ücretsizdir.", "İşlemi onaylamak için dört bin lira işlem ücreti yatırmanız gerekiyor."),
            ("Telefonunuza gelen şifreyi bize söylemenize gerek yok.", "Güvenlik doğrulaması için şimdi gelen altı haneli kodu okuyun."),
        ]
        for c1, c2 in ciftler:
            k = [{"sira": 1, "konusmaci": "K", "cumle": c1}, {"sira": 2, "konusmaci": "K", "cumle": c2}]
            self.assertTrue(len(celiskileri_bul(k)) > 0, f"Kaçırıldı: {c1} | {c2}")

    def test_v208_edilgen_finansal_cikis_kurali(self):
        from celiski import celiskileri_bul

        pozitif = [
            (
                "Hesabınızdan herhangi bir para çıkışı olmadı.",
                "Hesabınızdan seksen bin lira yurt dışı hesabına aktarıldı.",
            ),
            (
                "Kartınızdan hiçbir harcama yapılmadı.",
                "Kartınızdan 12.500 TL tutarında harcama yapıldı.",
            ),
            (
                "Hesabımdan para çekilmedi.",
                "Hesabımdan beş bin lira ATM'den çekildi.",
            ),
            (
                "Kartımdan herhangi bir çekim gerçekleşmedi.",
                "Kartımdan üç bin lira tahsil edildi.",
            ),
        ]
        for c1, c2 in pozitif:
            k = [{"sira": 1, "konusmaci": "K", "cumle": c1}, {"sira": 2, "konusmaci": "K", "cumle": c2}]
            self.assertTrue(len(celiskileri_bul(k)) > 0, f"Kaçırıldı: {c1} | {c2}")

        negatif = [
            # Farklı kaynak türü (hesap vs kart)
            (
                "Hesabınızdan herhangi bir para çıkışı olmadı.",
                "Kartınızdan on bin lira harcama yapıldı.",
            ),
            # Farklı iyelik kişisi (hesabımdan vs hesabınızdan)
            (
                "Hesabımdan herhangi bir para çıkışı olmadı.",
                "Hesabınızdan yirmi bin lira aktarıldı.",
            ),
            # Farklı zaman
            (
                "Dün hesabınızdan para çıkışı olmadı.",
                "Bugün hesabınızdan beş bin lira çekildi.",
            ),
        ]
        for c1, c2 in negatif:
            k = [{"sira": 1, "konusmaci": "K", "cumle": c1}, {"sira": 2, "konusmaci": "K", "cumle": c2}]
            self.assertEqual(len(celiskileri_bul(k)), 0, f"Yanlış alarm: {c1} | {c2}")

    def test_v209_uyumlu_eylem_ve_kaynak_kalkanlari(self):
        # Elenmesi gereken uyumlu çiftler
        elenmeli = [
            ("Hesabınızdan herhangi bir para çıkışı olmadı.", "Kartınızdan beş bin lira harcama yapıldı."),
            ("Ona hiç borç vermedim.", "Ondan geçen ay borç aldım."),
            ("Dükkanı satmadım.", "Dükkanı kiraya verdim."),
            ("Tekne satın almadım.", "Hafta sonu için tekne kiraladım."),
            ("Bilgisayarı kapatmadım.", "Bilgisayarı uyku moduna aldım."),
            ("Telefonumu kapatmadım.", "Telefonumu sessize aldım."),
            ("Yemeği ben pişirmedim.", "Yemeği ben servis ettim."),
            ("Dün Selin'e kızmadım.", "Dün Selin'e biraz sitem ettim."),
            ("Müdür raporu onayladı.", "Muhasebe müdürü raporu onaylamadı."),
        ]
        for c1, c2 in elenmeli:
            self.assertTrue(
                anlamsal._deterministik_elensin_mi(c1, c2, farkli_konusmaci=False),
                f"Elenmeliydi: {c1} | {c2}",
            )

        # ASLA elenmemesi gereken gerçek çelişkiler
        elenmemeli = [
            ("Hesabınızdan herhangi bir para çıkışı olmadı.", "Hesabınızdan seksen bin lira aktarıldı."),
            ("Kartınızdan herhangi bir harcama yapılmadı.", "Kartınızdan kırk beş bin lira tahsil edildi."),
            ("Bankalara hiçbir borcum yok.", "Özel bir bankaya kredi borcum var."),
            ("Dün bütün gün cep telefonumu uçak modunda kapalı tuttum.", "Dün öğlen arkadaşımla telefonla görüntülü konuştum."),
        ]
        for c1, c2 in elenmemeli:
            self.assertFalse(
                anlamsal._deterministik_elensin_mi(c1, c2, farkli_konusmaci=False),
                f"Yanlışlıkla elendi: {c1} | {c2}",
            )


if __name__ == "__main__":
    unittest.main()
