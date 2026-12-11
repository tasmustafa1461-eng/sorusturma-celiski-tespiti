"""Kural tabanlı sistemi etiketli veri setlerinde ölçer.

Kullanım:
  python degerlendir.py                                   (iki ölçüm de, varsayılan dosyalar)
  python degerlendir.py veri/celiski_veri_v1.csv          (yalnız çelişki ölçümü)
  python degerlendir.py --risk veri/risk_veri_v1.csv      (yalnız risk ölçümü)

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

from celiski import celiskileri_bul
from risk import cumleyi_tara

KLASOR = os.path.dirname(os.path.abspath(__file__))
VARSAYILAN_CELISKI = os.path.join("veri", "celiski_veri_v1.csv")
VARSAYILAN_RISK = os.path.join("veri", "risk_veri_v1.csv")


def csv_oku(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        satirlar = [s for s in f if not s.lstrip().startswith("#")]
    return list(csv.DictReader(satirlar))


def tahmin_et(c1, c2):
    konusma = [
        {"sira": 1, "konusmaci": "K", "cumle": c1},
        {"sira": 2, "konusmaci": "K", "cumle": c2},
    ]
    return len(celiskileri_bul(konusma)) > 0


def oran(a, b):
    return a / b if b else 0.0


def ikili_ozet(tp, fp, fn, tn):
    kesinlik, duyarlilik = oran(tp, tp + fp), oran(tp, tp + fn)
    f1 = oran(2 * kesinlik * duyarlilik, kesinlik + duyarlilik)
    return oran(tp + tn, tp + fp + fn + tn), kesinlik, duyarlilik, f1


def celiski_olc(yol, ayrintili=True):
    satirlar = csv_oku(yol)
    tp = fp = tn = fn = 0
    kat = defaultdict(lambda: [0, 0, 0, 0])     # kategori -> [tp, fp, fn, tn]
    belirsiz = [0, 0]                           # [sistem 'var' dedi, toplam]
    hatalar = []
    for s in satirlar:
        tahmin = tahmin_et(s["cumle_1"], s["cumle_2"])
        if s["etiket"] == "baglam_yetersiz":
            belirsiz[0] += tahmin
            belirsiz[1] += 1
            continue
        gercek = s["etiket"] == "celiski"
        k = kat[s["kategori"]]
        if gercek and tahmin:
            tp += 1; k[0] += 1
        elif not gercek and tahmin:
            fp += 1; k[1] += 1
            hatalar.append(("YANLIŞ ALARM", s))
        elif gercek and not tahmin:
            fn += 1; k[2] += 1
            hatalar.append(("KAÇIRILDI", s))
        else:
            tn += 1; k[3] += 1

    n = tp + fp + fn + tn
    dogruluk, kesinlik, duyarlilik, f1 = ikili_ozet(tp, fp, fn, tn)
    cogunluk = oran(max(tp + fn, tn + fp), n)
    komut = f"python degerlendir.py {os.path.relpath(yol, KLASOR) if os.path.isabs(yol) else yol}"

    print(f"=== ÇELİŞKİ ÖLÇÜMÜ ===   (komut: {komut})")
    print(f"Veri: {os.path.basename(yol)} | {len(satirlar)} çift | ikili skorda {n} çift "
          f"(çelişki: {tp + fn}, çelişki değil: {tn + fp}) | bağlam yetersiz: {belirsiz[1]}\n")
    print(f"Doğruluk   : {dogruluk:.1%}   (her zaman çoğunluk sınıfını diyen sistem: {cogunluk:.1%})")
    print(f"Kesinlik   : {kesinlik:.1%}   ('var' dediklerinin kaçı gerçekten çelişki)")
    print(f"Duyarlılık : {duyarlilik:.1%}   (gerçek çelişkilerin kaçını yakaladı)")
    print(f"F1         : {f1:.1%}")
    print(f"\nKarışıklık: doğru yakalama={tp}, yanlış alarm={fp}, kaçırılan={fn}, doğru 'yok'={tn}")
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
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "belirsiz": belirsiz}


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


def main():
    os.chdir(KLASOR)
    argv = sys.argv[1:]
    if not argv:
        celiski_olc(VARSAYILAN_CELISKI)
        print()
        risk_olc(VARSAYILAN_RISK)
    elif argv[0] == "--risk":
        risk_olc(argv[1] if len(argv) > 1 else VARSAYILAN_RISK)
    else:
        celiski_olc(argv[0])
    print("Not: Veri setleri küçüktür ve kuralları yazan kişi (yapay zekâ) tarafından etiketlenmiştir; "
          "ölçüm bağımsız değildir. Bir iki örnek yüzdeleri çok oynatır. Sonuçlar kesin başarı ölçüsü değildir.")


if __name__ == "__main__":
    main()
