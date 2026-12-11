"""İkinci etiketleyici kiti (v0.2 hazırlığı).

Veri setini ve kuralları aynı kişi yazdığı için ölçüm bağımsız değildir. Bunu düzeltmenin ilk
adımı, aynı çiftleri İKİNCİ bir kişinin, ilk etiketleri görmeden etiketlemesidir.

1) Boş etiketleme sayfası üret (etiketler ve notlar gizli, sıra karışık):
       python etiketleme_kiti.py olustur
   -> etiketleme/etiketleme_sayfasi.csv
   Bu dosyayı Excel'de ya da Not Defteri'nde açın; 'etiket' sütununa yalnız şunlardan birini yazın:
       celiski, tutarli, ilgisiz, baglam_yetersiz
   Kararsız kalınan satırlara 'not' sütununa kısa bir açıklama yazılabilir.
   Etiketlemeden önce veri/ETIKETLEME_KILAVUZU.md okunmalıdır.

2) Doldurulan sayfayı ilk etiketlerle karşılaştır (Cohen's kappa + anlaşmazlık listesi):
       python etiketleme_kiti.py karsilastir etiketleme/etiketleme_sayfasi.csv

3) İkinci kişiye gönderilecek paketi üret (sayfa + kılavuz + yönerge + boş yeni veri şablonları):
       python etiketleme_kiti.py paket
   -> etiketleme/etiketleme_paketi.zip

4) Geri gelen YENİ veri dosyasını kontrol et (etiket, boş hücre, tekrar, mevcut veriyle aynılık,
   kişisel veri benzeri numara):
       python etiketleme_kiti.py kontrol <yeni_celiski_ciftleri.csv | yeni_risk_cumleleri.csv>

Kabul ölçütü (belge 8.5): kappa ve anlaşmazlık listesi veriyle birlikte yayımlanır. Kappa 0,6'nın
altındaysa model eğitilmeden önce etiketleme kılavuzu düzeltilir.
"""
import csv
import os
import glob
import random
import re
import sys
import zipfile

from degerlendir import csv_oku
from kappa import anlasmazliklar, cohen_kappa
from maskeleme import EPOSTA, IBAN, KART, TCKN, TELEFON

BASLANGIC = os.getcwd()
KLASOR = os.path.dirname(os.path.abspath(__file__))
KAYNAKLAR = [os.path.join("veri", "celiski_veri_v1.csv"), os.path.join("veri", "celiski_test_v2.csv")]
ETIKETLER = {"celiski", "tutarli", "ilgisiz", "baglam_yetersiz"}
CIKTI = os.path.join("etiketleme", "etiketleme_sayfasi.csv")
PAKET = os.path.join("etiketleme", "etiketleme_paketi.zip")
PAKET_DOSYALARI = {   # zip içindeki ad -> depodaki yol
    "BENI_OKU.txt": os.path.join("etiketleme", "paket", "BENI_OKU.txt"),
    "ETIKETLEME_KILAVUZU.md": os.path.join("veri", "ETIKETLEME_KILAVUZU.md"),
    "etiketleme_sayfasi.csv": CIKTI,
    "yeni_celiski_ciftleri.csv": os.path.join("etiketleme", "paket", "yeni_celiski_ciftleri.csv"),
    "yeni_risk_cumleleri.csv": os.path.join("etiketleme", "paket", "yeni_risk_cumleleri.csv"),
}
# Kurgusal veride bu biçimde numara hiç olmamalı: geçerlilik (Luhn, TCKN hanesi) aranmaz.
KISISEL_DESENLER = [("IBAN", IBAN), ("e-posta", EPOSTA), ("kart no", KART), ("TC kimlik no", TCKN),
                    ("telefon", TELEFON)]


def olustur(tohum=2026):
    satirlar = []
    for yol in KAYNAKLAR:
        for s in csv_oku(yol):
            satirlar.append({"id": s["id"], "cumle_1": s["cumle_1"], "cumle_2": s["cumle_2"],
                             "etiket": "", "not": ""})
    random.Random(tohum).shuffle(satirlar)       # sıra karışık: kategori ve yazım sırası ipucu vermesin
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8-sig", newline="") as f:   # BOM: Excel Türkçe harfleri doğru açar
        w = csv.DictWriter(f, fieldnames=["id", "cumle_1", "cumle_2", "etiket", "not"])
        w.writeheader()
        w.writerows(satirlar)
    print(f"{len(satirlar)} çift yazıldı: {CIKTI}")
    print("Etiketler: celiski, tutarli, ilgisiz, baglam_yetersiz  (kılavuz: veri/ETIKETLEME_KILAVUZU.md)")


def karsilastir(yol):
    ilk = {}
    for kaynak in KAYNAKLAR:
        for s in csv_oku(kaynak):
            ilk[s["id"]] = s["etiket"]
    with open(yol, encoding="utf-8-sig", newline="") as f:
        ikinci = {s["id"]: s["etiket"].strip().lower() for s in csv.DictReader(f, delimiter=_ayrac(yol))}

    gecersiz = {i: e for i, e in ikinci.items() if e and e not in ETIKETLER}
    if gecersiz:
        print("Geçersiz etiketler (düzeltin):", ", ".join(f"#{i}={e!r}" for i, e in list(gecersiz.items())[:10]))
    ortak = [i for i in ilk if ikinci.get(i) in ETIKETLER]
    if not ortak:
        sys.exit("Karşılaştırılacak etiket bulunamadı. 'etiket' sütunu dolu mu?")
    a = [ilk[i] for i in ortak]
    b = [ikinci[i] for i in ortak]
    k, g = cohen_kappa(a, b)
    print(f"Karşılaştırılan çift: {len(ortak)} / {len(ilk)} | ham uyum: {g:.1%} | kappa: {k:.2f}")
    print("Okuma: 0,8 üstü çok iyi; 0,6-0,8 iyi; 0,4-0,6 orta; 0,4 altı zayıf.")
    if k < 0.6:
        print("Kappa 0,6'nın altında: model eğitilmeden önce etiketleme kılavuzu düzeltilmeli.")

    # İkili skor (celiski / değil) için de uyum: sistemin ölçüldüğü biçim budur
    ikili = lambda e: "celiski" if e == "celiski" else ("baglam" if e == "baglam_yetersiz" else "degil")
    k2, g2 = cohen_kappa([ikili(x) for x in a], [ikili(x) for x in b])
    print(f"Üç sınıfa indirgenmiş (celiski / baglam / degil): ham uyum {g2:.1%} | kappa {k2:.2f}")

    print("\nAnlaşmazlıklar (ilk etiketleyici / ikinci):")
    for (x, y), adet in anlasmazliklar(a, b).most_common():
        print(f"  {x:16s} / {y:16s}: {adet}")
    print("\nAyrışan çiftler:")
    metin = {s["id"]: s for kaynak in KAYNAKLAR for s in csv_oku(kaynak)}
    for i in ortak:
        if ilk[i] != ikinci[i]:
            print(f"  #{i}: {ilk[i]} / {ikinci[i]} | {metin[i]['cumle_1']} / {metin[i]['cumle_2']}")


def paket(hedef=PAKET):
    """İkinci kişiye verilecek zip. Etiketleme sayfasındaki etiketlerin boş olduğu doğrulanır."""
    with open(CIKTI, encoding="utf-8-sig", newline="") as f:
        dolu = [s["id"] for s in csv.DictReader(f) if s["etiket"].strip()]
    if dolu:
        sys.exit(f"Etiketleme sayfasında dolu etiket var ({len(dolu)}); önce 'olustur' çalıştırın.")
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED) as z:
        for ad, yol in PAKET_DOSYALARI.items():
            z.write(yol, ad)
    print(f"Paket yazıldı: {hedef} ({len(PAKET_DOSYALARI)} dosya)")


def _normal(metin):
    return " ".join(metin.lower().split()).rstrip(".!?")


def _mevcut_metinler(tur):
    """Depodaki bütün veri setlerinde geçen cümleler (çelişkide çiftler, riskte tek cümle)."""
    mevcut = set()
    for yol in glob.glob(os.path.join("veri", ("celiski" if tur == "celiski" else "risk") + "_*.csv")):
        for s in csv_oku(yol):
            if tur == "celiski":
                a, b = _normal(s["cumle_1"]), _normal(s["cumle_2"])
                mevcut.update({(a, b), (b, a)})
            else:
                mevcut.add(_normal(s["cumle"]))
    return mevcut


def kontrol(yol):
    """Geri gelen yeni veri dosyasını denetler. Döndürür: (hata listesi, özet)."""
    with open(yol, encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.DictReader(f, delimiter=_ayrac(yol))
        satirlar = list(okuyucu)
        alanlar = {a.strip().lower() for a in (okuyucu.fieldnames or [])}
    if {"cumle_1", "cumle_2", "etiket"} <= alanlar:
        tur = "celiski"
    elif {"cumle", "riskli"} <= alanlar:
        tur = "risk"
    else:
        return ["Tanınmayan başlık: 'cumle_1,cumle_2,etiket,not' ya da 'cumle,riskli,not' olmalı."], \
            {"tur": None, "satir": len(satirlar), "etiketler": {}}

    hatalar, etiketler, gorulen = [], {}, {}
    mevcut = _mevcut_metinler(tur)
    for no, s in enumerate(satirlar, start=2):           # 1. satır başlık
        cumleler = [(s.get("cumle_1") or "").strip(), (s.get("cumle_2") or "").strip()] if tur == "celiski" \
            else [(s.get("cumle") or "").strip()]
        if not any(cumleler) and not any((v or "").strip() for v in s.values()):
            continue                                       # tamamen boş satır
        if not all(cumleler):
            hatalar.append(f"Satır {no}: boş cümle.")
        if tur == "celiski":
            e = (s.get("etiket") or "").strip().lower()
            if e not in ETIKETLER:
                hatalar.append(f"Satır {no}: geçersiz etiket {e!r} (celiski, tutarli, ilgisiz, baglam_yetersiz).")
        else:
            e = (s.get("riskli") or "").strip()
            if e not in {"0", "1"}:
                hatalar.append(f"Satır {no}: riskli yalnız 0 ya da 1 olabilir, {e!r} yazılmış.")
        etiketler[e] = etiketler.get(e, 0) + 1
        for c in cumleler:
            for ad, desen in KISISEL_DESENLER:
                if desen.search(c):
                    hatalar.append(f"Satır {no}: kişisel veri benzeri numara ({ad}). Kurgusal veride numara olmamalı.")
                    break                          # aynı numara birden çok desene uyabilir
        anahtar = tuple(_normal(c) for c in cumleler)
        if anahtar in gorulen:
            hatalar.append(f"Satır {no}: satır {gorulen[anahtar]} ile aynı (tekrar).")
        else:
            gorulen[anahtar] = no
        if (anahtar if tur == "celiski" else anahtar[0]) in mevcut:
            hatalar.append(f"Satır {no}: mevcut veri setlerindeki bir satırla aynı.")
    if not etiketler:
        hatalar.append("Dosyada veri satırı yok (yalnız başlık).")
    return hatalar, {"tur": tur, "satir": sum(etiketler.values()), "etiketler": etiketler}


def _kontrol_yazdir(yol):
    hatalar, ozet = kontrol(yol)
    if ozet["tur"]:
        dagilim = ", ".join(f"{e or '(boş)'}: {a}" for e, a in sorted(ozet["etiketler"].items()))
        print(f"{yol}: {ozet['tur']} verisi, {ozet['satir']} satır | {dagilim}")
    for h in hatalar:
        print("  HATA", h)
    print("Sorun yok." if not hatalar else f"{len(hatalar)} sorun bulundu.")
    return 1 if hatalar else 0


def _ayrac(yol):
    """Excel Türkçe ayarda CSV'yi ';' ile kaydedebilir."""
    with open(yol, encoding="utf-8-sig") as f:
        baslik = f.readline()
    return ";" if baslik.count(";") > baslik.count(",") else ","


def main():
    global BASLANGIC
    BASLANGIC = os.getcwd()        # kontrol edilen dosya yolu kullanıcının bulunduğu klasöre göre
    os.chdir(KLASOR)
    if len(sys.argv) >= 2 and sys.argv[1] == "olustur":
        olustur()
    elif len(sys.argv) >= 3 and sys.argv[1] == "karsilastir":
        karsilastir(os.path.abspath(os.path.join(BASLANGIC, sys.argv[2])))
    elif len(sys.argv) >= 2 and sys.argv[1] == "paket":
        paket()
    elif len(sys.argv) >= 3 and sys.argv[1] == "kontrol":
        sys.exit(_kontrol_yazdir(os.path.abspath(os.path.join(BASLANGIC, sys.argv[2]))))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
