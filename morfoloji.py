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
_GENIS_OLUMLU = re.compile(
    r"([aeıiuü]?)r(ım|im|um|üm|sın|sin|sun|sün|ız|iz|uz|üz|sınız|siniz|sunuz|sünüz|lar|ler)$"
)
_GEREKLILIK = re.compile(r"m([ae])l([ıi])(yım|yim|sın|sin|yız|yiz|sınız|siniz|lar|ler)?$")
_KOSUL_HIKAYE = re.compile(r"s([ae])yd([ıi])(m|n|k|nız|niz|lar|ler)?$")
_KOSUL = re.compile(r"s([ae])(m|n|k|nız|niz|lar|ler)?$")
_BILDIRME = re.compile(r"([dt])([ıiuü])r$")
_BILDIRME_COGUL = re.compile(r"(lar|ler)([dt])([ıiuü])r$")
_ZARF_MADAN = re.compile(r"m([ae])d\1n$")
_ZARF_IP = re.compile(r"(y?)([ıiuü])p$")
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
    "haberim", "şekerim", "defterim", "askerim", "fenerim", "biberim", "pazarım",
    "duvarım", "kenarım", "kararım", "zararım", "baharım", "memurum", "doktorum",
    "müdürüm", "şoförüm", "yazarım", "komşum", "kardeşim",
}
_KOSUL_ADLAR = {
    "masa", "kasa", "yasa", "tasa", "kısa", "arsa", "bursa", "hisse", "kase", "lise", "vize",
    "masam", "kasam", "arsam", "hissem", "lisem", "kasem", "yasam",
    "masan", "kasan", "arsan", "hissen", "lisen", "kasen", "yasan",
    "masalar", "kasalar", "yasalar", "arsalar", "hisseler", "liseler", "kaseler",
    "kimse", "herkese", "kimseye", "ise", "yoksa", "oysa", "neyse", "nasılsa",
}
_MADAN_ADLAR = {
    "sinemadan", "firmadan", "elmadan", "sarmadan", "dolmadan", "kremadan", "düğmeden",
    "çizmeden", "şemadan", "temadan", "travmadan", "komadan", "romadan", "cumadan", "dramadan",
    "armadan", "hurmadan", "lokmadan", "basmadan", "yazmadan", "kıymadan",
}
_IP_ADLAR = {
    "kalıp", "tabip", "garip", "nasip", "sahip", "rakip", "ekip", "takip", "tertip",
    "kayıp", "ayıp", "katip", "hatip", "talip", "galip", "cazip", "acayip", "muhip",
    "grup", "kulüp", "tüp", "küp", "tip", "kip", "çip", "dip",
}
_EDILGEN_ISTISNA = {
    "bulun", "katıl", "ayrıl", "kullan", "davran", "inan", "dayan", "uyan", "uzan",
    "sığın", "yakalan", "saklan", "dokun", "bakın", "geçin", "sevin", "üzül", "yorul",
    "bayıl", "kırıl", "dökül", "bozul", "çözül", "takıl", "sarıl",
}
_EDILGEN_EKLER = ("an", "en", "ın", "in", "un", "ün", "ıl", "il", "ul", "ül", "n", "l")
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


from functools import lru_cache


def cozumle(token):
    """'sulamadım' -> {'anahtar': 'sul', 'olumlu': False, 'zaman': 'geçmiş', 'kisi': '1t'}; değilse None."""
    sonuc = _cozumle_onbellekli(token)
    return dict(sonuc) if sonuc is not None else None


@lru_cache(maxsize=8192)
def _cozumle_onbellekli(token):
    if token in ADLAR:
        return None
    # Bildirme eki (-dır/-dir/-tır/-tir vb.): "görmüştür", "gitmemiştir", "görmüşlerdir"
    m_bc = _BILDIRME_COGUL.search(token)
    if m_bc and m_bc.start() >= 3:
        on_kok = token[:m_bc.start()]
        lar_eki, d_harf, u_harf = m_bc.group(1), m_bc.group(2), m_bc.group(3)
        if d_harf == "d" and ((lar_eki == "lar" and u_harf == "ı") or (lar_eki == "ler" and u_harf == "i")):
            ic = cozumle(on_kok)
            if ic and ic["kisi"] == "3t" and ic["zaman"] in ("geçmiş", "şimdiki", "gelecek", "gereklilik"):
                return {**ic, "kisi": "3ç"}
    m_b = _BILDIRME.search(token)
    if m_b and m_b.start() >= 3:
        on_kok = token[:m_b.start()]
        u_on = _son_unlu(on_kok)
        if (m_b.group(1) == "t") == (on_kok[-1] in SERT) and u_on and _DORTLU[u_on] == m_b.group(2):
            ic = cozumle(on_kok)
            if ic and ic["kisi"] == "3t" and ic["zaman"] in ("geçmiş", "şimdiki", "gelecek", "gereklilik"):
                return ic
    for ad in ("şimdiki", "gelecek", "gereklilik", "koşul_hikaye", "koşul", "geçmiş", "mış", "geniş_olumsuz", "geniş_olumlu"):
        if ad == "koşul_hikaye":
            if token in _KOSUL_ADLAR:
                continue
            m = _KOSUL_HIKAYE.search(token)
            if not m or m.start() < 2:
                continue
            kalan = token[:m.start()]
            ek_a, ek_i, kisi_eki = m.group(1), m.group(2), m.group(3)
            if (ek_a == "a") != (ek_i == "ı"):
                continue
            if kisi_eki and ((ek_a == "a" and kisi_eki in ("niz", "ler")) or (ek_a == "e" and kisi_eki in ("nız", "lar"))):
                continue
            u = _son_unlu(kalan)
            if u is None or _ikili(u) != ek_a:
                continue
            govde, olumlu = _olumsuz_soy(kalan, False)
            if not _gecerli_govde(govde, kalan, "koşul"):
                continue
            return {"anahtar": anahtar(govde), "olumlu": olumlu, "zaman": "koşul", "kisi": _KISI[kisi_eki]}
        if ad == "koşul":
            if token in _KOSUL_ADLAR:
                continue
            m = _KOSUL.search(token)
            if not m or m.start() < 2:
                continue
            kalan = token[:m.start()]
            ek_a, kisi_eki = m.group(1), m.group(2)
            # Kişi ekisiz "-sa/-se" yönelme eki almış "-s" bitimli isimlerle ("ofis-e", "polis-e", "adres-e", "servis-e")
            # karışabilir: ünlüyle biten kökte yalnızca olumsuz "-ma/-me" veya bilinen fiil gövdelerini kabul et.
            if kisi_eki is None and kalan[-1] in UNLU and not kalan.endswith(("ma", "me")):
                continue
            if kisi_eki and ((ek_a == "a" and kisi_eki in ("niz", "ler")) or (ek_a == "e" and kisi_eki in ("nız", "lar"))):
                continue
            u = _son_unlu(kalan)
            if u is None or _ikili(u) != ek_a:
                continue
            govde, olumlu = _olumsuz_soy(kalan, False)
            if not _gecerli_govde(govde, kalan, "koşul"):
                continue
            return {"anahtar": anahtar(govde), "olumlu": olumlu, "zaman": "koşul", "kisi": _KISI[kisi_eki]}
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
        if ad == "geniş_olumlu":
            m = _GENIS_OLUMLU.search(token)
            if not m or m.start() < 2:
                continue
            govde = token[:m.start()]
            ek_unlu, kisi_eki = m.group(1), m.group(2)
            # Ünlüyle biten gövde ("ara-r-ım", "bekle-r-im", "oku-r-um"): ek_unlu boş olmalı;
            # Türkçede fiil gövdeleri o/ö ile bitmez ("doktorum" elenir).
            if not ek_unlu:
                if govde[-1] not in UNLU or govde[-1] in "oö":
                    continue
                ref_u = govde[-1]
            else:
                if govde[-1] in UNLU:
                    continue
                u = _son_unlu(govde)
                if u is None:
                    continue
                if ek_unlu in "ae":
                    if _ikili(u) != ek_unlu:
                        continue
                elif _DORTLU[u] != ek_unlu:
                    continue
                ref_u = ek_unlu
            if kisi_eki in ("lar", "ler"):
                if (_ikili(ref_u) == "a") != (kisi_eki == "lar"):
                    continue
            else:
                kisi_u = _son_unlu(kisi_eki)
                if kisi_u and _DORTLU[ref_u] != kisi_u:
                    continue
            govde_temiz, olumlu = _olumsuz_soy(govde, False)
            if not olumlu:
                continue
            if not _gecerli_govde(govde_temiz, govde, "geniş"):
                continue
            return {"anahtar": anahtar(govde_temiz), "olumlu": True, "zaman": "geniş", "kisi": _KISI[kisi_eki]}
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
    """Birleşik geçmiş: "gidiyor-dum" (şimdiki + -dı), "görmüş-tüm" (-mış + -dı),
    "gitmeyecek-tim" (gelecek + -dı), "gitmez-dim" (geniş olumsuz + -dı),
    "gitmeli-ydim" (gereklilik + -dı), "gider-dim" (geniş olumlu + -dı). Geçmiş sayılır."""
    if kalan.endswith("yor"):
        ic = cozumle(kalan)
        if ic and ic["zaman"] == "şimdiki":
            return {"anahtar": ic["anahtar"], "olumlu": ic["olumlu"]}
        return None
    m = _MIS.search(kalan)
    if m and m.start() >= 2:
        govde, olumlu = _olumsuz_soy(kalan[:m.start()], False)
        if _gecerli_govde(govde, kalan, "mış"):
            return {"anahtar": anahtar(govde), "olumlu": olumlu}
    # Gelecek + geçmiş: "gitmeyecektim", "gidecektim", "yapacaktım"
    if len(kalan) >= 5 and kalan.endswith(("acak", "ecek")):
        ic = cozumle(kalan)
        if ic and ic["zaman"] == "gelecek":
            return {"anahtar": ic["anahtar"], "olumlu": ic["olumlu"]}
    # Geniş olumsuz + geçmiş: "gitmezdim", "yapmazdım", "görmezdim"
    if len(kalan) >= 5 and kalan.endswith(("maz", "mez")):
        ic = cozumle(kalan)
        if ic and ic["zaman"] == "geniş" and not ic["olumlu"]:
            return {"anahtar": ic["anahtar"], "olumlu": False}
    # Gereklilik + geçmiş: "gitmeliydim", "gitmemeliydim"
    if len(kalan) >= 6 and kalan.endswith(("malıy", "meliy")):
        ic = cozumle(kalan[:-1])
        if ic and ic["zaman"] == "gereklilik":
            return {"anahtar": ic["anahtar"], "olumlu": ic["olumlu"]}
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


def zarf_fiil_cozumle(token):
    """Zarf-fiilleri (ulaç) çözümler:
    - '-madan/-meden' (olumsuz): 'okumadan' -> {'anahtar': 'ok', 'olumlu': False, 'tur': 'madan'}
    - '-(y)ıp/-(y)ip/-(y)up/-(y)üp' (olumlu): 'imzalayıp' -> {'anahtar': 'imzal', 'olumlu': True, 'tur': 'ip'}"""
    if not token or len(token) < 4 or token in ADLAR:
        return None
    if token not in _MADAN_ADLAR:
        m = _ZARF_MADAN.search(token)
        if m and m.start() >= 2:
            govde = token[:m.start()]
            u = _son_unlu(govde)
            if u is not None and _ikili(u) == m.group(1) and _gecerli_govde(govde, govde, "zarf"):
                return {"anahtar": anahtar(govde), "olumlu": False, "tur": "madan"}
    if token not in _IP_ADLAR:
        m = _ZARF_IP.search(token)
        if m and m.start() >= 2:
            govde = token[:m.start()]
            y_var, ek_u = bool(m.group(1)), m.group(2)
            if y_var != (govde[-1] in UNLU):
                return None
            u = govde[-1] if y_var else _son_unlu(govde)
            if u is not None and _DORTLU[u] == ek_u and _gecerli_govde(govde, govde, "zarf"):
                return {"anahtar": anahtar(govde), "olumlu": True, "tur": "ip"}
    return None


_ETTIRGEN_EKLER = ("dır", "dir", "dur", "dür", "tır", "tir", "tur", "tür", "at", "et", "ıt", "it", "ut", "üt", "t")
_ETTIRGEN_ISTISNA = {
    "git", "bit", "sat", "yat", "tut", "at", "et", "ot", "üt", "kat", "çat", "bat", "tat", "yet", "it", "öt",
    "getir", "götür", "bitir", "otur", "yatır", "batır", "kaldır", "saldır", "bildir", "öldür", "doldur",
}


def ettirgen_mi(kok_anahtar):
    """Fiil anahtarının ettirgen (-t / -dır / -tır) biçimi olup olmadığını ve taban kökünü döndürür.
    Örn: 'yıkat' -> (True, 'yık'), 'yaptır' -> (True, 'yap'), 'yık' -> (False, 'yık')."""
    if not kok_anahtar or len(kok_anahtar) < 4 or kok_anahtar in _ETTIRGEN_ISTISNA:
        return False, kok_anahtar
    for ek in _ETTIRGEN_EKLER:
        if kok_anahtar.endswith(ek):
            taban = kok_anahtar[:-len(ek)]
            if len(taban) >= 2 and any(h in UNLU for h in taban):
                return True, taban
    return False, kok_anahtar


def ettirgen_etken_farkli_mi(k1, k2):
    """İki fiil anahtarından biri diğerinin ettirgen biçimi mi ('yık' vs 'yıkat', 'yap' vs 'yaptır')?
    Ettirgen eylem ('arabayı yıkattım') bizzat etken eylemle ('arabayı yıkamadım') doğrudan çelişmez."""
    if not k1 or not k2 or k1 == k2:
        return False
    e1, t1 = ettirgen_mi(k1)
    e2, t2 = ettirgen_mi(k2)
    if e1 and not e2 and (t1 == k2 or anahtar(t1) == k2):
        return True
    if e2 and not e1 and (t2 == k1 or anahtar(t2) == k1):
        return True
    return False


def edilgen_etken_eslesir(k1, k2):
    """İki fiil anahtarı biri diğerinin edilgen biçimi mi? ('imzalan' <-> 'imzal', 'öden' <-> 'öd', 'veril' <-> 'ver')."""
    if not k1 or not k2 or k1 == k2:
        return False
    for edilgen, etken in ((k1, k2), (k2, k1)):
        if edilgen in _EDILGEN_ISTISNA or len(edilgen) <= len(etken) or len(etken) < 2:
            continue
        if edilgen.startswith(etken):
            ek = edilgen[len(etken):]
            if ek in _EDILGEN_EKLER:
                return True
    return False
