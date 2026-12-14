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

from on_isleme import kelimelere_ayir

GORELI_GUN = {"evvelsi": -2, "dün": -1, "bugün": 0, "yarın": 1}
GUN_ADLARI = ["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"]
AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos",
         "eylül", "ekim", "kasım", "aralık"]
DILIMLER = [("sabah", 1), ("öğlen", 2), ("öğle", 2), ("akşamüstü", 4), ("akşam", 5), ("gece", 6)]
SAAT_SOZ = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7,
            "sekiz": 8, "dokuz": 9, "on": 10, "onbir": 11, "oniki": 12}
BIRIMLER = {"hafta", "ay", "yıl", "sene"}
BIRIM_GUN = {"hafta": 7, "ay": 30, "yıl": 365}
# v0.1.3. "hafta sonu", "hafta içi" ve haftası belli gün ("geçen hafta salı")
HAFTA_KISMI = {"sonu": "sonu", "sonunda": "sonu", "sonuna": "sonu", "içi": "içi", "içinde": "içi"}
KISIM_GUNLERI = {"sonu": {5, 6}, "içi": {0, 1, 2, 3, 4}}
EKLER = ("ında", "inde", "unda", "ünde", "ya", "ye", "da", "de", "ta", "te", "a", "e",
         "u", "ü", "ı", "i", "dan", "den", "tan", "ten")


def _kok(k, sozluk):
    """'sekizde' -> 'sekiz', 'kasımda' -> 'kasım', 'pazartesiye' -> 'pazartesi'."""
    if k in sozluk:
        return k
    for ek in sorted(EKLER, key=len, reverse=True):
        if k.endswith(ek) and k[:-len(ek)] in sozluk:
            return k[:-len(ek)]
    return None


def _sayi_kok(k):
    """'8' -> 8, '8de' -> 8 (kesme işaretinden sonrası zaten atılmış olur)."""
    rakam = "".join(ch for ch in k if ch.isdigit())
    return int(rakam) if rakam and k.startswith(rakam) else None


def zaman_bul(cumle):
    """Döndürür: {'gun': .., 'dilim': .., 'saat': .., 'metin': ..} (bulunmayan alan None)."""
    return zaman_kelimelerden(kelimelere_ayir(cumle))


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
            parca.append({-2: "evvelsi gün", -1: "dün", 0: "bugün", 1: "yarın"}[deger])
        elif tur in ("hafta", "ay", "yıl"):
            parca.append(f"{'bu' if deger == 0 else 'geçen'} {tur}")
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


def zaman_kelimelerden(kel):
    """zaman_bul() ile aynı, ama hazır kelime listesi alır (yan cümle düzeyinde kullanmak için)."""
    z = {"gun": None, "dilim": None, "saat": None}
    parcalar = []
    for i, k in enumerate(kel):
        sonraki = kel[i + 1] if i + 1 < len(kel) else ""
        # göreli gün, olay günü ve hafta
        if k == "olay" and sonraki in ("günü", "gün", "gününde", "gecesi", "gece", "gecesinde", "akşamı", "akşam", "sabahı", "sabah"):
            z["gun"] = ("olay", "olay günü"); parcalar.append("olay günü")
        elif k == "o" and sonraki in ("gün", "günü", "günde", "gece", "gecesi", "gecesinde"):
            z["gun"] = ("olay", "o gün"); parcalar.append("o gün")
        elif k == "evvelsi" and sonraki.startswith("gün"):
            z["gun"] = ("göreli", -2); parcalar.append("evvelsi gün")
        elif k in ("dün", "bugün", "yarın") or _kok(k, {"dün", "bugün", "yarın"}):
            kk = _kok(k, {"dün", "bugün", "yarın"})
            z["gun"] = ("göreli", GORELI_GUN[kk]); parcalar.append(kk)
        elif k in ("geçen", "bu", "önceki") and _kok(sonraki, BIRIMLER):
            birim = _kok(sonraki, BIRIMLER)
            birim = "yıl" if birim == "sene" else birim
            z["gun"] = (birim, BIRIM_GUN[birim] * (0 if k == "bu" else -1))
            parcalar.append(f"{k} {birim}")
            ucuncu_k = kel[i + 2] if i + 2 < len(kel) else ""
            if birim == "hafta" and ucuncu_k in HAFTA_KISMI:
                z["gun"] = ("hafta kısmı", (HAFTA_KISMI[ucuncu_k], z["gun"][1]))
                parcalar[-1] += f" {HAFTA_KISMI[ucuncu_k]}"
        elif k == "hafta" and sonraki in HAFTA_KISMI and (i == 0 or kel[i - 1] not in ("geçen", "bu", "önceki")):
            z["gun"] = ("hafta kısmı", (HAFTA_KISMI[sonraki], None))
            parcalar.append(f"hafta {HAFTA_KISMI[sonraki]}")
        # gün adı
        elif _kok(k, set(GUN_ADLARI)):
            g = _kok(k, set(GUN_ADLARI))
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
            else:
                z["gun"] = ("gün adı", idx); parcalar.append(g)
        # tarih: sayı + ay adı
        elif _sayi_kok(k) and _kok(sonraki, set(AYLAR)):
            ay = _kok(sonraki, set(AYLAR))
            z["gun"] = ("tarih", (AYLAR.index(ay) + 1, _sayi_kok(k))); parcalar.append(f"{_sayi_kok(k)} {ay}")
        # gün dilimi ("öğleden sonra" özel durum)
        if k == "öğleden" and sonraki == "sonra":
            z["dilim"] = ("öğleden sonra", 3); parcalar.append("öğleden sonra")
        else:
            for ad, sira in DILIMLER:
                if k == ad or _kok(k, {ad}) == ad:
                    if not z["dilim"]:
                        z["dilim"] = (ad, sira); parcalar.append(ad)
                    break
        # saat: "saat X", "saat X:YY", "saat X.YY" ya da "X buçuk"
        ucuncu = kel[i + 2] if i + 2 < len(kel) else ""
        dorduncu = kel[i + 3] if i + 3 < len(kel) else ""
        if k == "saat" and sonraki:
            s = _sayi_kok(sonraki) or SAAT_SOZ.get(_kok(sonraki, set(SAAT_SOZ)) or "")
            if s is not None and 0 <= s <= 24:
                if _kok(ucuncu, {"buçuk"}):           # "saat dokuz buçukta"
                    z["saat"] = s + 0.5; parcalar.append(f"saat {s} buçuk")
                elif (ucuncu.isdigit() and len(ucuncu) == 2 and 0 <= int(ucuncu) < 60
                      and dorduncu not in ("kişi", "lira", "tl", "dolar", "euro", "dakika", "saniye", "yaş", "gün", "ay", "yıl")):
                    dk = int(ucuncu)
                    z["saat"] = s + dk / 60.0
                    parcalar.append(f"saat {s:02d}:{dk:02d}" if dk else f"saat {s}")
                else:
                    z["saat"] = float(s); parcalar.append(f"saat {s}")
        elif z["saat"] is None and _kok(sonraki, {"buçuk"}) and (SAAT_SOZ.get(k) or _sayi_kok(k)):
            s = SAAT_SOZ.get(k) or _sayi_kok(k)
            z["saat"] = s + 0.5; parcalar.append(f"{k} buçuk")
        elif z["saat"] is None and any(k == ad for ad, _ in DILIMLER) and sonraki:
            s = _sayi_kok(sonraki) or (SAAT_SOZ.get(_kok(sonraki, set(SAAT_SOZ)) or "") if sonraki.endswith(("da", "de", "ta", "te")) else None)
            if s and 1 <= s <= 24:
                z["saat"] = float(s); parcalar.append(f"saat {s}")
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
    return (1, deger if tur == "gün adı" else 100 + deger[0] * 31 + deger[1], dilim, saat)
