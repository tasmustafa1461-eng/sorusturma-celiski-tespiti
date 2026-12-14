"""Basit fiil çözümleyici (v0.1.4). Sözlük gerektirmez; ek zincirini sondan soyar.

Tanınan biçim:  gövde + [olumsuzluk | yeterlilik] + zaman eki + kişi eki
  zaman: geçmiş (-dı/-tı), şimdiki (-ıyor), gelecek (-acak/-ecek)
  olumsuz: -ma/-me ("sulamadım"), şimdikide -m ("sulamıyorum"); "yüzemedim" de olumsuzdur
  olumlu yeterlilik: -abil/-ebil ("yüzebildim")

Kök anahtarı: gövdenin son ünlüsü düşer, sondaki d -> t olur. Böylece "bekledim" ile
"bekliyorum" (bekl), "aradım" ile "arıyorum" (ar), "ettim" ile "ediyorum" (et) aynı anahtarı alır.

Ad ve sıfatlarla karışmayı azaltan denetimler: ünsüz uyumu (sert ünsüzden sonra -tı), ünlü uyumu,
anahtarda en az bir ünlü, iki heceli "-ydı" ek-fiili ("hastaydım") ve sıfat ekleri ("yorgundum")
reddedilir, küçük bir ad listesi ("yardım", "Mardin") dışlanır.

Birleşik geçmiş ("gidiyordum", "görmüştüm") geçmiş sayılır.

Bilinen sınırlar: geniş zaman ("içerim"), tek başına -mış ("gitmiş"), ulaç ("okuyup"), ettirgen/edilgen ayrımı yapılmaz;
ad + ek-fiil ("güzeldi", "açıktı") fiil sanılabilir. Bu yanlış tanıma olumsuz biçim üretmediği için
tek başına çelişki doğurmaz, ama bağlam penceresini kısaltabilir.
"""
import re

UNLU = "aeıioöuü"
KALIN = "aıou"
SERT = set("fstkçşhp")
_DORTLU = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}

_GECMIS = re.compile(r"([dt])([ıiuü])(m|n|k|nız|niz|nuz|nüz|lar|ler)?$")
_MIS_TEK = re.compile(r"m([ıiuü])ş(ım|im|um|üm|sın|sin|sun|sün|ız|iz|uz|üz|sınız|siniz|sunuz|sünüz|lar|ler)?$")
_SIMDIKI = re.compile(r"([ıiuü])yor(um|sun|uz|sunuz|lar)?$")
_GELECEK = re.compile(r"(y?)([ae])(?:cak|cek|cağ|ceğ)(ım|im|sın|sin|ız|iz|sınız|siniz|lar|ler)?$")
_GENIS_OLUMSUZ = re.compile(r"m([ae])(m|yız|yiz|zsın|zsin|zsınız|zsiniz|z|zlar|zler)$")
_GEREKLILIK = re.compile(r"m([ae])l([ıi])(yım|yim|sın|sin|yız|yiz|sınız|siniz|lar|ler)?$")
_KISI = {
    None: "3t", "m": "1t", "um": "1t", "ım": "1t", "im": "1t", "üm": "1t", "yım": "1t", "yim": "1t",
    "n": "2t", "sun": "2t", "sın": "2t", "sin": "2t", "sün": "2t",
    "k": "1ç", "uz": "1ç", "ız": "1ç", "iz": "1ç", "üz": "1ç", "yız": "1ç", "yiz": "1ç",
    "nız": "2ç", "niz": "2ç", "nuz": "2ç", "nüz": "2ç", "sunuz": "2ç", "sınız": "2ç", "siniz": "2ç", "sünüz": "2ç",
    "lar": "3ç", "ler": "3ç",
    "z": "3t", "zsın": "2t", "zsin": "2t", "zsınız": "2ç", "zsiniz": "2ç", "zlar": "3ç", "zler": "3ç",
}
_MIS = re.compile(r"m[ıiuü]ş$")
_YETERLILIK = re.compile(r"y?[ae]bil$")
_SIFAT = re.compile(r"(?:s[ıiuü]z|[gk][ıiuü]n|l[ıiuü]k)$")
ADLAR = {
    "yardım", "yurdum", "derdim", "mardin", "fındık", "kadın", "kedi", "kedim",
    "namaz", "pekmez", "elmam", "firmam", "sinemam", "dolmam", "sarmam", "kremam", "düğmem", "çizmem",
    "altmış", "yetmiş", "gümüş", "kamış", "yemiş", "geçmiş", "dolmuş",
    "elmalı", "yamalı", "kremalı", "çizmeli", "sarmalı",
}
DISLA = {"değil", "yok", "var"}          # "değildim, yoktum, vardı": yer/varlık bildirir
TEK_HARF = {"y", "d"}                     # "yiyor" (ye), "diyor" (de)


def _son_unlu(s):
    for h in reversed(s):
        if h in UNLU:
            return h
    return None


def _ikili(u):
    return "a" if u in KALIN else "e"


def anahtar(govde):
    """'bekle' -> 'bekl', 'gid' -> 'git', 'ara' -> 'ar'."""
    if len(govde) > 1 and govde[-1] in UNLU:
        govde = govde[:-1]
    if len(govde) > 1 and govde[-1] == "d" and govde[-2] in UNLU:
        govde = govde[:-1] + "t"
    return govde


def _olumsuz_soy(kalan, simdiki):
    """(gövde, olumlu). Şimdikide olumsuzluk '-m', diğerlerinde '-ma/-me'."""
    if simdiki:
        if len(kalan) > 2 and kalan.endswith("m"):
            return kalan[:-1], False
    elif len(kalan) > 3 and kalan[-2:] in ("ma", "me"):
        govde = kalan[:-2]
        u = _son_unlu(govde)
        if u and _ikili(u) == kalan[-1]:
            # Ünlüyle biten gövdede yeterlilik: "ara-ya-ma-dım". Kalan gövde geçerliyse soyulur;
            # "boya-ma-dım"da "bo" geçersiz olduğu için "boya" kalır.
            if (len(govde) > 3 and govde[-2] == "y" and govde[-1] in "ae" and govde[-3] in UNLU
                    and len(anahtar(govde[:-2])) >= 2):
                govde = govde[:-2]
            return govde, False
    m = _YETERLILIK.search(kalan)
    if m and m.start() >= 2:
        return kalan[:m.start()], True
    return kalan, True


def cozumle(token):
    """'sulamadım' -> {'anahtar': 'sul', 'olumlu': False, 'zaman': 'geçmiş', 'kisi': '1t'}; değilse None."""
    if token in ADLAR:
        return None
    for ad in ("şimdiki", "gelecek", "gereklilik", "geçmiş", "mış", "geniş_olumsuz"):
        if ad == "gereklilik":
            m = _GEREKLILIK.search(token)
            if not m or m.start() < 2:
                continue
            kalan = token[:m.start()]
            ek_a, ek_i, kisi_eki = m.group(1), m.group(2), m.group(3)
            if (ek_a == "a") != (ek_i == "ı"):
                continue
            if kisi_eki and ((ek_a == "a" and kisi_eki in ("yim", "sin", "yiz", "siniz", "ler")) or (
                    ek_a == "e" and kisi_eki in ("yım", "sın", "yız", "sınız", "lar"))):
                continue
            u = _son_unlu(kalan)
            if u is None or _ikili(u) != ek_a:
                continue
            govde, olumlu = _olumsuz_soy(kalan, False)
            if not _gecerli_govde(govde, kalan, "gereklilik"):
                continue
            return {"anahtar": anahtar(govde), "olumlu": olumlu, "zaman": "gereklilik", "kisi": _KISI[kisi_eki]}
        if ad == "geniş_olumsuz":
            m = _GENIS_OLUMSUZ.search(token)
            if not m or m.start() < 2:
                continue
            govde = token[:m.start()]
            ek_unlu, kisi_eki = m.group(1), m.group(2)
            if (ek_unlu == "a" and kisi_eki in ("yiz", "zsin", "zsiniz", "zler")) or (
                    ek_unlu == "e" and kisi_eki in ("yız", "zsın", "zsınız", "zlar")):
                continue
            u = _son_unlu(govde)
            if u is None or _ikili(u) != ek_unlu:
                continue
            if (len(govde) > 3 and govde[-2] == "y" and govde[-1] in "ae" and govde[-3] in UNLU
                    and len(anahtar(govde[:-2])) >= 2):
                govde = govde[:-2]
            if not _gecerli_govde(govde, token[:m.start()], "geniş"):
                continue
            return {"anahtar": anahtar(govde), "olumlu": False, "zaman": "geniş", "kisi": _KISI[kisi_eki]}
        desen = {"geçmiş": _GECMIS, "şimdiki": _SIMDIKI, "gelecek": _GELECEK, "mış": _MIS_TEK}[ad]
        m = desen.search(token)
        if not m or m.start() == 0:
            continue
        kalan = token[:m.start()]
        u = _son_unlu(kalan)
        if ad == "geçmiş":
            if (m.group(1) == "t") != (kalan[-1] in SERT):
                continue
            if u is None or _DORTLU[u] != m.group(2):
                continue
            kisi = m.group(3)
        elif ad == "mış":
            if u is None or _DORTLU[u] != m.group(1):
                continue
            kisi = m.group(2)
        elif ad == "şimdiki":
            if kalan[-1] in UNLU or (u is not None and _DORTLU[u] != m.group(1)):
                continue
            kisi = m.group(2)
        else:
            if bool(m.group(1)) != (kalan[-1] in UNLU) or u is None or _ikili(u) != m.group(2):
                continue
            kisi = m.group(3)
        if ad == "geçmiş":
            bilesik = _bilesik(kalan)
            if bilesik:
                return {**bilesik, "zaman": "geçmiş", "kisi": _KISI[kisi]}
        govde, olumlu = _olumsuz_soy(kalan, ad == "şimdiki")
        if not _gecerli_govde(govde, kalan, ad):
            continue
        zaman = "geçmiş" if ad == "mış" else ad
        return {"anahtar": anahtar(govde), "olumlu": olumlu, "zaman": zaman, "kisi": _KISI[kisi]}
    return None


def _bilesik(kalan):
    """Birleşik geçmiş: "gidiyor-dum" (şimdiki + -dı), "görmüş-tüm" (-mış + -dı). Geçmiş sayılır."""
    if kalan.endswith("yor"):
        ic = cozumle(kalan)
        if ic and ic["zaman"] == "şimdiki":
            return ic
        return None
    m = _MIS.search(kalan)
    if m and m.start() >= 2:
        govde, olumlu = _olumsuz_soy(kalan[:m.start()], False)
        if _gecerli_govde(govde, kalan, "mış"):
            return {"anahtar": anahtar(govde), "olumlu": olumlu}
    return None


def _gecerli_govde(govde, kalan, ad):
    a = anahtar(govde)
    if govde in DISLA or kalan in DISLA:
        return False
    if a in TEK_HARF:
        return ad == "şimdiki" or len(govde) == 2
    if len(a) < 2 or not any(h in UNLU for h in a):
        return False
    if _SIFAT.search(govde):
        return False
    # "-ydı" ek-fiili: "hastaydım", "evdeydim". Tek heceli fiiller (duy, koy, say, giy) kalır.
    if ad == "geçmiş" and govde.endswith("y") and sum(h in UNLU for h in govde) > 1:
        return False
    return True
