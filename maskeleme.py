"""Kişisel veri maskeleme (v0.1.1: calistir.py'de varsayılan olarak açık).

Gerçek bir döküm üzerinde çalışmadan ÖNCE çalıştırılır. Bilgisayarında çalışır,
hiçbir yere bir şey göndermez. Şunları etiketle değiştirir:
  IBAN -> [IBAN], kart numarası (Luhn kontrollü) -> [KART],
  TC kimlik no (kontrol haneli) -> [TCKN], telefon -> [TELEFON], e-posta -> [E-POSTA],
  araç plakası -> [PLAKA], açık adres -> [ADRES]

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
# Türk araç plakası: 01-81 il kodu + 1-3 büyük harf + 2-4 rakam (örn. 34 ABC 123, 06 A 1234)
PLAKA = re.compile(r"\b(?:0[1-9]|[1-7]\d|8[01])\s?[A-Z]{1,3}\s?\d{2,4}\b")
# Açık adres parçası: büyük harfle başlayan "... Mahallesi ... Sokak/Cadde ... No: 12"
ADRES = re.compile(
    r"\b(?:[A-ZÇĞİÖŞÜ][a-zçğıöşü0-9]+\s+){1,3}"
    r"(?:Mahallesi|Mah\.|Caddesi|Cad\.|Bulvarı|Blv\.|Sokağı|Sokak|Sok\.|Sk\.)"
    r"(?:[\s,]+(?:[A-ZÇĞİÖŞÜ][a-zçğıöşü0-9]+\s+){0,3}"
    r"(?:Caddesi|Cad\.|Bulvarı|Blv\.|Sokağı|Sokak|Sok\.|Sk\.|Apt\.|Apartmanı|Sitesi))*"
    r"(?:[\s,]+(?:No|Nu|Daire|Kat|D)\.?\s*:?\s*\d+(?:/\d+)?)*"
)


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


def maskele(metin, kisi_adlari=None):
    """Döndürür: (maskelenmiş metin, {etiket: adet}).
    kisi_adlari verilirse (ör. ['Ahmet', 'Yılmaz']) bu adlar ekleriyle birlikte [KİŞİ] yapılır."""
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
    degistir(PLAKA, "PLAKA")
    degistir(ADRES, "ADRES")
    if kisi_adlari:
        temiz = sorted({a.strip() for a in kisi_adlari if a and len(a.strip()) >= 3}, key=len, reverse=True)
        if temiz:
            ad_desen = re.compile(
                r"\b(?:" + "|".join(re.escape(a) for a in temiz) + r")(?:['’][a-zçğıöşü]+)?\b",
                re.IGNORECASE,
            )
            degistir(ad_desen, "KİŞİ")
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
