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

from on_isleme import dosya_oku, kucult

IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE)
KART = re.compile(r"(?<!\d)(?:\d{4}[\s-]?){3}\d{4}(?!\d)")
TCKN = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
TELEFON = re.compile(r"(?<![\d+])(?:\+90[\s-]?|0[\s-]?)?\(?[2-5]\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
EPOSTA = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
# Türk araç plakası: 01-81 il kodu + 1-3 büyük harf + 2-4 rakam (örn. 34 ABC 123, 06 A 1234)
PLAKA = re.compile(r"\b(?:0[1-9]|[1-7]\d|8[01])\s?[A-Z]{1,3}\s?\d{2,4}\b")
_PLAKA_BIRIM_DISLA = {
    "KG", "GR", "MG", "TON", "LT", "ML", "CL", "DL",
    "CM", "MM", "KM", "DM", "MT", "M", "G", "L",
    "TL", "KR", "USD", "EUR", "GBP", "CHF", "TRY",
    "GB", "MB", "KB", "TB", "PB", "GHZ", "MHZ", "KHZ", "HZ",
    "KW", "MW", "W", "V", "A", "MA", "MAH", "WH", "KWH",
    "MP", "FPS", "DPI", "RPM", "BAR", "PSI", "CAL", "KCAL",
    "NO", "NU", "KAT", "APT", "BLV", "CAD", "SOK",
    "AY", "YIL", "GUN", "DK", "SN", "SA", "HFT",
    "OCA", "SUB", "MAR", "NIS", "MAY", "HAZ", "TEM", "AGU", "EYL", "EKI", "KAS", "ARA",
}


def plaka_gecerli(ham):
    """Ölçü birimi, para birimi veya kapasite ifadelerini ('20 KG 500', '34 TL 50', '16 GB 256') plaka sanmaz."""
    m = re.search(r"[A-Z]{1,3}", ham)
    if not m:
        return False
    return m.group(0) not in _PLAKA_BIRIM_DISLA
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


def _varlik_anahtari(etiket, deger):
    """Aynı gerçek varlığın farklı yazımlarını (ekli/eksiz, boşluklu/boşluksuz) aynı kimliğe eşler."""
    if etiket == "TELEFON":
        rakam = re.sub(r"\D", "", deger)
        return rakam[-10:] if len(rakam) >= 10 else rakam
    if etiket in ("IBAN", "PLAKA"):
        return re.sub(r"\s+", "", deger).upper()
    if etiket in ("KART", "TCKN"):
        return re.sub(r"\D", "", deger)
    if etiket == "E-POSTA":
        return deger.strip().lower()
    if etiket == "KİŞİ":
        temel = re.split(r"['’]", deger, maxsplit=1)[0]
        return " ".join(kucult(temel).split())
    return " ".join(kucult(deger).split())


def maskele(metin, kisi_adlari=None, harita=None):
    """Döndürür: (maskelenmiş metin, {etiket: adet}).
    Aynı türde birden fazla farklı varlık geçtiğinde çarpışmayı önlemek için ayrı kimlik
    verir ([KİŞİ_1]/[KİŞİ_2], [TELEFON_1]/[TELEFON_2] vb.); aynı varlık tekrar geçtiğinde
    aynı kimliği korur. Tek benzersiz varlıkta (ve dış harita verilmemişse) yalın [ETİKET] kalır.
    kisi_adlari verilirse (ör. ['Ahmet Yılmaz', 'Mehmet Kaya']) bu adlar ekleriyle birlikte maskelenir."""
    sayac = {}
    dis_harita = harita is not None
    kimlikler = harita if dis_harita else {}

    def degistir(desen, etiket, kontrol=None):
        nonlocal metin
        tur_harita = kimlikler.setdefault(etiket, {})
        if not dis_harita:
            for m in desen.finditer(metin):
                ham = m.group(0)
                if kontrol and not kontrol(ham):
                    continue
                anahtar = _varlik_anahtari(etiket, ham)
                if anahtar not in tur_harita:
                    tur_harita[anahtar] = len(tur_harita) + 1
        numarali = dis_harita or len(tur_harita) > 1

        def f(m):
            ham = m.group(0)
            if kontrol and not kontrol(ham):
                return ham
            anahtar = _varlik_anahtari(etiket, ham)
            if anahtar not in tur_harita:
                tur_harita[anahtar] = len(tur_harita) + 1
            sayac[etiket] = sayac.get(etiket, 0) + 1
            if numarali:
                return f"[{etiket}_{tur_harita[anahtar]}]"
            return f"[{etiket}]"

        metin = desen.sub(f, metin)

    # Sıra önemli: uzun ve kontrollü desenler önce.
    degistir(IBAN, "IBAN")
    degistir(EPOSTA, "E-POSTA")
    degistir(KART, "KART", luhn_gecerli)
    degistir(TCKN, "TCKN", tckn_gecerli)
    degistir(TELEFON, "TELEFON")
    degistir(PLAKA, "PLAKA", plaka_gecerli)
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
