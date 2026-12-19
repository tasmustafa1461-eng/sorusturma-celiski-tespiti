"""Konuşmacı zaman çizelgesi (v0.1.1'de ana koda bağlı; tespit yapmaz).

Tespit değildir, inceleme yardımıdır: her konuşmacının cümlelerini zamana göre
sıralar ve sistemin her cümleden ne anladığını (yer, eylem) yanına yazar.
İnceleyen kişi "dün akşam: kafe, ev, iş" gibi bir diziyi tek bakışta görür.
Aynı tablo hata ayıklamada da işe yarar: sistemin yanlış anladığı cümle hemen görünür.

Kullanım: python cizelge.py [konusma_dosyasi.txt]
"""
import os
import sys

from boru_hatti import metni_ayristir_uyarili
from celiski import iddialari_cikar
from duzeltme import duzeltme_isareti
from maskeleme import maskele
from on_isleme import dosya_oku
from zaman import siralama_anahtari, zaman_bul


def anlasilan(cumle):
    """Sistemin cümleden çıkardığı iddiaların kısa özeti: '+gör [ali]', 'yer: ev', '−çık'."""
    parca = []
    for i in iddialari_cikar(cumle):
        if i["tur"] == "yer":
            parca.append(("yer: " if i["olumlu"] else "yer değil: ") + i["anahtar"])
        elif i["tur"] == "eskal" and "deger" in i:
            parca.append(f'{i["anahtar"]}={i["deger"]}')
        else:
            isaret = "+" if i["olumlu"] else "−"
            baglam = f' [{", ".join(sorted(i["baglam"]))}]' if i["baglam"] else ""
            parca.append(f'{isaret}{i["anahtar"]}{baglam}')
    return "; ".join(parca) or "—"


def zaman_cizelgesi(konusma):
    kisiler = {}
    for s in konusma:
        z = zaman_bul(s["cumle"])
        kisiler.setdefault(s["konusmaci"], []).append({
            "sira": s["sira"], "cumle": s["cumle"], "zaman": z["metin"] or "belirtilmemiş",
            "anahtar": siralama_anahtari(z), "anlasilan": anlasilan(s["cumle"]),
            "duzeltme": duzeltme_isareti(s["cumle"]),
        })
    for liste in kisiler.values():
        liste.sort(key=lambda r: (r["anahtar"], r["sira"]))
    return kisiler


def main():
    if any(a in ("-h", "--help", "/?") for a in sys.argv[1:]):
        print(__doc__)
        return
    from on_isleme import kaynak_klasoru
    klasor = kaynak_klasoru()
    yol = sys.argv[1] if len(sys.argv) > 1 else os.path.join(klasor, "ornek_ifade.txt")
    if not os.path.isfile(yol):
        sys.exit(f"Hata: '{yol}' bulunamadı.")
    try:
        metin, uyari = dosya_oku(yol)
    except (ValueError, OSError) as e:
        sys.exit(f"Hata: {e}")
    if uyari:
        print(uyari)
    konusma, _, ayristirma_uyari = metni_ayristir_uyarili(maskele(metin)[0])
    for u in ayristirma_uyari:
        print(u)
    for kisi, satirlar in zaman_cizelgesi(konusma).items():
        print(f"=== {kisi} ===")
        for r in satirlar:
            not_ = f'  (düzeltme işareti: "{r["duzeltme"]}")' if r["duzeltme"] else ""
            print(f'{r["zaman"]:<16} #{r["sira"]:<3} {r["anlasilan"]:<24} "{r["cumle"]}"{not_}')
        print()
    print("Not: Çizelge bir tespit değildir. Zaman bağlamdan devralınmaz; "
          "'belirtilmemiş' satırlar herhangi bir zamana ait olabilir.")


if __name__ == "__main__":
    main()
