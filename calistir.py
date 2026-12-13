"""Kullanım:  python calistir.py [dosya1.txt dosya2.docx ...] [--maskesiz] [--ai]

Dosya biçimi: .txt veya .docx; her satır 'Konuşmacı: cümle...' veya çoklu dosyada çok satırlı paragraf.
Desteklenen roller: Şüpheli/Sanık, Görgü Tanığı/Tanık/Mağdur, Delil/Kamera/PTS/HTS/Kriminal.
Kişisel veriler (IBAN, kart, TC kimlik no, telefon, e-posta, plaka, adres) işlemden ÖNCE maskelenir;
--maskesiz bunu kapatır.
--ai verilmediği sürece hiçbir şey bilgisayarın dışına gönderilmez (gerçek soruşturma verilerinde
çevrimdışı saf Python kipini kullanın).
"""
import os
import sys

from anlamsal import anlamsal_analiz
from celiski import konusmaci_rolu, tum_celiskileri_bul, zaman_cizelgesi_olustur
from duzeltme import etiketle
from maskeleme import maskele
from on_isleme import coklu_dosya_oku, dosya_oku, konusma_oku_ayrintili, tutanak_oku
from risk import konusmayi_tara

NOT = ("Not: Bu çıktı delil değildir. Olası tutarsızlık, yalan anlamına gelmez; dürüst insanlar da "
       "çelişebilir ve kendi sözünü düzeltebilir. 'Eşleşme gücü' kalibre edilmiş bir olasılık değildir; "
       "yalnızca kuralın ne kadar çok koşulunun tuttuğunu gösterir. Karar insana aittir.")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    maskesiz = "--maskesiz" in argv
    ai_acik = "--ai" in argv
    argv = [a for a in argv if a not in ("--maskesiz", "--ai")]
    if argv and argv[0] in ("-h", "--help", "/?"):
        print(__doc__)
        return
    klasor = os.path.dirname(os.path.abspath(__file__))
    yollar = argv if argv else [os.path.join(klasor, "ornek_ifade.txt")]
    for yol in yollar:
        if not os.path.isfile(yol):
            sys.exit(f"Hata: '{yol}' bulunamadı.")

    sayac = {}
    atlanan = []
    uyarilar = []
    if len(yollar) == 1:
        metin, uyari = dosya_oku(yollar[0])
        if uyari:
            uyarilar.append(uyari)
        if not maskesiz:
            metin, sayac = maskele(metin)
        konusma, atlanan = konusma_oku_ayrintili(metin)
    else:
        konusma, uyarilar, sayac = coklu_dosya_oku(yollar, maskele_fn=None if maskesiz else maskele)

    dosya_ozet = ", ".join(os.path.basename(y) for y in yollar)
    print(f"Dosya: {dosya_ozet} | {len(konusma)} cümle")
    for u in uyarilar:
        print(u)
    if sayac:
        print("Maskelenen kişisel veri: " + ", ".join(f"{k}={v}" for k, v in sayac.items()))
    if atlanan:
        print(f"Uyarı: {len(atlanan)} satır 'Konuşmacı: cümle' biçimine uymadığı için atlandı:")
        for no, satir in atlanan[:10]:
            print(f"   satır {no}: {satir[:70]}")
        if len(atlanan) > 10:
            print(f"   ... ve {len(atlanan) - 10} satır daha")

    tum_bulgular = tum_celiskileri_bul(konusma)
    tutarsizliklar = etiketle(tum_bulgular["kendi_ici"])
    delil_bulgular = tum_bulgular["delil_ifade"]
    capraz_bulgular = tum_bulgular["capraz"]
    tanik_supheli_bulgular = tum_bulgular["tanik_supheli"]
    print(f"\n=== OLASI TUTARSIZLIKLAR ({len(tutarsizliklar)}) ===")
    if not tutarsizliklar:
        print("Olası tutarsızlık bulunamadı (bu, tutarsızlık olmadığı anlamına gelmez; "
              "yalnızca desteklenen kalıplara bakıldı).")
    for i, c in enumerate(tutarsizliklar, 1):
        print(f"\n{i}) {c['etiket'].upper()} | eşleşme gücü: {c['guc'].upper()}  [{c['konusmaci']}]")
        print(f"   #{c['ifade_a']['sira']}: \"{c['ifade_a']['cumle']}\"")
        print(f"   #{c['ifade_b']['sira']}: \"{c['ifade_b']['cumle']}\"")
        print(f"   Gerekçe: {c['gerekce']}")
    if tutarsizliklar:
        print("\n(Eşleşme gücü kalibre edilmiş bir olasılık değildir.)")

    roller = {konusmaci_rolu(s["konusmaci"]) for s in konusma}
    if delil_bulgular or ("delil" in roller and bool(roller & {"şüpheli", "tanık"})):
        print(f"\n=== DELİL ↔ İFADE ÇELİŞKİLERİ ({len(delil_bulgular)}) ===")
        if not delil_bulgular:
            print("Maddi deliller ile ifadeler arasında desteklenen kalıplarda çelişki bulunamadı.")
        for i, c in enumerate(delil_bulgular, 1):
            print(f"\n{i}) DELİL-İFADE ÇELİŞKİSİ | eşleşme gücü: {c['guc'].upper()}  [{c['konusmaci']}]")
            print(f"   #{c['ifade_a']['sira']} ({c['ifade_a']['konusmaci']}): \"{c['ifade_a']['cumle']}\"")
            print(f"   #{c['ifade_b']['sira']} ({c['ifade_b']['konusmaci']}): \"{c['ifade_b']['cumle']}\"")
            print(f"   Gerekçe: {c['gerekce']}")

    if tanik_supheli_bulgular or {"tanık", "şüpheli"}.issubset(roller):
        print(f"\n=== TANIK ↔ ŞÜPHELİ ÇELİŞKİLERİ ({len(tanik_supheli_bulgular)}) ===")
        if not tanik_supheli_bulgular:
            print("Tanık ile şüpheli arasında desteklenen kalıplarda çelişki bulunamadı.")
        for i, c in enumerate(tanik_supheli_bulgular, 1):
            print(f"\n{i}) TANIK-ŞÜPHELİ ÇELİŞKİSİ | eşleşme gücü: {c['guc'].upper()}  [{c['konusmaci']}]")
            print(f"   #{c['ifade_a']['sira']} ({c['ifade_a']['konusmaci']}): \"{c['ifade_a']['cumle']}\"")
            print(f"   #{c['ifade_b']['sira']} ({c['ifade_b']['konusmaci']}): \"{c['ifade_b']['cumle']}\"")
            print(f"   Gerekçe: {c['gerekce']}")

    konusmaci_sayisi = len({s["konusmaci"] for s in konusma})
    if capraz_bulgular or (konusmaci_sayisi >= 2 and not ({"tanık", "şüpheli"}.issubset(roller) or "delil" in roller)):
        print(f"\n=== ÇAPRAZ İFADE FARKLARI ({len(capraz_bulgular)}) ===")
        if not capraz_bulgular:
            print("Farklı konuşmacılar arasında desteklenen kalıplarda çapraz fark bulunamadı.")
        for i, c in enumerate(capraz_bulgular, 1):
            print(f"\n{i}) ÇAPRAZ BEYAN FARKI | eşleşme gücü: {c['guc'].upper()}  [{c['konusmaci']}]")
            print(f"   #{c['ifade_a']['sira']} ({c['ifade_a']['konusmaci']}): \"{c['ifade_a']['cumle']}\"")
            print(f"   #{c['ifade_b']['sira']} ({c['ifade_b']['konusmaci']}): \"{c['ifade_b']['cumle']}\"")
            print(f"   Gerekçe: {c['gerekce']}")

    cizelge = zaman_cizelgesi_olustur(konusma)
    if cizelge:
        print(f"\n=== ZAMAN ÇİZELGESİ ({len(cizelge)} kayıt) ===")
        for z in cizelge:
            dosya_not = f" [{z['kaynak_dosya']}]" if len(yollar) > 1 and z.get("kaynak_dosya") else ""
            print(f"   {z['zaman_metni']:>11} | #{z['sira']} [{z['konusmaci']}{dosya_not}]: {z['cumle']}")

    riskler = konusmayi_tara(konusma)
    print(f"\n=== RİSKLİ KALIPLAR ({len(riskler)} cümle) ===")
    if not riskler:
        print("Riskli kalıp bulunamadı.")
    for r in riskler:
        print(f"\n#{r['sira']} [{r['seviye']}] {r['konusmaci']}: \"{r['cumle']}\"")
        for ad, k in r["kaliplar"]:
            print(f"      ↳ {ad}: \"{k}\"")

    if ai_acik:
        print("\n=== YAPAY ZEKÂ (ANLAMSAL) ANALİZİ ===")
        if maskesiz:
            print("Uyarı: --maskesiz ve --ai birlikte kullanıldı; kişisel veriler maskelenmeden gönderiliyor.")
        try:
            ai_sonuc = anlamsal_analiz(konusma)
        except RuntimeError as e:
            print(f"Yapay zekâ katmanı çalıştırılamadı: {e}")
        else:
            ai_tut = ai_sonuc["tutarsizliklar"]
            ai_risk = ai_sonuc["riskler"]
            print(f"Model: {ai_sonuc['model']} | Olası tutarsızlık: {len(ai_tut)} | Riskli cümle: {len(ai_risk)}")
            if not ai_tut:
                print("Anlamsal tutarsızlık bulunamadı.")
            for i, c in enumerate(ai_tut, 1):
                print(f"\n{i}) {c['etiket'].upper()} | güç: {c['guc'].upper()}  [{c['konusmaci']}]")
                print(f"   #{c['ifade_a']['sira']}: \"{c['ifade_a']['cumle']}\"")
                print(f"   #{c['ifade_b']['sira']}: \"{c['ifade_b']['cumle']}\"")
                print(f"   Gerekçe: {c['gerekce']}")
            if ai_risk:
                print(f"\n-- Anlamsal Riskli Kalıplar ({len(ai_risk)}) --")
                for r in ai_risk:
                    print(f"\n#{r['sira']} [{r['seviye']}] {r['konusmaci']}: \"{r['cumle']}\"")
                    print(f"      ↳ {r['kategori']}: {r['neden']}")

    print(f"\n{NOT}")


if __name__ == "__main__":
    main()
