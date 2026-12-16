"""Kural tabanlı sistemi (ve isteğe bağlı çevrimdışı yerel LLM hibrit katmanını) etiketli veri setlerinde ölçer.

Kullanım:
  python degerlendir.py                                             (iki ölçüm de, varsayılan dosyalar)
  python degerlendir.py veri/celiski_veri_v1.csv                    (yalnız kural motoru çelişki ölçümü)
  python degerlendir.py veri/celiski_test_v5.csv --ai-yerel         (kural + yerel LLM hibrit ölçümü)
  python degerlendir.py veri/celiski_test_v5.csv --ai-yerel --ai-model qwen2.5:7b --ai-min-guc orta
  python degerlendir.py veri/celiski_test_v5.csv --ai-sadece        (yalnız yerel LLM ölçümü)
  python degerlendir.py --risk veri/risk_veri_v1.csv                (yalnız risk ölçümü)

Çelişki ölçümü. Sistem yalnızca 'tutarsızlık var / yok' der:
  etiket == 'celiski'             -> pozitif
  'tutarli', 'ilgisiz'            -> negatif
  'baglam_yetersiz'               -> ikili skora GİRMEZ, ayrı satırda raporlanır

Risk ölçümü cümle başınadır ve çelişki skoruyla karıştırılmaz.
'#' ile başlayan satırlar yorumdur.
"""
import csv
import os
import sys
from collections import defaultdict

from anlamsal import anlamsal_analiz
from celiski import celiskileri_bul
from risk import cumleyi_tara

KLASOR = os.path.dirname(os.path.abspath(__file__))
VARSAYILAN_CELISKI = os.path.join("veri", "celiski_veri_v1.csv")
VARSAYILAN_RISK = os.path.join("veri", "risk_veri_v1.csv")


def csv_oku(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        satirlar = [s for s in f if not s.lstrip().startswith("#")]
    return list(csv.DictReader(satirlar))


def tahmin_et(
    c1,
    c2,
    ai_yerel=False,
    ai_sadece=False,
    ai_model=None,
    ai_url=None,
    ai_min_guc="orta",
    ai_cagirici=None,
):
    """Tek cümle çifti için çelişki tahmini döndürür.

    Varsayılan çağrıda (kural motoru) `bool` döndürür; `ai_yerel` veya `ai_sadece`
    açıldığında dahili kullanım için `_tahmin_ayrintili` ile katman bilgisi de üretilir.
    """
    var, _, _ = _tahmin_ayrintili(
        c1,
        c2,
        ai_yerel=ai_yerel,
        ai_sadece=ai_sadece,
        ai_model=ai_model,
        ai_url=ai_url,
        ai_min_guc=ai_min_guc,
        ai_cagirici=ai_cagirici,
    )
    return var


def _tahmin_ayrintili(
    c1,
    c2,
    ai_yerel=False,
    ai_sadece=False,
    ai_model=None,
    ai_url=None,
    ai_min_guc="orta",
    ai_cagirici=None,
):
    """(tahmin: bool, kaynak: 'kural'|'ai'|'yok', hata: str|None) döndürür."""
    konusma = [
        {"sira": 1, "konusmaci": "K", "cumle": c1},
        {"sira": 2, "konusmaci": "K", "cumle": c2},
    ]
    if not ai_sadece and len(celiskileri_bul(konusma)) > 0:
        return True, "kural", None
    if ai_yerel or ai_sadece:
        try:
            sonuc = anlamsal_analiz(
                konusma,
                model=ai_model,
                cagirici=ai_cagirici,
                min_guc=ai_min_guc,
                capraz_dahil=False,
                saglayici="yerel",
                yerel_url=ai_url,
            )
            if sonuc.get("tutarsizliklar"):
                return True, "ai", None
            return False, "yok", None
        except Exception as e:
            return False, "yok", str(e)
    return False, "yok", None


def oran(a, b):
    return a / b if b else 0.0


def ikili_ozet(tp, fp, fn, tn):
    kesinlik, duyarlilik = oran(tp, tp + fp), oran(tp, tp + fn)
    f1 = oran(2 * kesinlik * duyarlilik, kesinlik + duyarlilik)
    return oran(tp + tn, tp + fp + fn + tn), kesinlik, duyarlilik, f1


def celiski_olc(
    yol,
    ayrintili=True,
    ai_yerel=False,
    ai_sadece=False,
    ai_model=None,
    ai_url=None,
    ai_min_guc="orta",
    ai_cagirici=None,
):
    satirlar = csv_oku(yol)
    tp = fp = tn = fn = 0
    kural_tp = ai_tp = ai_fp = ai_hata_sayisi = 0
    ilk_ai_hata = None
    kat = defaultdict(lambda: [0, 0, 0, 0])     # kategori -> [tp, fp, fn, tn]
    belirsiz = [0, 0]                           # [sistem 'var' dedi, toplam]
    hatalar = []
    for s in satirlar:
        tahmin, kaynak, hata = _tahmin_ayrintili(
            s["cumle_1"],
            s["cumle_2"],
            ai_yerel=ai_yerel,
            ai_sadece=ai_sadece,
            ai_model=ai_model,
            ai_url=ai_url,
            ai_min_guc=ai_min_guc,
            ai_cagirici=ai_cagirici,
        )
        if hata:
            ai_hata_sayisi += 1
            if ilk_ai_hata is None:
                ilk_ai_hata = hata
        if s["etiket"] == "baglam_yetersiz":
            belirsiz[0] += tahmin
            belirsiz[1] += 1
            continue
        gercek = s["etiket"] == "celiski"
        k = kat[s["kategori"]]
        if gercek and tahmin:
            tp += 1; k[0] += 1
            if kaynak == "kural":
                kural_tp += 1
            elif kaynak == "ai":
                ai_tp += 1
        elif not gercek and tahmin:
            fp += 1; k[1] += 1
            if kaynak == "ai":
                ai_fp += 1
            hatalar.append(("YANLIŞ ALARM", s))
        elif gercek and not tahmin:
            fn += 1; k[2] += 1
            hatalar.append(("KAÇIRILDI", s))
        else:
            tn += 1; k[3] += 1

    n = tp + fp + fn + tn
    dogruluk, kesinlik, duyarlilik, f1 = ikili_ozet(tp, fp, fn, tn)
    cogunluk = oran(max(tp + fn, tn + fp), n)
    kip_ek = " --ai-sadece" if ai_sadece else (" --ai-yerel" if ai_yerel else "")
    komut = f"python degerlendir.py {os.path.relpath(yol, KLASOR) if os.path.isabs(yol) else yol}{kip_ek}"
    kip_ad = "YALNIZ YEREL LLM" if ai_sadece else ("HİBRİT: KURAL + YEREL LLM" if ai_yerel else "KURAL MOTORU")

    print(f"=== ÇELİŞKİ ÖLÇÜMÜ ({kip_ad}) ===   (komut: {komut})")
    print(f"Veri: {os.path.basename(yol)} | {len(satirlar)} çift | ikili skorda {n} çift "
          f"(çelişki: {tp + fn}, çelişki değil: {tn + fp}) | bağlam yetersiz: {belirsiz[1]}\n")
    print(f"Doğruluk   : {dogruluk:.1%}   (her zaman çoğunluk sınıfını diyen sistem: {cogunluk:.1%})")
    print(f"Kesinlik   : {kesinlik:.1%}   ('var' dediklerinin kaçı gerçekten çelişki)")
    print(f"Duyarlılık : {duyarlilik:.1%}   (gerçek çelişkilerin kaçını yakaladı)")
    print(f"F1         : {f1:.1%}")
    print(f"\nKarışıklık: doğru yakalama={tp}, yanlış alarm={fp}, kaçırılan={fn}, doğru 'yok'={tn}")
    if ai_yerel or ai_sadece:
        print(
            f"Katman katkısı: kural yakalama={kural_tp} | yerel LLM ek yakalama={ai_tp} "
            f"| yerel LLM yanlış alarm={ai_fp} | AI eşiği={ai_min_guc} | AI hata={ai_hata_sayisi}"
        )
        if ilk_ai_hata:
            print(f"İlk AI hatası: {ilk_ai_hata.splitlines()[0]}")
    print(f"Bağlam yetersiz ({belirsiz[1]} çift, skora girmez): sistem {belirsiz[0]} tanesinde 'var' dedi")

    print("\nKategori bazında:")
    print(f"  {'kategori':15s} {'doğru':>7s} {'yakalama':>9s} {'y.alarm':>8s} {'kaçırılan':>10s} {'doğru yok':>10s}")
    for ad, (a, b, c, d) in sorted(kat.items()):
        t = a + b + c + d
        print(f"  {ad:15s} {a + d:>3d}/{t:<3d} {a:>9d} {b:>8d} {c:>10d} {d:>10d}")

    if ayrintili:
        print(f"\nHatalar ({len(hatalar)}):")
        for tur, s in hatalar:
            print(f"  [{tur}] #{s['id']} ({s['kategori']}, etiket={s['etiket']})")
            print(f"      1: {s['cumle_1']}")
            print(f"      2: {s['cumle_2']}")
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "belirsiz": belirsiz,
        "kural_tp": kural_tp,
        "ai_tp": ai_tp,
        "ai_fp": ai_fp,
        "ai_hata_sayisi": ai_hata_sayisi,
    }


def risk_olc(yol, ayrintili=True):
    satirlar = csv_oku(yol)
    komut = f"python degerlendir.py --risk {os.path.relpath(yol, KLASOR) if os.path.isabs(yol) else yol}"
    print(f"=== RİSK ÖLÇÜMÜ (cümle başına) ===   (komut: {komut})")
    pozitif = sum(s["riskli"] == "1" for s in satirlar)
    print(f"Veri: {os.path.basename(yol)} | {len(satirlar)} cümle | riskli: {pozitif}, "
          f"riskli değil: {len(satirlar) - pozitif}\n")
    sonuc = {}
    puanlar = [(s, cumleyi_tara(s["cumle"])[0]) for s in satirlar]
    for esik, ad in ((2, "puan >= 2 (ORTA ve üstü)"), (1, "puan >= 1 (herhangi bir kalıp)")):
        tp = fp = fn = tn = 0
        hatalar = []
        for s, p in puanlar:
            gercek, tahmin = s["riskli"] == "1", p >= esik
            if gercek and tahmin: tp += 1
            elif not gercek and tahmin: fp += 1; hatalar.append(("YANLIŞ ALARM", s, p))
            elif gercek: fn += 1; hatalar.append(("KAÇIRILDI", s, p))
            else: tn += 1
        dogruluk, kesinlik, duyarlilik, f1 = ikili_ozet(tp, fp, fn, tn)
        print(f"Eşik {ad}:")
        print(f"  Kesinlik {kesinlik:.1%} | Duyarlılık {duyarlilik:.1%} | F1 {f1:.1%} | Doğruluk {dogruluk:.1%}")
        print(f"  doğru yakalama={tp}, yanlış alarm={fp}, kaçırılan={fn}, doğru 'yok'={tn}")
        if ayrintili and hatalar:
            for tur, s, p in hatalar:
                print(f"    [{tur}] #{s['id']} puan={p} ({s['kategori']}): {s['cumle']}")
        print()
        sonuc[esik] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn}
    return sonuc


def _bayrak_al(argv, bayrak):
    if bayrak in argv:
        idx = argv.index(bayrak)
        if idx + 1 >= len(argv):
            sys.exit(f"Hata: {bayrak} seçeneği bir değer gerektirir.")
        return argv[idx + 1], argv[:idx] + argv[idx + 2:]
    return None, argv


def main(argv=None):
    os.chdir(KLASOR)
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("-h", "--help", "/?"):
        print(__doc__)
        return

    ai_yerel = "--ai-yerel" in argv
    ai_sadece = "--ai-sadece" in argv
    risk_modu = "--risk" in argv
    argv = [a for a in argv if a not in ("--ai-yerel", "--ai-sadece", "--risk")]

    ai_model, argv = _bayrak_al(argv, "--ai-model")
    ai_url, argv = _bayrak_al(argv, "--ai-url")
    ai_min_guc, argv = _bayrak_al(argv, "--ai-min-guc")
    ai_min_guc = (ai_min_guc or "orta").strip().lower()

    if risk_modu:
        risk_olc(argv[0] if argv else VARSAYILAN_RISK)
    elif not argv and not (ai_yerel or ai_sadece):
        celiski_olc(VARSAYILAN_CELISKI)
        print()
        risk_olc(VARSAYILAN_RISK)
    else:
        hedef = argv[0] if argv else VARSAYILAN_CELISKI
        celiski_olc(
            hedef,
            ai_yerel=ai_yerel,
            ai_sadece=ai_sadece,
            ai_model=ai_model,
            ai_url=ai_url,
            ai_min_guc=ai_min_guc,
        )
    print("Not: Veri setleri küçüktür ve kuralları yazan kişi (yapay zekâ) tarafından etiketlenmiştir; "
          "ölçüm bağımsız değildir. Bir iki örnek yüzdeleri çok oynatır. Sonuçlar kesin başarı ölçüsü değildir.")


if __name__ == "__main__":
    main()
