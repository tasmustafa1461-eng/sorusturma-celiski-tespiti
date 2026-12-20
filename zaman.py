"""Genişletilmiş zaman ifadeleri (taslak, v0.2).

v0.1 yalnızca "dün, bugün, sabah, akşam, saat 8" gibi tek kelimeleri tanır.
Bu modül şunları da tanır ve sıralanabilir bir anahtar üretir:
  - göreli gün: evvelsi gün, dün, bugün, yarın, geçen hafta, bu hafta
  - gün adı: pazartesi ... pazar (eklerle: "pazartesi günü", "salıya")
  - tarih: "3 Kasım", "3 Kasımda"
  - gün dilimi: sabah, öğlen, öğleden sonra, akşamüstü, akşam, gece
  - saat: "saat 8", "saat 8'de", "saat sekiz", "saat sekizde", "sekiz buçuk"

Bilinen sınır: zaman bağlamdan devralınmaz. "Saat sekiz gibi." cümlesi önceki
"Dün akşam" cümlesine bağlanmaz; gün bilgisi boş kalır.
"""
import datetime
import re

from on_isleme import kelimelere_ayir, kucult

GORELI_GUN = {"evvelsi": -2, "dün": -1, "bugün": 0, "yarın": 1}
GUN_ADLARI = ["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"]
AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos",
         "eylül", "ekim", "kasım", "aralık"]
DILIMLER = [("sabah", 1), ("öğlen", 2), ("öğle", 2), ("akşamüstü", 4), ("akşam", 5), ("gece", 6)]
SAAT_SOZ = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "dörd": 4, "beş": 5, "altı": 6, "yedi": 7,
            "sekiz": 8, "dokuz": 9, "on": 10, "onbir": 11, "oniki": 12, "yirmi": 20}
_GORELI_SAYI_SOZ = {
    **SAAT_SOZ,
    "onüç": 13, "ondört": 14, "onbeş": 15, "yirmi": 20, "otuz": 30,
}
_DAKIKA_SOZ = {
    "beş": 5, "on": 10, "onbeş": 15, "yirmi": 20, "yirmibeş": 25, "otuz": 30,
}
BIRIMLER = {"hafta", "ay", "yıl", "sene"}
BIRIM_GUN = {"hafta": 7, "ay": 30, "yıl": 365}
# v0.1.3. "hafta sonu", "hafta içi" ve haftası belli gün ("geçen hafta salı")
HAFTA_KISMI = {"sonu": "sonu", "sonunda": "sonu", "sonuna": "sonu", "içi": "içi", "içinde": "içi"}
KISIM_GUNLERI = {"sonu": {5, 6}, "içi": {0, 1, 2, 3, 4}}
EKLER = ("ında", "inde", "unda", "ünde", "ya", "ye", "yı", "yi", "yu", "yü",
         "da", "de", "ta", "te", "a", "e", "u", "ü", "ı", "i", "dan", "den", "tan", "ten")
_EKLER_SIRALI = tuple(sorted(EKLER, key=len, reverse=True))


def _kok(k, sozluk):
    """'sekizde' -> 'sekiz', 'kasımda' -> 'kasım', 'pazartesiye' -> 'pazartesi'."""
    if k in sozluk:
        return k
    for ek in _EKLER_SIRALI:
        if k.endswith(ek) and k[:-len(ek)] in sozluk:
            return k[:-len(ek)]
    return None


def _sayi_kok(k):
    """'8' -> 8, '8de' -> 8 (kesme işaretinden sonrası zaten atılmış olur)."""
    rakam = "".join(ch for ch in k if ch.isdigit())
    return int(rakam) if rakam and k.startswith(rakam) else None


_SAAT_NOKTALI_RE = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
_SAAT_TDK_NOKTA_RE = re.compile(
    r"(?<!\d\.)\b(\d{1,2})\.(\d{2})(?:['’][a-zçğıöşü]+)?\b(?!\.\d)"
    r"(?!\s*(?:lira|tl|dolar|euro|derece|°|km|metre|kg|cm|gram|litre|bin|milyon)\b)"
)
_SAAT_ARALIK_KONTROL_RE = re.compile(
    r"\b(\d{1,2})(?:[:.](\d{2}))?\s*(?:-|–|ile)\s*(\d{1,2})(?:[:.](\d{2}))?\b"
)
_SAAT_ARALIK_KADAR_RE = re.compile(
    r"(?<!\d\.)\b(\d{1,2})(?:[:.](\d{2}))?(?:['’]?(?:dan|den|tan|ten))\s+"
    r"(\d{1,2})(?:[:.](\d{2}))?(?:['’]?(?:a|e|ya|ye))?\s+kadar\b(?!\.\d)"
)
_SAAT_ARALIK_DILIM_BITIS = {
    "sabaha": 6.0,
    "öğlene": 12.0,
    "öğleye": 12.0,
    "akşama": 19.0,
    "geceye": 23.0,
    "gece yarısına": 24.0,
}
_SAAT_ARALIK_DILIM_RE = re.compile(
    r"(?<!\d\.)\b(\d{1,2})(?:[:.](\d{2}))?(?:['’]?(?:dan|den|tan|ten|da|de|ta|te))(?:\s+\w+){0,3}\s+"
    r"(sabaha|öğlene|öğleye|akşama|gece\s+yarısına|geceye)\s+kadar\b"
)

_DILIM_ARALIK = {
    "sabah": (5.0, 11.99),
    "öğlen": (11.0, 14.0),
    "öğle": (11.0, 14.0),
    "öğleden sonra": (12.0, 18.0),
    "akşamüstü": (16.0, 20.0),
    "akşam": (17.0, 23.99),
    "gece": (21.0, 24.0),  # ayrıca 0.0 <= s < 6.0
}


def saat_24_norm(saat, dilim_adi):
    """12 saatlik ifadeyi gün dilimine göre 24 saatlik karşılığına çevirir.
    Örn: ('akşam', 8.0) -> 20.0, ('öğleden sonra', 2.5) -> 14.5, ('gece', 11.0) -> 23.0."""
    if saat is None or not dilim_adi:
        return saat
    if dilim_adi in ("öğleden sonra", "akşamüstü", "akşam") and 1.0 <= saat < 12.0:
        return saat + 12.0
    if dilim_adi == "gece":
        if 9.0 <= saat < 12.0:
            return saat + 12.0
        if 12.0 <= saat < 13.0:
            return saat - 12.0
    return saat


def saat_dilimle_uyumlu(saat, dilim_adi):
    """24 saatlik bir saatin verilen gün dilimine düşüp düşmediğini kontrol eder."""
    if saat is None or not dilim_adi:
        return True
    if dilim_adi == "gece":
        return saat >= 21.0 or saat < 6.0
    aralik = _DILIM_ARALIK.get(dilim_adi)
    if not aralik:
        return True
    return aralik[0] <= saat <= aralik[1]


def saat_aralikta_mi(saat, aralik, tol=0.0):
    """24 saatlik bir saatin aralik=(s1, s2) içinde olup olmadığını kontrol eder.
    Gece yarısını geçen aralıkları (s1 > s2, örn. 23:30-02:00 veya 21:00-06:00) destekler."""
    if saat is None or not aralik:
        return False
    s1, s2 = aralik
    eps = 1e-6
    if s1 <= s2:
        return (s1 - tol - eps) <= saat <= (s2 + tol + eps)
    # Gece yarısını geçen aralık: [s1, 24.0] U [0.0, s2]
    return saat >= (s1 - tol - eps) or saat <= (s2 + tol + eps)


def gun_esit(g1, g2):
    """İki gün anahtarının aynı günü gösterip göstermediğini kontrol eder.
    ('takvim', (2026, 3, 14)) ile ('tarih', (3, 14)) aynı ay/gün için eşit sayılır."""
    if g1 == g2:
        return True
    if not g1 or not g2:
        return False
    (t1, d1), (t2, d2) = g1, g2
    if t1 == "takvim" and t2 == "tarih":
        return d1[1] == d2[0] and d1[2] == d2[1]
    if t2 == "takvim" and t1 == "tarih":
        return d2[1] == d1[0] and d2[2] == d1[1]
    if t1 == "ayin_gunu" and t2 == "takvim":
        return d1 == d2[2]
    if t2 == "ayin_gunu" and t1 == "takvim":
        return d2 == d1[2]
    if t1 == "ayin_gunu" and t2 == "tarih":
        return d1 == d2[1]
    if t2 == "ayin_gunu" and t1 == "tarih":
        return d2 == d1[1]
    if t1 == "hafta günü" and t2 == "gün adı":
        return d1[1] == d2
    if t2 == "hafta günü" and t1 == "gün adı":
        return d2[1] == d1
    return False


def ertesi_gun_mu(g1, g2):
    """g2, g1'in hemen ertesi takvim günü mü (örn. 12 Mart -> 13 Mart, dün -> bugün, cuma -> cumartesi)?"""
    if not g1 or not g2:
        return False
    (t1, d1), (t2, d2) = g1, g2
    if t1 == "göreli" and t2 == "göreli":
        return d2 == d1 + 1
    if t1 == "gün adı" and t2 == "gün adı":
        return d2 == (d1 + 1) % 7
    if t1 == "takvim" and t2 == "takvim":
        try:
            return (datetime.date(*d2) - datetime.date(*d1)).days == 1
        except ValueError:
            return False
    if t1 == "tarih" and t2 == "tarih":
        try:
            return (datetime.date(2024, d2[0], d2[1]) - datetime.date(2024, d1[0], d1[1])).days == 1
        except ValueError:
            return False
    if t1 == "takvim" and t2 == "tarih":
        try:
            nxt = datetime.date(*d1) + datetime.timedelta(days=1)
            return nxt.month == d2[0] and nxt.day == d2[1]
        except ValueError:
            return False
    if t1 == "tarih" and t2 == "takvim":
        try:
            prev = datetime.date(*d2) - datetime.timedelta(days=1)
            return prev.month == d1[0] and prev.day == d1[1]
        except ValueError:
            return False
    return False


def aralik_gun_uyumlu(g_aralik, aralik, g_nokta, s_nokta, tol=0.0):
    """Saat aralığı kapsaması için gün uyumu: gece yarısını geçen aralıklarda (s1 > s2)
    gece yarısı sonrası saatler (s_nokta <= s2) hem aynı gün hem ertesi gün ile uyumludur."""
    if g_aralik is None or g_nokta is None:
        return True
    if gun_esit(g_aralik, g_nokta) or gun_kapsar(g_aralik, g_nokta):
        return True
    if aralik and aralik[0] > aralik[1] and s_nokta is not None:
        if s_nokta <= aralik[1] + tol + 1e-6 and ertesi_gun_mu(g_aralik, g_nokta):
            return True
    return False


def zaman_esit(a, b, saat_tolerans_dk=0):
    """İki zaman_anahtari() çıktısının aynı zamanı gösterip göstermediğini kontrol eder.
    24 saat / 12 saat denkliğini, takvim/tarih denkliğini ve öğlen <-> 12:00 denkliğini gözetir.
    saat_tolerans_dk > 0 ise iki saat arasındaki fark bu dakika sınırının içindeyse eşit sayılır."""
    if a == b:
        return True
    if a is None or b is None:
        return False
    (g1, d1, s1), (g2, d2, s2) = a, b
    if not gun_esit(g1, g2):
        return False
    if s1 is not None and s2 is not None:
        tol = (saat_tolerans_dk / 60.0) if saat_tolerans_dk > 0 else 0.0
        if abs(s1 - s2) > tol + 1e-6:
            return False
        if d1 is None or d2 is None or d1 == d2:
            return True
        return saat_dilimle_uyumlu(s1, d1) and saat_dilimle_uyumlu(s2, d2)
    # "öğlen" / "öğle" (saat=None) <-> "12:00" / "öğlen 12:00" (saat=12.0) denkliği
    if s1 is None and s2 is not None and abs(s2 - 12.0) <= 1e-6:
        if d1 in ("öğlen", "öğle") and d2 in (None, "öğlen", "öğle"):
            return True
    if s2 is None and s1 is not None and abs(s1 - 12.0) <= 1e-6:
        if d2 in ("öğlen", "öğle") and d1 in (None, "öğlen", "öğle"):
            return True
    return False


def _gecerli_saat_araligi(s1, s2):
    """Normal (s1 < s2) veya gece yarısını geçen (s1 >= 18.0 ve s2 <= 12.0) aralık geçerlidir."""
    if not (0.0 <= s1 <= 24.0 and 0.0 <= s2 <= 24.0):
        return False
    if s1 < s2:
        return True
    return s1 >= 18.0 and s2 <= 12.0


def _metinden_saat_araligi_bul(cumle):
    """'14:00 ile 18:00 arasında', '23:30'dan 02:00'ye kadar', '21:00'den sabaha kadar' veya '14:00-18:00'
    aralığından (bas, bit, etiket) döndürür."""
    metin_kucuk = kucult(cumle)
    for desen in (_SAAT_ARALIK_KONTROL_RE, _SAAT_ARALIK_KADAR_RE):
        m = desen.search(metin_kucuk)
        if not m:
            continue
        h1, dk1 = int(m.group(1)), int(m.group(2)) if m.group(2) else 0
        h2, dk2 = int(m.group(3)), int(m.group(4)) if m.group(4) else 0
        if not (0 <= h1 <= 24 and 0 <= h2 <= 24 and 0 <= dk1 < 60 and 0 <= dk2 < 60):
            continue
        s1, s2 = h1 + dk1 / 60.0, h2 + dk2 / 60.0
        if _gecerli_saat_araligi(s1, s2):
            return s1, s2, f"{h1:02d}:{dk1:02d}-{h2:02d}:{dk2:02d}"
    m_d = _SAAT_ARALIK_DILIM_RE.search(metin_kucuk)
    if m_d:
        h1, dk1 = int(m_d.group(1)), int(m_d.group(2)) if m_d.group(2) else 0
        if 0 <= h1 <= 24 and 0 <= dk1 < 60:
            s1 = h1 + dk1 / 60.0
            bitis_anahtar = re.sub(r"\s+", " ", m_d.group(3))
            s2 = _SAAT_ARALIK_DILIM_BITIS.get(bitis_anahtar)
            if s2 is not None and _gecerli_saat_araligi(s1, s2):
                h2, dk2 = int(s2), int(round((s2 % 1) * 60))
                return s1, s2, f"{h1:02d}:{dk1:02d}-{h2:02d}:{dk2:02d}"
    m_it = re.search(
        r"(?:saat\s+)?(\d{1,2})(?:[:.](\d{2}))?(?:['’]?(?:dan|den|tan|ten))\s+(?:itibaren|beri)\b",
        metin_kucuk,
    )
    if m_it:
        h1, dk1 = int(m_it.group(1)), int(m_it.group(2)) if m_it.group(2) else 0
        if 0 <= h1 < 24 and 0 <= dk1 < 60:
            s1 = h1 + dk1 / 60.0
            return s1, 24.0, f"{h1:02d}:{dk1:02d}-24:00"
    return None, None, None


def _metinden_saat_bul(cumle):
    """'14:30', '00:30' veya TDK '14.30' biçimindeki saati 'saat' kelimesi olmadan da bulur."""
    metin_kucuk = kucult(cumle)
    if _metinden_saat_araligi_bul(cumle)[0] is not None:
        return None, None
    for desen in (_SAAT_NOKTALI_RE, _SAAT_TDK_NOKTA_RE):
        m = desen.search(metin_kucuk)
        if not m:
            continue
        h, dk = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 24 and 0 <= dk < 60 and not (h == 24 and dk > 0):
            return h + dk / 60.0, f"saat {h:02d}:{dk:02d}"
    return None, None


_TARIH_METIN_TR = re.compile(r"(?<!\d)(\d{1,2})[./](\d{1,2})[./]((?:19|20)\d{2})(?!\d)")
_TARIH_METIN_ISO = re.compile(r"(?<!\d)((?:19|20)\d{2})-(\d{1,2})-(\d{1,2})(?!\d)")


def _metinden_tarih_bul(cumle):
    """'14.12.2026', '14/12/2026' veya '2026-12-14' sayısal tarihini ('takvim', (Y, A, G)) olarak döndürür."""
    m = _TARIH_METIN_TR.search(cumle)
    if m:
        g, a, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            datetime.date(y, a, g)
            return ("takvim", (y, a, g)), f"{g:02d}.{a:02d}.{y}"
        except ValueError:
            pass
    m = _TARIH_METIN_ISO.search(cumle)
    if m:
        y, a, g = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            datetime.date(y, a, g)
            return ("takvim", (y, a, g)), f"{y}-{a:02d}-{g:02d}"
        except ValueError:
            pass
    return None, None


from functools import lru_cache


@lru_cache(maxsize=4096)
def _zaman_bul_onbellekli(cumle):
    z = zaman_kelimelerden(kelimelere_ayir(cumle))
    if z["gun"] is None:
        gun_t, tarih_etiket = _metinden_tarih_bul(cumle)
        if gun_t is not None:
            z["gun"] = gun_t
            z["metin"] = f"{tarih_etiket}, {z['metin']}" if z["metin"] else tarih_etiket
    s1, s2, aralik_etiket = _metinden_saat_araligi_bul(cumle)
    if s1 is not None and s2 is not None:
        dilim_adi = z["dilim"][0] if z["dilim"] else None
        s1_n = saat_24_norm(s1, dilim_adi)
        s2_n = s2 if s1 > s2 else saat_24_norm(s2, dilim_adi)
        z["aralik"] = (s1_n, s2_n)
        if z["saat"] is None:
            z["saat"] = s1_n
        if aralik_etiket and (not z["metin"] or aralik_etiket not in z["metin"]):
            z["metin"] = f"{z['metin']}, {aralik_etiket}" if z["metin"] else aralik_etiket
    else:
        z["aralik"] = None
    if z["saat"] is None:
        saat, etiket = _metinden_saat_bul(cumle)
        if saat is not None:
            dilim_adi = z["dilim"][0] if z["dilim"] else None
            z["saat"] = saat_24_norm(saat, dilim_adi)
            z["metin"] = f"{z['metin']}, {etiket}" if z["metin"] else etiket
    return z


def zaman_bul(cumle):
    """Döndürür: {'gun': .., 'dilim': .., 'saat': .., 'metin': .., 'aralik': ..} (bulunmayan alan None)."""
    return dict(_zaman_bul_onbellekli(cumle))


def zaman_anahtari(z):
    """Karşılaştırma için zaman: (gun, dilim adı, saat). Hiç zaman yoksa None.
    İki anahtar yalnız EŞİTSE aynı zaman dilimi sayılır ('dün' ile 'dün akşam' eşit değildir)."""
    if not (z["gun"] or z["dilim"] or z["saat"] is not None):
        return None
    return (z["gun"], z["dilim"][0] if z["dilim"] else None, z["saat"])


def anahtar_metni(anahtar):
    """zaman_anahtari() çıktısını okunur yazar: (('göreli', -1), 'akşam', None) -> 'dün, akşam'."""
    if anahtar is None:
        return "belirtilmemiş"
    gun, dilim, saat = anahtar
    parca = []
    if gun:
        tur, deger = gun
        if tur == "göreli":
            ozel = {-2: "evvelsi gün", -1: "dün", 0: "bugün", 1: "yarın"}
            if deger in ozel:
                parca.append(ozel[deger])
            elif deger < 0:
                parca.append(f"{-deger} gün önce")
            else:
                parca.append(f"{deger} gün sonra")
        elif tur in ("hafta", "ay", "yıl"):
            onek = "bu" if deger == 0 else ("sonraki" if deger > 0 else "geçen")
            parca.append(f"{onek} {tur}")
        elif tur == "ayin_gunu":
            parca.append(f"ayın {deger}. günü")
        elif tur == "gün adı":
            parca.append(GUN_ADLARI[deger])
        elif tur == "hafta günü":
            parca.append(f"{_hafta_on_eki(deger[0])}hafta {GUN_ADLARI[deger[1]]}")
        elif tur == "hafta kısmı":
            parca.append(f"{_hafta_on_eki(deger[1])}hafta {deger[0]}")
        elif tur == "takvim":
            parca.append(f"{deger[0]}-{deger[1]:02d}-{deger[2]:02d}")
        elif tur == "olay":
            parca.append(deger)
        else:
            parca.append(f"{deger[1]} {AYLAR[deger[0] - 1]}")
    if dilim:
        parca.append(dilim)
    if saat is not None:
        parca.append(f"saat {saat:g}")
    return ", ".join(parca)


def _hafta_on_eki(ofset):
    return "" if ofset is None else "bu " if ofset == 0 else "geçen "


_TARIH_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
_TARIH_TR = re.compile(r"^(\d{1,2})[./](\d{1,2})[./](\d{4})$")


def _tarih_coz(metin):
    """'2026-12-13' veya '13.12.2026' biçiminden datetime.date döndürür; geçersizse None."""
    if not metin:
        return None
    s = str(metin).strip()
    m = _TARIH_ISO.match(s)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = _TARIH_TR.match(s)
    if m:
        try:
            return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    return None


def goreliyi_sabitle(anahtar, ifade_tarihi):
    """İfade tarihi biliniyorsa ('göreli', -1) gibi göreli günü mutlak ('takvim', (Y, A, G)) gününe çevirir."""
    if anahtar is None or not ifade_tarihi:
        return anahtar
    gun, dilim, saat = anahtar
    if gun and gun[0] == "göreli":
        baz = _tarih_coz(ifade_tarihi)
        if baz is not None:
            hedef = baz + datetime.timedelta(days=gun[1])
            return (("takvim", (hedef.year, hedef.month, hedef.day)), dilim, saat)
    return anahtar


def gun_kapsar(genis, dar):
    """v0.1.3. 'genis' gün ifadesi 'dar' olanı içine alıyor mu? Yalnız hafta → gün ilişkisi:
    "geçen hafta" ⊇ "geçen hafta salı", "hafta sonu" ⊇ "cumartesi", "hafta içi" ⊇ "bu hafta salı".
    Haftası belirsiz bir gün ("salı"), haftası belli bir kısımla ("geçen hafta sonu") ilişkilendirilmez."""
    if not genis or not dar:
        return False
    (gt, gd), (dt, dd) = genis, dar
    if gt == "hafta":
        if gd == 0 and dt == "göreli" and dd in (-1, 0):
            return True
        return (dt == "hafta günü" and dd[0] == gd) or (dt == "hafta kısmı" and dd[1] == gd)
    if gt == "hafta kısmı":
        kisim, ofset = gd
        if dt == "gün adı":
            return ofset is None and dd in KISIM_GUNLERI[kisim]
        if dt == "hafta günü":
            return (ofset is None or ofset == dd[0]) and dd[1] in KISIM_GUNLERI[kisim]
    return False


def _saat_degeri(k):
    """'5', '5e', 'beşe', 'dörde', 'üçü' -> saat tamsayısı (0..24); değilse None."""
    s = _sayi_kok(k)
    if s is None:
        s = SAAT_SOZ.get(_kok(k, SAAT_SOZ) or "")
    return s if (s is not None and 0 <= s <= 24) else None


def zaman_kelimelerden(kel):
    """zaman_bul() ile aynı, ama hazır kelime listesi alır (yan cümle düzeyinde kullanmak için)."""
    return dict(_zaman_kelimelerden_onbellekli(tuple(kel)))


@lru_cache(maxsize=4096)
def _zaman_kelimelerden_onbellekli(kel):
    z = {"gun": None, "dilim": None, "saat": None}
    parcalar = []
    atla_gun_idx = set()
    for i, k in enumerate(kel):
        if i in atla_gun_idx:
            continue
        sonraki = kel[i + 1] if i + 1 < len(kel) else ""
        ucuncu = kel[i + 2] if i + 2 < len(kel) else ""
        dorduncu = kel[i + 3] if i + 3 < len(kel) else ""
        # sayısal tarih (kelimelere_ayir nokta/çizgiden böler): "14.12.2026" -> ["14", "12", "2026"] veya "2026-12-14"
        if (k.isdigit() and sonraki.isdigit() and ucuncu.isdigit()
                and len(ucuncu) == 4 and ucuncu.startswith(("19", "20"))
                and 1 <= int(k) <= 31 and 1 <= int(sonraki) <= 12):
            try:
                datetime.date(int(ucuncu), int(sonraki), int(k))
                z["gun"] = ("takvim", (int(ucuncu), int(sonraki), int(k)))
                parcalar.append(f"{int(k):02d}.{int(sonraki):02d}.{ucuncu}")
                atla_gun_idx.update((i + 1, i + 2))
                continue
            except ValueError:
                pass
        if (k.isdigit() and sonraki.isdigit() and ucuncu.isdigit()
                and len(k) == 4 and k.startswith(("19", "20"))
                and 1 <= int(sonraki) <= 12 and 1 <= int(ucuncu) <= 31):
            try:
                datetime.date(int(k), int(sonraki), int(ucuncu))
                z["gun"] = ("takvim", (int(k), int(sonraki), int(ucuncu)))
                parcalar.append(f"{k}-{int(sonraki):02d}-{int(ucuncu):02d}")
                atla_gun_idx.update((i + 1, i + 2))
                continue
            except ValueError:
                pass
        # göreli gün, olay günü ve hafta
        if k == "olay" and sonraki in ("günü", "gün", "gününde", "gecesi", "gece", "gecesinde", "akşamı", "akşam", "sabahı", "sabah"):
            z["gun"] = ("olay", "olay günü"); parcalar.append("olay günü")
        elif k == "o" and sonraki in ("gün", "günü", "günde", "gece", "gecesi", "gecesinde"):
            z["gun"] = ("olay", "o gün"); parcalar.append("o gün")
        elif k == "evvelsi" and sonraki.startswith("gün"):
            z["gun"] = ("göreli", -2); parcalar.append("evvelsi gün")
        elif sonraki == "gün" and ucuncu in ("önce", "sonra"):
            n = _sayi_kok(k)
            if n is None:
                n = _GORELI_SAYI_SOZ.get(k)
            if n is not None and 1 <= n <= 30:
                ofset = -n if ucuncu == "önce" else n
                z["gun"] = ("göreli", ofset)
                parcalar.append(f"{n} gün {ucuncu}")
        elif k in ("dün", "bugün", "yarın") or _kok(k, {"dün", "bugün", "yarın"}):
            kk = _kok(k, {"dün", "bugün", "yarın"})
            z["gun"] = ("göreli", GORELI_GUN[kk]); parcalar.append(kk)
        elif k == "ayın" and sonraki.isdigit() and 1 <= int(sonraki) <= 31:
            g_no = int(sonraki)
            z["gun"] = ("ayin_gunu", g_no)
            parcalar.append(f"ayın {g_no}. günü")
            atla_gun_idx.add(i + 1)
        elif k in ("ertesi", "sonraki") and _kok(sonraki, BIRIMLER):
            birim = _kok(sonraki, BIRIMLER)
            birim = "yıl" if birim == "sene" else birim
            z["gun"] = (birim, BIRIM_GUN[birim])
            parcalar.append(f"{k} {birim}")
            atla_gun_idx.add(i + 1)
        elif k in ("geçen", "bu", "önceki") and _kok(sonraki, BIRIMLER):
            birim = _kok(sonraki, BIRIMLER)
            birim = "yıl" if birim == "sene" else birim
            z["gun"] = (birim, BIRIM_GUN[birim] * (0 if k == "bu" else -1))
            parcalar.append(f"{k} {birim}")
            if birim == "hafta" and ucuncu in HAFTA_KISMI:
                z["gun"] = ("hafta kısmı", (HAFTA_KISMI[ucuncu], z["gun"][1]))
                parcalar[-1] += f" {HAFTA_KISMI[ucuncu]}"
        elif k in ("geçen", "bu", "önceki") and _kok(sonraki, set(GUN_ADLARI)):
            g = _kok(sonraki, set(GUN_ADLARI))
            idx = GUN_ADLARI.index(g)
            ofset = 0 if k == "bu" else -7
            z["gun"] = ("hafta günü", (ofset, idx))
            parcalar.append(f"{k} {g}")
            atla_gun_idx.add(i + 1)
        elif k == "hafta" and sonraki in HAFTA_KISMI and (i == 0 or kel[i - 1] not in ("geçen", "bu", "önceki")):
            z["gun"] = ("hafta kısmı", (HAFTA_KISMI[sonraki], None))
            parcalar.append(f"hafta {HAFTA_KISMI[sonraki]}")
        # gün adı ("pazara/pazarda/pazardan" mekân anlamını gün adı sanıp mevcut günü ezme)
        elif i not in atla_gun_idx and _kok(k, set(GUN_ADLARI)):
            g = _kok(k, set(GUN_ADLARI))
            if g == "pazar" and k != "pazar" and sonraki not in ("günü", "gün", "sabahı", "sabah", "öğlen", "öğle", "akşamı", "akşam", "gecesi", "gece"):
                pass
            else:
                idx = GUN_ADLARI.index(g)
                onceki_gun = z["gun"]
                ofset = None
                if onceki_gun and onceki_gun[0] == "hafta":
                    ofset = onceki_gun[1]
                elif onceki_gun and onceki_gun[0] == "hafta kısmı":
                    ofset = onceki_gun[1][1]
                if ofset is not None:
                    z["gun"] = ("hafta günü", (ofset, idx))
                    parcalar[-1] = f"{parcalar[-1].split(' hafta')[0]} hafta {g}"
                elif onceki_gun is None or onceki_gun[0] not in ("göreli", "takvim", "olay"):
                    z["gun"] = ("gün adı", idx); parcalar.append(g)
        # tarih: sayı + ay adı (+ opsiyonel 4 haneli yıl: "14 Mart 2026" -> ('takvim', (2026, 3, 14)))
        elif _sayi_kok(k) and _kok(sonraki, set(AYLAR)):
            ay = _kok(sonraki, set(AYLAR))
            gun_no = _sayi_kok(k)
            ay_no = AYLAR.index(ay) + 1
            if ucuncu.isdigit() and len(ucuncu) == 4 and ucuncu.startswith(("19", "20")):
                try:
                    datetime.date(int(ucuncu), ay_no, gun_no)
                    z["gun"] = ("takvim", (int(ucuncu), ay_no, gun_no))
                    parcalar.append(f"{gun_no} {ay} {ucuncu}")
                    atla_gun_idx.add(i + 2)
                    continue
                except ValueError:
                    pass
            z["gun"] = ("tarih", (ay_no, gun_no)); parcalar.append(f"{gun_no} {ay}")
        # gün dilimi ("gece yarısı" ve "öğleden sonra" özel durumları)
        if k == "gece" and _kok(sonraki, {"yarısı", "yarı"}):
            z["dilim"] = ("gece", 6)
            if z["saat"] is None:
                z["saat"] = 0.0
            parcalar.append("gece yarısı")
        elif k == "öğleden" and sonraki == "sonra":
            z["dilim"] = ("öğleden sonra", 3); parcalar.append("öğleden sonra")
        else:
            for ad, sira in DILIMLER:
                if k == ad or _kok(k, {ad}) == ad:
                    if not z["dilim"]:
                        z["dilim"] = (ad, sira); parcalar.append(ad)
                    break
        # saat: "saat X", "saat on iki", "saat yirmi üç", "saat X:YY", "X buçuk", "X'e çeyrek kala"
        if k == "saat" and sonraki:
            s = _saat_degeri(sonraki)
            s_uc, s_dort = ucuncu, dorduncu
            if sonraki in ("on", "yirmi") and ucuncu:
                ikinci_k = _kok(ucuncu, {"bir", "iki", "üç", "dört", "dörd", "beş", "altı", "yedi", "sekiz", "dokuz"})
                if ikinci_k and not (sonraki == "yirmi" and SAAT_SOZ[ikinci_k] > 4):
                    s = (10 if sonraki == "on" else 20) + SAAT_SOZ[ikinci_k]
                    s_uc = kel[i + 3] if i + 3 < len(kel) else ""
                    s_dort = kel[i + 4] if i + 4 < len(kel) else ""
            if s is not None:
                if _kok(s_uc, {"buçuk"}):           # "saat dokuz buçukta"
                    z["saat"] = s + 0.5; parcalar.append(f"saat {s} buçuk")
                elif s_uc == "çeyrek" and s_dort in ("kala", "geçe", "geçiyor"):
                    if s_dort == "kala":
                        z["saat"] = (s - 0.25) if s > 0 else 23.75
                        parcalar.append(f"saat {s} çeyrek kala")
                    else:
                        z["saat"] = s + 0.25
                        parcalar.append(f"saat {s} çeyrek geçe")
                elif (s_uc in _DAKIKA_SOZ or (s_uc.isdigit() and 1 <= int(s_uc) <= 55)) and s_dort in ("kala", "geçe", "geçiyor"):
                    dk_val = _DAKIKA_SOZ[s_uc] if s_uc in _DAKIKA_SOZ else int(s_uc)
                    if s_dort == "kala":
                        z["saat"] = ((s - dk_val / 60.0) % 24.0)
                        parcalar.append(f"saat {s} {dk_val} kala")
                    else:
                        z["saat"] = s + dk_val / 60.0
                        parcalar.append(f"saat {s} {dk_val} geçe")
                elif (s_uc.isdigit() and len(s_uc) == 2 and 0 <= int(s_uc) < 60
                      and s_dort not in ("kişi", "lira", "tl", "dolar", "euro", "dakika", "saniye", "yaş", "gün", "ay", "yıl")):
                    dk = int(s_uc)
                    z["saat"] = s + dk / 60.0
                    parcalar.append(f"saat {s:02d}:{dk:02d}" if dk else f"saat {s}")
                else:
                    z["saat"] = float(s); parcalar.append(f"saat {s}")
        elif z["saat"] is None and sonraki == "çeyrek" and ucuncu in ("kala", "geçe", "geçiyor"):
            s = _saat_degeri(k)
            if s is not None:
                # "on bire çeyrek kala" / "on ikiyi çeyrek geçe"
                if i > 0 and kel[i - 1] == "on" and s in (1, 2):
                    s += 10
                if ucuncu == "kala":
                    z["saat"] = (s - 0.25) if s > 0 else 23.75
                    parcalar.append(f"{k} çeyrek kala")
                else:
                    z["saat"] = s + 0.25
                    parcalar.append(f"{k} çeyrek geçe")
        elif z["saat"] is None and (sonraki in _DAKIKA_SOZ or (sonraki.isdigit() and 1 <= int(sonraki) <= 55)) and ucuncu in ("kala", "geçe", "geçiyor"):
            s = _saat_degeri(k)
            if s is not None:
                if i > 0 and kel[i - 1] == "on" and s in (1, 2):
                    s += 10
                dk_val = _DAKIKA_SOZ[sonraki] if sonraki in _DAKIKA_SOZ else int(sonraki)
                if ucuncu == "kala":
                    z["saat"] = ((s - dk_val / 60.0) % 24.0)
                    parcalar.append(f"{k} {dk_val} kala")
                else:
                    z["saat"] = s + dk_val / 60.0
                    parcalar.append(f"{k} {dk_val} geçe")
        elif z["saat"] is None and _kok(sonraki, {"buçuk"}):
            s = SAAT_SOZ.get(k)
            if s is None:
                s = _sayi_kok(k)
            if s is not None and 0 <= s <= 24:
                if i > 0 and kel[i - 1] == "on" and s in (1, 2):
                    s += 10
                z["saat"] = s + 0.5; parcalar.append(f"{k} buçuk")
        elif z["saat"] is None and any(k == ad for ad, _ in DILIMLER) and sonraki:
            s = _sayi_kok(sonraki)
            if s is None and sonraki.endswith(("da", "de", "ta", "te")):
                s = SAAT_SOZ.get(_kok(sonraki, set(SAAT_SOZ)) or "")
            if s is not None and 0 <= s <= 24:
                if (ucuncu.isdigit() and len(ucuncu) == 2 and 0 <= int(ucuncu) < 60
                        and dorduncu not in ("kişi", "lira", "tl", "dolar", "euro", "dakika", "saniye", "yaş", "gün", "ay", "yıl")):
                    dk = int(ucuncu)
                    z["saat"] = s + dk / 60.0
                    parcalar.append(f"saat {s:02d}:{dk:02d}" if dk else f"saat {s}")
                else:
                    z["saat"] = float(s); parcalar.append(f"saat {s}")
    if z["saat"] is not None and z["dilim"]:
        z["saat"] = saat_24_norm(z["saat"], z["dilim"][0])
    z["metin"] = ", ".join(dict.fromkeys(parcalar)) or None
    return z


def siralama_anahtari(z):
    """Zaman çizelgesi için sıralama. Göreli günler kendi aralarında sıralanır;
    gün adı ve tarih göreli günlerle KIYASLANAMAZ, ayrı grupta tutulur. Zamanı olmayan en sonda."""
    dilim = z["dilim"][1] if z["dilim"] else 0
    saat = z["saat"] if z["saat"] is not None else -1
    if not z["gun"]:
        return (3 if z["saat"] is None and not z["dilim"] else 2, 0, dilim, saat)
    tur, deger = z["gun"]
    if tur in ("göreli", "hafta", "ay", "yıl"):
        return (0, deger, dilim, saat)
    if tur == "hafta günü":
        return (0, deger[0] + deger[1] / 10, dilim, saat)
    if tur == "hafta kısmı":
        return (0 if deger[1] is not None else 1, (deger[1] or 0) + (0.5 if deger[0] == "sonu" else 0), dilim, saat)
    if tur == "olay":
        return (1, 50, dilim, saat)
    if tur == "takvim":
        return (1, 10000 + deger[0] * 400 + deger[1] * 32 + deger[2], dilim, saat)
    if tur == "ayin_gunu":
        return (1, 60 + deger, dilim, saat)
    return (1, deger if tur == "gün adı" else 100 + deger[0] * 31 + deger[1], dilim, saat)


# ---------------------------------------------------------------------------
# Satırlar Arası Zaman Mirası (Cross-line Temporal Inheritance)
# ---------------------------------------------------------------------------

_GORELI_BAGLAM_KALIPLAR = [
    # +1 gün: "ertesi sabah", "ertesi gün", "bir sonraki gün", "sonraki akşam"
    (re.compile(r"\b(?:bir\s+)?(?:ertesi|sonraki)\s+(gün\w*|sabah\w*|öğle\w*|akşam\w*|gece\w*)\b", re.IGNORECASE), 1),
    # -1 gün: "bir önceki gün", "önceki gece"
    (re.compile(r"\b(?:bir\s+)?önceki\s+(gün\w*|sabah\w*|öğle\w*|akşam\w*|gece\w*)\b", re.IGNORECASE), -1),
    # 0 gün: "aynı gün", "aynı gece", "o gece", "o sabah", "o akşam", "o gün"
    (re.compile(r"\b(?:aynı|o)\s+(gün\w*|sabah\w*|öğle\w*|akşam\w*|gece\w*)\b", re.IGNORECASE), 0),
]


def gun_kaydir(gun, ofset_gun):
    """Bir gün anahtarını `ofset_gun` (+1, -1, 0 vb.) kadar kaydırır; kaydırılamazsa None döner."""
    if not gun:
        return None
    if ofset_gun == 0:
        return gun
    tur, deger = gun
    if tur == "takvim":
        try:
            yeni = datetime.date(*deger) + datetime.timedelta(days=ofset_gun)
            return ("takvim", (yeni.year, yeni.month, yeni.day))
        except ValueError:
            return None
    if tur == "tarih":
        try:
            # Artık yıl (2024) referans alınarak ay-gün kaydırması güvenli yapılır
            yeni = datetime.date(2024, deger[0], deger[1]) + datetime.timedelta(days=ofset_gun)
            return ("tarih", (yeni.month, yeni.day))
        except ValueError:
            return None
    if tur == "göreli":
        return ("göreli", deger + ofset_gun)
    if tur == "gün adı":
        return ("gün adı", (deger + ofset_gun) % 7)
    if tur == "hafta günü":
        hafta_ofset, idx = deger
        toplam = idx + ofset_gun
        yeni_hafta = hafta_ofset + (toplam // 7) * 7 if hafta_ofset is not None else None
        return ("hafta günü", (yeni_hafta, toplam % 7))
    return None


def gun_metne_cevir(gun):
    """Gün anahtarını Türkçe ifade metnine çevirir: ('tarih', (3, 13)) -> '13 Mart'."""
    if not gun:
        return None
    tur, deger = gun
    if tur == "takvim":
        return f"{deger[2]:02d}.{deger[1]:02d}.{deger[0]}"
    if tur == "tarih":
        return f"{deger[1]} {AYLAR[deger[0] - 1].capitalize()}"
    if tur == "göreli":
        ozel = {-2: "evvelsi gün", -1: "dün", 0: "bugün", 1: "yarın"}
        if deger in ozel:
            return ozel[deger]
        return f"{-deger} gün önce" if deger < 0 else f"{deger} gün sonra"
    if tur == "gün adı":
        return GUN_ADLARI[deger]
    if tur == "hafta günü":
        return f"{_hafta_on_eki(deger[0])}hafta {GUN_ADLARI[deger[1]]}"
    return None


def goreli_baglam_bul(cumle):
    """Cümlede 'ertesi sabah / aynı gece / o gün / bir önceki akşam' gibi satırlar arası
    göreli zaman bağlacı varsa (eslesme, ofset_gun, dilim_kelimesi) döndürür; yoksa None."""
    if not cumle:
        return None
    for desen, ofset in _GORELI_BAGLAM_KALIPLAR:
        m = desen.search(cumle)
        if m:
            parca = kucult(m.group(1))
            dilim = None
            if parca.startswith("sabah"):
                dilim = "sabah"
            elif parca.startswith("öğle"):
                dilim = "öğlen"
            elif parca.startswith("akşam"):
                dilim = "akşam"
            elif parca.startswith("gece"):
                dilim = "gece"
            return m, ofset, dilim
    return None


def zaman_mirasi_uygula(konusma):
    """Aynı konuşmacının önceki satırlarındaki açık tarih/gün bilgisini sonraki satırlardaki
    'ertesi sabah', 'ertesi gün', 'aynı gece', 'o akşam', 'bir önceki gün' gibi göreli
    bağlaçlara miras bırakır.

    Orijinal `konusma` listesini değiştirmez; (mirasli_konusma, miras_kayitlari) döndürür.
    """
    from on_isleme import konusmaci_anahtari

    sonuc = []
    miraslar = []
    # konusmaci_anahtari -> (gun_anahtari, kaynak_sira)
    son_gun_kisiye = {}

    for s in konusma or []:
        kopya = dict(s)
        cumle = s.get("cumle", "")
        ka = konusmaci_anahtari(s.get("konusmaci", ""))
        zb = zaman_bul(cumle)
        acik_gun = zb.get("gun")
        # ('olay', 'o gün') gibi ifadeler önceki somut tarihten miras alabilir
        somut_gun_var = acik_gun is not None and acik_gun[0] in ("takvim", "tarih", "göreli", "gün adı", "hafta günü")

        onceki = son_gun_kisiye.get(ka)
        baglam = goreli_baglam_bul(cumle)

        if not somut_gun_var and baglam and onceki:
            m, ofset, dilim = baglam
            onceki_gun, kaynak_sira = onceki
            yeni_gun = gun_kaydir(onceki_gun, ofset)
            gun_metni = gun_metne_cevir(yeni_gun) if yeni_gun else None
            if yeni_gun and gun_metni:
                yerine = f"{gun_metni} {dilim}" if dilim else gun_metni
                yeni_cumle = cumle[:m.start()] + yerine + cumle[m.end():]
                kopya["cumle"] = yeni_cumle
                kopya["zaman_miras"] = {
                    "gun": yeni_gun,
                    "kaynak_sira": kaynak_sira,
                    "ofset": ofset,
                    "etiket": yerine,
                    "orijinal_ifade": m.group(0),
                }
                miraslar.append({
                    "sira": s.get("sira"),
                    "konusmaci": s.get("konusmaci"),
                    "kaynak_sira": kaynak_sira,
                    "orijinal_ifade": m.group(0),
                    "cozulmus_tarih": yerine,
                    "orijinal": cumle,
                    "cozulmus": yeni_cumle,
                })
                son_gun_kisiye[ka] = (yeni_gun, s.get("sira"))
        elif somut_gun_var:
            son_gun_kisiye[ka] = (acik_gun, s.get("sira"))
        elif onceki and (zb.get("saat") is not None or zb.get("dilim") is not None):
            # Açık göreli bağlaç yoksa metni değiştirme (FP riskini sıfır tut), yalnız örtük miras meta verisi ekle
            kopya["zaman_miras"] = {
                "gun": onceki[0],
                "kaynak_sira": onceki[1],
                "ofset": 0,
                "etiket": gun_metne_cevir(onceki[0]),
                "ortuk": True,
            }

        sonuc.append(kopya)

    return sonuc, miraslar
