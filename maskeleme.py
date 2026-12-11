"""Kişisel veri maskeleme (v0.1.1: calistir.py'de varsayılan olarak açık).

Gerçek bir döküm üzerinde çalışmadan ÖNCE çalıştırılır. Bilgisayarında çalışır,
hiçbir yere bir şey göndermez. Şunları etiketle değiştirir:
  IBAN -> [IBAN], kart numarası (Luhn kontrollü) -> [KART],
  TC kimlik no (kontrol haneli) -> [TCKN], telefon -> [TELEFON], e-posta -> [E-POSTA]

Bilinen sınır: kişi adlarını (Ali, Veli) maskelemez; bunun için ad tanıma gerekir.

Kullanım: python maskeleme.py girdi.txt cikti.txt
"""
import re
import sys

from on_isleme import dosya_oku

IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE)
KART = re.compile(r"(?<!\d)(?:\d{4}[\s-]?){3}\d{4}(?!\d)")
TCKN = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
TELEFON = re.compile(r"(?<![\d+])(?:\+90[\s-]?|0)?\(?[2-5]\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
EPOSTA = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")


def luhn_gecerli(numara):
    rakamlar = [int(c) for c in numara if c.isdigit()][::-1]
    toplam = 0
    for i, d in enumerate(rakamlar):
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        toplam += d
    return toplam % 10 == 0


def tckn_gecerli(n):
    d = [int(c) for c in n]
    if len(d) != 11 or d[0] == 0:
        return False
    on = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    return d[9] == on and d[10] == sum(d[:10]) % 10


def maskele(metin):
    """Döndürür: (maskelenmiş metin, {etiket: adet})."""
    sayac = {}

    def degistir(desen, etiket, kontrol=None):
        nonlocal metin

        def f(m):
            if kontrol and not kontrol(m.group(0)):
                return m.group(0)
            sayac[etiket] = sayac.get(etiket, 0) + 1
            return f"[{etiket}]"
        metin = desen.sub(f, metin)

    # Sıra önemli: uzun ve kontrollü desenler önce.
    degistir(IBAN, "IBAN")
    degistir(EPOSTA, "E-POSTA")
    degistir(KART, "KART", luhn_gecerli)
    degistir(TCKN, "TCKN", tckn_gecerli)
    degistir(TELEFON, "TELEFON")
    return metin, sayac


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    metin, uyari = dosya_oku(sys.argv[1])
    if uyari:
        print(uyari)
    metin, sayac = maskele(metin)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(metin)
    print("Maskelenen:", ", ".join(f"{k}={v}" for k, v in sayac.items()) or "hiçbir şey")


if __name__ == "__main__":
    main()
