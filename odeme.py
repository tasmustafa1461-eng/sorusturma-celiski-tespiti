"""Türkçe tutar ve işlem bağlamı. Belirsiz veya çoklu tutarları ayırır, yanlış alarmları önler."""
import re
from decimal import Decimal

_BIRIM = {
    "tl": "tl", "lira": "tl", "türk lirası": "tl", "dolar": "dolar",
    "usd": "dolar", "euro": "euro", "avro": "euro", "eur": "euro",
    "sterlin": "sterlin", "gbp": "sterlin",
}
_AMAC = (
    ("elektrik", r"elektrik"), ("doğalgaz", r"doğalgaz"), ("internet", r"internet"),
    ("kira", r"kira\w*"), ("borç", r"bor[cç]\w*"), ("kapora", r"kapora\w*"),
    ("depozito", r"depozito\w*"), ("peşinat", r"peşinat\w*"), ("fatura", r"fatura\w*"),
    ("aidat", r"aidat\w*"), ("kredi", r"kredi\w*"), ("maaş", r"maaş\w*"),
    ("avans", r"avans\w*"), ("vergi", r"vergi\w*"), ("harçlık", r"harçlı[kğ]\w*"),
    ("harç", r"har[cç]\w*"), ("ceza", r"ceza\w*"), ("komisyon", r"komisyon\w*"),
    ("sigorta", r"sigorta\w*"), ("emanet", r"emanet\w*"), ("rüşvet", r"rüşvet\w*"),
    ("bahşiş", r"bahşiş\w*"), ("tazminat", r"tazminat\w*"), ("nafaka", r"nafaka\w*"),
    ("senet", r"senet\w*|sened\w*"), ("masraf", r"masraf\w*"), ("tamir", r"tamir\w*|onarım\w*"),
    ("sermaye", r"sermaye\w*"), ("hisse", r"hisse\w*"), ("taksit", r"taksit\w*"),
)
_SIRA_KELIME = {
    "ilk": 1, "birinci": 1, "ikinci": 2, "üçüncü": 3, "dördüncü": 4, "beşinci": 5,
    "altıncı": 6, "yedinci": 7, "sekizinci": 8, "dokuzuncu": 9, "onuncu": 10, "son": -1,
}

_TUTAR_RE = re.compile(
    r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d{1,15})([,.]\d{1,2})?\s*"
    r"(bin|milyon)?\s*(türk lirası|lira|tl|dolar|usd|euro|avro|eur|sterlin|gbp)\b"
)
_ALICI = re.compile(r"\b([a-zçğıöşü]{2,})['’]y?[ae]\b")
_BELIRSIZ_RE = re.compile(
    r"\b(?:yaklaşık|tahminen|aşağı yukarı|en az|en fazla|civar\w*|dolayların\w*|küsu?r\w*|arası(?:nda)?)\b"
    r"|(?:\d|bin|yüz)\s+(?:ila|ile|veya|ya da)\s+\d"
)
_SONRA_BELIRSIZ_RE = re.compile(r"^\s*(?:kadar|fazla|az|üzerinde|altında)\b")
_TOPLAM_RE = re.compile(r"\b(?:toplam\w*|hepsi\w*|tamam\w*|bütün\w*|yekün\w*|tümü\w*)\b")
_SIRA_RE = re.compile(
    r"\b(?:(ilk|birinci|ikinci|üçüncü|dördüncü|beşinci|altıncı|yedinci|sekizinci|dokuzuncu|onuncu|son)|(\d+)\.)\s*"
    r"(?:taksit|ödeme|sefer|defa|kere|kez|kısım|parça|dilim|aşama|olarak)\w*"
    r"|\b(ilkinde|ikincisinde|üçüncüsünde|sonuncusunda)\b"
)
_GENEL_AMAC_RE = re.compile(r"\b([a-zçğıöşü]{3,})\s+(?:için|bedeli\w*|ücreti\w*|parası\w*)\b")
_AMAC_STOP = {
    "bunun", "onun", "şunun", "benim", "senin", "bizim", "sizin", "onların",
    "kendi", "vermek", "almak", "ödemek", "alıcı",
}


def odeme_belirsiz_mi(metin):
    """Tutar ifadesi belirsiz/yaklaşık/aralık biçimindeyse True döndürür."""
    s = " ".join((metin or "").split())
    if _BELIRSIZ_RE.search(s):
        return True
    eslesmeler = list(_TUTAR_RE.finditer(s))
    if len(eslesmeler) == 1:
        m = eslesmeler[0]
        if re.search(r"\d\s*[-/–]\s*$", s[:m.start()]) or _SONRA_BELIRSIZ_RE.search(s[m.end():]):
            return True
    return False


def odeme_bilgisi(metin):
    """Önceden küçük harfe çevrilmiş cümleden tek ve açık bir tutar ve işlem bağlamı çıkarır."""
    s = " ".join((metin or "").split())
    eslesmeler = list(_TUTAR_RE.finditer(s))
    if len(eslesmeler) != 1 or _BELIRSIZ_RE.search(s):
        return None
    m = eslesmeler[0]
    if re.search(r"\d\s*[-/–]\s*$", s[:m.start()]) or _SONRA_BELIRSIZ_RE.search(s[m.end():]):
        return None
    tam, kesir, carpan, para = m.groups()
    if len(tam) > 19:
        return None
    miktar = Decimal(tam.replace(".", "") + (kesir or "").replace(",", "."))
    miktar *= {None: 1, "bin": 1000, "milyon": 1000000}[carpan]
    birim = _BIRIM[para]
    alicilar = {
        ad.group(1)
        for ad in _ALICI.finditer(s)
        if not re.match(r"\s+(?:gid|git|gel|dön|ulaş|varıp)\w*", s[ad.end():])
    }
    if len(alicilar) > 1:
        return None
    alici = next(iter(alicilar), None)
    amac = next((ad for ad, pat in _AMAC if re.search(rf"\b{pat}\b", s)), None)
    if not amac:
        mg = _GENEL_AMAC_RE.search(s)
        if mg and mg.group(1) not in _AMAC_STOP:
            amac = mg.group(1)
    sira_no = None
    ms = _SIRA_RE.search(s)
    if ms:
        if ms.group(1):
            sira_no = _SIRA_KELIME[ms.group(1)]
        elif ms.group(2):
            sira_no = ms.group(2).lstrip("0") or "0"
        else:
            sira_no = {"ilkinde": 1, "ikincisinde": 2, "üçüncüsünde": 3, "sonuncusunda": -1}[ms.group(3)]
    return {
        "deger": f"{miktar.normalize():f} {birim}",
        "birim": birim,
        "alici": alici,
        "amac": amac,
        "sira_no": str(sira_no) if sira_no is not None else None,
        "toplam": bool(_TOPLAM_RE.search(s)),
    }


def odeme_baglami_uyumlu_mu(x, y):
    """İki ödeme bağlamının aynı işleme işaret etme olasılığını denetler.

    Farklı alıcı (Ali'ye vs Veli'ye), farklı amaç (kira vs elektrik),
    farklı taksit/sıra numarası (ilk taksit vs ikinci taksit), farklı para birimi
    veya biri toplam diğeri kısmi ödeme ise False (çelişki değil) döndürür.
    """
    if not x or not y:
        return True
    if x["birim"] != y["birim"]:
        return False
    if x["toplam"] != y["toplam"]:
        return False
    if x["sira_no"] and y["sira_no"] and x["sira_no"] != y["sira_no"]:
        return False
    if x["alici"] and y["alici"] and x["alici"] != y["alici"]:
        return False
    if x["amac"] and y["amac"] and x["amac"] != y["amac"]:
        return False
    return True


def odeme_farki(a, b, capraz=False):
    """Aynı gün ve alıcı, tek başına ortak bir işlem göstermez."""
    if a["deger"] == b["deger"] or a["kip"] != b["kip"]:
        return None
    x, y = a["odeme"], b["odeme"]
    if any(x[k] != y[k] for k in ("birim", "toplam", "sira_no", "alici", "amac")):
        return None
    if capraz and (a["kisi"] != b["kisi"] or a["kisi"].startswith("1") or not x["alici"]):
        return None
    belirli = x["alici"] and a["zaman"] and b["zaman"] and (x["toplam"] or x["sira_no"])
    guc = "orta" if belirli else "düşük"
    neden = f'ödeme tutarı farkı ({a["anahtar"]}): {a["deger"]} ve {b["deger"]}'
    return guc, neden + (" (işlem belirsiz)" if not belirli else "")
