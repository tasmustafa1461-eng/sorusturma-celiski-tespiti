"""Kullanım:
    python calistir.py [dosya1.txt dosya2.docx dosya3.udf dosya4.pdf ...] [seçenekler]

Seçenekler:
    --maskesiz            Kişisel veri maskelemesini kapatır
    --kisi "Ad1,Ad2"      Belirtilen kişi adlarını [KİŞİ] olarak maskeler
    --html rapor.html     Tek başına açılabilir HTML çalışma raporu kaydeder
    --json sonuc.json     Yapılandırılmış JSON analiz çıktısı kaydeder
    --ai-yerel            Çevrimdışı yerel LLM (Ollama / OpenAI-uyumlu localhost — ağa çıkmaz)
    --ai-nli              Çevrimdışı NLI cross-encoder (mDeBERTa-v3 — opsiyonel torch/transformers)
    --ai-nli-capraz       NLI katmanında kontrollü çapraz konuşmacı (Delil/Tanık ↔ Şüpheli) taramasını açar
    --berturk             Çevrimdışı BERTurk ile riskli/masum referans örneği karşılaştırması yapar
    --bilge               Çevrimdışı BİLGE Embedding 1B ile son ifadeye konu bakımından benzer satırları listeler
    --ai-model <ad>       Yerel LLM veya NLI model adı (ör. gemma3:4b, qwen2.5:7b)
    --ai-url <url>        Yerel LLM adresi (varsayılan: http://127.0.0.1:11434)
    --ai-min-guc <seviye> AI güç eşiği: yüksek | orta | düşük (varsayılan: orta)
    --nli-esik <float>    NLI orta çelişki olasılık eşiği (varsayılan: 0.70)
    --nli-min-yon <float> NLI zayıf yön minimum çelişki eşiği (varsayılan: 0.40)

Desteklenen biçimler: .txt, .docx (Word), .udf (UYAP), .pdf (metin katmanlı).
Desteklenen roller: Şüpheli/Sanık, Görgü Tanığı/Tanık/Mağdur, Delil/Kamera/PTS/HTS/Kriminal.
Araç %100 çevrimdışıdır; hiçbir metin bilgisayarın dışına gönderilmez (--ai-yerel yalnız localhost, --ai-nli yerel çıkarım kullanır).
"""
import json
import os
import sys

from boru_hatti import UYARI_NOTU, dosyalari_analiz_et
from celiski import konusmaci_rolu
from rapor_html import html_rapor_olustur

NOT = UYARI_NOTU


def _bayrak_degeri(argv, bayrak):
    if bayrak in argv:
        idx = argv.index(bayrak)
        if idx + 1 >= len(argv):
            sys.exit(f"Hata: {bayrak} seçeneği bir değer gerektirir.")
        deger = argv[idx + 1]
        return deger, argv[:idx] + argv[idx + 2:]
    return None, argv


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    maskesiz = "--maskesiz" in argv
    if "--ai" in argv:
        sys.exit(
            "Hata: Bulut '--ai' seçeneği çevrimdışı gizlilik sınırı gereği kaldırıldı. "
            "Çevrimdışı yerel LLM için '--ai-yerel' veya NLI cross-encoder için '--ai-nli' kullanın."
        )
    ai_yerel = "--ai-yerel" in argv
    ai_nli = "--ai-nli" in argv
    nli_capraz = "--ai-nli-capraz" in argv
    berturk_acik = "--berturk" in argv
    bilge_acik = "--bilge" in argv
    if nli_capraz:
        ai_nli = True
    if ai_yerel and ai_nli:
        sys.exit("Hata: '--ai-yerel' ve '--ai-nli' birlikte verilemez; birini seçin.")
    ai_acik = ai_yerel or ai_nli
    ai_saglayici = "nli" if ai_nli else ("yerel" if ai_yerel else None)
    argv = [a for a in argv if a not in ("--maskesiz", "--ai-yerel", "--ai-nli", "--ai-nli-capraz", "--berturk", "--bilge")]

    kisi_adlari, argv = _bayrak_degeri(argv, "--kisi")
    html_yol, argv = _bayrak_degeri(argv, "--html")
    json_yol, argv = _bayrak_degeri(argv, "--json")
    ai_model, argv = _bayrak_degeri(argv, "--ai-model")
    ai_url, argv = _bayrak_degeri(argv, "--ai-url")
    ai_min_guc, argv = _bayrak_degeri(argv, "--ai-min-guc")
    nli_esik_ham, argv = _bayrak_degeri(argv, "--nli-esik")
    nli_min_yon_ham, argv = _bayrak_degeri(argv, "--nli-min-yon")
    if any(a in ("-h", "--help", "/?") for a in argv):
        print(__doc__)
        return

    ai_min_guc = (ai_min_guc or "orta").strip().lower()
    if ai_min_guc not in ("yüksek", "orta", "düşük"):
        sys.exit(f"Hata: --ai-min-guc 'yüksek', 'orta' veya 'düşük' olmalıdır (verilen: '{ai_min_guc}').")
    try:
        nli_esik = float(nli_esik_ham) if nli_esik_ham is not None else None
        nli_min_yon = float(nli_min_yon_ham) if nli_min_yon_ham is not None else None
    except ValueError:
        sys.exit("Hata: --nli-esik ve --nli-min-yon sayısal (ör. 0.70) olmalıdır.")
    for bayrak, deger in (("--nli-esik", nli_esik), ("--nli-min-yon", nli_min_yon)):
        if deger is not None and not (0.0 <= deger <= 1.0):
            sys.exit(f"Hata: {bayrak} 0.0 ile 1.0 arasında olmalıdır (verilen: {deger}).")
    if not ai_nli and (nli_esik is not None or nli_min_yon is not None):
        print(
            "Uyarı: --nli-esik / --nli-min-yon yalnızca --ai-nli ile birlikte etkilidir; yok sayıldı.",
            file=sys.stderr,
        )

    bilinmeyen = [a for a in argv if a.startswith("-")]
    if bilinmeyen:
        sys.exit(f"Hata: Bilinmeyen seçenek: '{bilinmeyen[0]}'. Kullanım için '--help' yazın.")

    from on_isleme import kaynak_klasoru
    klasor = kaynak_klasoru()
    yollar = argv if argv else [os.path.join(klasor, "ornek_ifade.txt")]
    desteklenen = (".txt", ".docx", ".udf", ".pdf")
    for yol in yollar:
        if not os.path.isfile(yol):
            sys.exit(f"Hata: '{yol}' bulunamadı.")
        alt = yol.lower()
        if alt.endswith(".doc"):
            sys.exit(
                f"Hata: '{os.path.basename(yol)}' eski Word (.doc) biçiminde; "
                "Word'de 'Farklı Kaydet' > .docx seçip yeniden deneyin."
            )
        if not alt.endswith(desteklenen):
            sys.exit(
                f"Hata: '{os.path.basename(yol)}' desteklenmeyen dosya türü. "
                "Desteklenenler: .txt, .docx, .udf, .pdf"
            )

    try:
        sonuc = dosyalari_analiz_et(
            yollar,
            maskele_acik=not maskesiz,
            ai_acik=ai_acik,
            kisi_adlari=kisi_adlari,
            ai_saglayici=ai_saglayici,
            ai_model=ai_model,
            ai_url=ai_url,
            ai_min_guc=ai_min_guc,
            ai_nli=ai_nli,
            nli_esik=nli_esik,
            nli_min_yon=nli_min_yon,
            nli_capraz=nli_capraz,
            berturk_acik=berturk_acik,
            bilge_acik=bilge_acik,
        )
    except (ValueError, OSError) as e:
        sys.exit(f"Hata: {e}")

    dosya_ozet = ", ".join(os.path.basename(y) for y in yollar)
    print(f"Dosya: {dosya_ozet} | {sonuc['cumle_sayisi']} cümle")
    if len(yollar) > 1:
        dagilim = {}
        for s in sonuc["cumleler"]:
            kd = s.get("kaynak_dosya", "?")
            dagilim[kd] = dagilim.get(kd, 0) + 1
        print("Çoklu dosya dağılımı: " + " | ".join(f"{k}={v} cümle" for k, v in dagilim.items()))
    for u in sonuc["uyarilar"]:
        print(u)
    if sonuc["maske_sayac"]:
        print("Maskelenen kişisel veri: " + ", ".join(f"{k}={v}" for k, v in sonuc["maske_sayac"].items()))
    if sonuc["atlanan"]:
        print(f"Uyarı: {len(sonuc['atlanan'])} satır 'Konuşmacı: cümle' biçimine uymadığı için atlandı:")
        for no, satir in sonuc["atlanan"][:10]:
            print(f"   satır {no}: {satir[:70]}")
        if len(sonuc["atlanan"]) > 10:
            print(f"   ... ve {len(sonuc['atlanan']) - 10} satır daha")

    tutarsizliklar = sonuc["kendi_ici"]
    delil_bulgular = sonuc["delil_ifade"]
    capraz_bulgular = sonuc["capraz"]
    tanik_supheli_bulgular = sonuc["tanik_supheli"]

    print(f"\n=== OLASI TUTARSIZLIKLAR ({len(tutarsizliklar)}) ===")
    if not tutarsizliklar:
        print("Olası tutarsızlık bulunamadı (bu, tutarsızlık olmadığı anlamına gelmez; "
              "yalnızca desteklenen kalıplara bakıldı).")
    for i, c in enumerate(tutarsizliklar, 1):
        print(f"\n{i}) {c['etiket'].upper()} | eşleşme gücü: {c['guc'].upper()}  [{c['konusmaci']}]")
        print(f"   #{c['ifade_a']['sira']}: \"{c['ifade_a']['cumle']}\"")
        print(f"   #{c['ifade_b']['sira']}: \"{c['ifade_b']['cumle']}\"")
        print(f"   Gerekçe: {c['gerekce']}")
        if c.get("takip_sorulari"):
            print(f"   Takip Sorusu: {c['takip_sorulari'][0]}")
    if tutarsizliklar:
        print("\n(Eşleşme gücü kalibre edilmiş bir olasılık değildir.)")

    roller = {konusmaci_rolu(s["konusmaci"]) for s in sonuc["cumleler"]}
    if delil_bulgular or ("delil" in roller and bool(roller & {"şüpheli", "tanık"})):
        print(f"\n=== DELİL ↔ İFADE ÇELİŞKİLERİ ({len(delil_bulgular)}) ===")
        if not delil_bulgular:
            print("Maddi deliller ile ifadeler arasında desteklenen kalıplarda çelişki bulunamadı.")
        for i, c in enumerate(delil_bulgular, 1):
            print(f"\n{i}) DELİL-İFADE ÇELİŞKİSİ | eşleşme gücü: {c['guc'].upper()}  [{c['konusmaci']}]")
            print(f"   #{c['ifade_a']['sira']} ({c['ifade_a']['konusmaci']}): \"{c['ifade_a']['cumle']}\"")
            print(f"   #{c['ifade_b']['sira']} ({c['ifade_b']['konusmaci']}): \"{c['ifade_b']['cumle']}\"")
            print(f"   Gerekçe: {c['gerekce']}")
            if c.get("takip_sorulari"):
                print(f"   Takip Sorusu: {c['takip_sorulari'][0]}")

    if tanik_supheli_bulgular or {"tanık", "şüpheli"}.issubset(roller):
        print(f"\n=== TANIK ↔ ŞÜPHELİ ÇELİŞKİLERİ ({len(tanik_supheli_bulgular)}) ===")
        if not tanik_supheli_bulgular:
            print("Tanık ile şüpheli arasında desteklenen kalıplarda çelişki bulunamadı.")
        for i, c in enumerate(tanik_supheli_bulgular, 1):
            print(f"\n{i}) TANIK-ŞÜPHELİ ÇELİŞKİSİ | eşleşme gücü: {c['guc'].upper()}  [{c['konusmaci']}]")
            print(f"   #{c['ifade_a']['sira']} ({c['ifade_a']['konusmaci']}): \"{c['ifade_a']['cumle']}\"")
            print(f"   #{c['ifade_b']['sira']} ({c['ifade_b']['konusmaci']}): \"{c['ifade_b']['cumle']}\"")
            print(f"   Gerekçe: {c['gerekce']}")
            if c.get("takip_sorulari"):
                print(f"   Takip Sorusu: {c['takip_sorulari'][0]}")

    konusmaci_sayisi = len({s["konusmaci"] for s in sonuc["cumleler"]})
    if capraz_bulgular or (konusmaci_sayisi >= 2 and not ({"tanık", "şüpheli"}.issubset(roller) or "delil" in roller)):
        print(f"\n=== ÇAPRAZ İFADE FARKLARI ({len(capraz_bulgular)}) ===")
        if not capraz_bulgular:
            print("Farklı konuşmacılar arasında desteklenen kalıplarda çapraz fark bulunamadı.")
        for i, c in enumerate(capraz_bulgular, 1):
            print(f"\n{i}) ÇAPRAZ BEYAN FARKI | eşleşme gücü: {c['guc'].upper()}  [{c['konusmaci']}]")
            print(f"   #{c['ifade_a']['sira']} ({c['ifade_a']['konusmaci']}): \"{c['ifade_a']['cumle']}\"")
            print(f"   #{c['ifade_b']['sira']} ({c['ifade_b']['konusmaci']}): \"{c['ifade_b']['cumle']}\"")
            print(f"   Gerekçe: {c['gerekce']}")

    if sonuc["ifade_farklari"]:
        print(f"\n=== ÖN İFADE ↔ EK İFADE FARKLARI ({len(sonuc['ifade_farklari'])}) ===")
        for f in sonuc["ifade_farklari"]:
            print(f"  [{f['konusmaci']}] {f['ilk_surum']} -> {f['sonraki_surum']}: "
                  f"değişen={len(f['degisen'])}, eklenen={len(f['eklenen'])}, çıkarılan={len(f['cikarilan'])}")

    cizelge = sonuc["zaman_cizelgesi"]
    if cizelge:
        print(f"\n=== ZAMAN ÇİZELGESİ ({len(cizelge)} kayıt) ===")
        for z in cizelge:
            dosya_not = f" [{z['kaynak_dosya']}]" if len(yollar) > 1 and z.get("kaynak_dosya") else ""
            print(f"   {z['zaman_metni']:>11} | #{z['sira']} [{z['konusmaci']}{dosya_not}]: {z['cumle']}")

    if sonuc["zaman_bosluklari"]:
        print(f"\n=== ZAMAN BOŞLUKLARI ({len(sonuc['zaman_bosluklari'])}) ===")
        for b in sonuc["zaman_bosluklari"]:
            tarih_on = f"[{b['tarih']}] " if b.get("tarih") else ""
            print(f"   {tarih_on}{b['baslangic']} – {b['bitis']} ({b['sure_metni']}) | {b['onceki_kayit']} -> {b['sonraki_kayit']}")

    riskler = sonuc["riskler"]
    print(f"\n=== RİSKLİ KALIPLAR ({len(riskler)} cümle) ===")
    if not riskler:
        print("Riskli kalıp bulunamadı.")
    for r in riskler:
        print(f"\n#{r['sira']} [{r['seviye']}] {r['konusmaci']}: \"{r['cumle']}\"")
        for ad, k in r["kaliplar"]:
            print(f"      ↳ {ad}: \"{k}\"")

    if ai_acik:
        if ai_nli:
            print("\n=== ÇEVRİMDIŞI NLI CROSS-ENCODER (ANLAMSAL) ANALİZİ ===")
            print("Gizlilik: Yerel çevrimdışı NLI cross-encoder aktif (ağa çıkmaz; çıkarım bu bilgisayarda yapılır).")
        else:
            print("\n=== ÇEVRİMDIŞI YEREL LLM (ANLAMSAL) ANALİZİ ===")
            print("Gizlilik: Yerel çevrimdışı mod aktif (yalnız localhost; veri bilgisayarın dışına çıkmaz).")
        if sonuc["ai_hata"]:
            print(f"Yapay zekâ katmanı çalıştırılamadı: {sonuc['ai_hata']}")
        elif sonuc["ai"]:
            ai_tut = sonuc["ai"]["tutarsizliklar"]
            ai_risk = sonuc["ai"]["riskler"]
            mod_etiket = "çevrimdışı/yerel" if sonuc["ai"].get("cevrimdisi") else "bulut"
            tekil = sonuc["ai"].get("tekillestirilen_sayisi", 0)
            tekil_not = f" | Kural motoruyla teyitli: {tekil}" if tekil else ""
            print(f"Model: {sonuc['ai']['model']} ({mod_etiket}) | Yeni AI bulgusu: {len(ai_tut)}{tekil_not} | Riskli cümle: {len(ai_risk)}")
            if not ai_tut:
                print("Kural motoruna ek anlamsal tutarsızlık bulunamadı.")
            for i, c in enumerate(ai_tut, 1):
                print(f"\n{i}) {c['etiket'].upper()} | güç: {c['guc'].upper()}  [{c['konusmaci']}]")
                print(f"   #{c['ifade_a']['sira']}: \"{c['ifade_a']['cumle']}\"")
                print(f"   #{c['ifade_b']['sira']}: \"{c['ifade_b']['cumle']}\"")
                print(f"   Gerekçe: {c['gerekce']}")
                if c.get("takip_sorulari"):
                    print(f"   Takip Sorusu: {c['takip_sorulari'][0]}")
            if ai_risk:
                print(f"\n-- Anlamsal Riskli Kalıplar ({len(ai_risk)}) --")
                for r in ai_risk:
                    print(f"\n#{r['sira']} [{r['seviye']}] {r['konusmaci']}: \"{r['cumle']}\"")
                    print(f"      ↳ {r['kategori']}: {r['neden']}")

    if berturk_acik:
        print("\n=== BERTurk · RİSK ÖRNEKLERİYLE KARŞILAŞTIRMA ===")
        print("Pozitif fark riskli örneğe daha yakın. Benzerlik bir olasılık veya karar değildir.")
        if sonuc.get("berturk_hata"):
            print(f"BERTurk katmanı çalıştırılamadı: {sonuc['berturk_hata']}")
        elif sonuc.get("berturk"):
            for k in sonuc["berturk"]["sonuclar"]:
                print(f"#{k['sira']} {k['cumle']}")
                if k["durum"] in ("uzun", "koruyucu"):
                    print(f"  {k['aciklama']}")
                else:
                    print(f"  Fark {k['fark']:+.3f} | Riskli örnek: {k['riskli_ornek']}\n  Masum örnek: {k['masum_ornek']}")

    if bilge_acik:
        if sonuc.get("bilge_hata"):
            print(f"\n=== BİLGE · BENZER İFADELER ===\nBİLGE katmanı çalıştırılamadı: {sonuc['bilge_hata']}")
        elif sonuc.get("bilge") and sonuc["bilge"].get("hedef"):
            h = sonuc["bilge"]["hedef"]
            print(f"\n=== BİLGE · #{h['sira']} İLE BENZER İFADELER ===")
            print(sonuc["bilge"]["not"])
            for b in sonuc["bilge"]["benzerler"]:
                print(f"{b['puan']:.3f} · #{b['sira']} [{b['konusmaci']}] {b['cumle']}")

    if html_yol:
        with open(html_yol, "w", encoding="utf-8") as f:
            f.write(html_rapor_olustur(sonuc, vaka_adi=dosya_ozet))
        print(f"\nHTML rapor kaydedildi: {html_yol}")
    if json_yol:
        with open(json_yol, "w", encoding="utf-8") as f:
            json.dump(sonuc, f, ensure_ascii=False, indent=2)
        print(f"JSON çıktı kaydedildi: {json_yol}")

    print(f"\n{NOT}")


if __name__ == "__main__":
    main()
