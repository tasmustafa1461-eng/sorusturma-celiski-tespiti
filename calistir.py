"""Kullanım:  python calistir.py [konusma_dosyasi.txt] [--maskesiz] [--ai]

Dosya biçimi: her satır 'Konuşmacı: cümle...'  ('#' ile başlayan satırlar yorumdur).
Kişisel numaralar (IBAN, kart, TC kimlik no, telefon, e-posta) işlemden ÖNCE maskelenir;
--maskesiz bunu kapatır.
--ai verilmediği sürece hiçbir şey bilgisayarın dışına gönderilmez; --ai verildiğinde
maskelenmiş metin Gemini API anlamsal katmanına gönderilir (GEMINI_API_KEY gerekir).
"""
import os
import sys

from anlamsal import anlamsal_analiz
from celiski import celiskileri_bul
from duzeltme import etiketle
from maskeleme import maskele
from on_isleme import dosya_oku, konusma_oku_ayrintili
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
    yol = argv[0] if argv else os.path.join(klasor, "ornek_ifade.txt")
    if not os.path.isfile(yol):
        sys.exit(f"Hata: '{yol}' bulunamadı.")

    metin, uyari = dosya_oku(yol)
    sayac = {}
    if not maskesiz:
        metin, sayac = maskele(metin)
    konusma, atlanan = konusma_oku_ayrintili(metin)

    print(f"Dosya: {os.path.basename(yol)} | {len(konusma)} cümle")
    if uyari:
        print(uyari)
    if sayac:
        print("Maskelenen kişisel veri: " + ", ".join(f"{k}={v}" for k, v in sayac.items()))
    if atlanan:
        print(f"Uyarı: {len(atlanan)} satır 'Konuşmacı: cümle' biçimine uymadığı için atlandı:")
        for no, satir in atlanan[:10]:
            print(f"   satır {no}: {satir[:70]}")
        if len(atlanan) > 10:
            print(f"   ... ve {len(atlanan) - 10} satır daha")

    tutarsizliklar = etiketle(celiskileri_bul(konusma))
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
