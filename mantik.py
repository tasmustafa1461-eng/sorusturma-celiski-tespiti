"""Sembolik mantık ve ön koşul çelişki motoru (yapay zekâsız, saf Python).

bilgi_tabani.json içindeki:
  1. Sayısal koşullar (örn. 47 derece -> kar=False)
  2. Durum tetikleyicileri (örn. elektrik kesik -> elektrik=False, kurak -> kar=False)
  3. Eylem ön koşulları (örn. kayak -> kar=True, fırın -> elektrik=True)
üzerinden aynı konuşmacının beyanları arasındaki mantıksal/fiziksel çelişkileri yakalar.
"""
from functools import lru_cache
import json
import os
import re

from on_isleme import kaynak_klasoru, konusmaci_anahtari, konusmaci_temel_adi, kucult
from zaman import aralik_gun_uyumlu, gun_esit, gun_kapsar, saat_aralikta_mi, saat_dilimle_uyumlu, zaman_anahtari, zaman_bul, zaman_esit

_TABAN_YOLU = os.path.join(kaynak_klasoru(), "bilgi_tabani.json")
_ONBELLEK = None

_YAN_BAGLAC = re.compile(r"\b(?:ama|fakat|ancak|lakin|oysa|oysaki)\b|[,;]|(?<!\d):|:(?!\d)")
_TIRNAK = re.compile(r"(?:(?<=\s)|^)[\"“”‘'«](.+?)[\"“”’'»](?=[\s.,!?;:]|$)")
_OLUMSUZ_IPUCU = re.compile(
    r"\b\w+(?:ma|me|mı|mi|mu|mü)(?:d[ıiuü]|y?acak|y?ecek|yor|m|z)\w*\b"
    r"|\b\w+(?:ma|me)d[ae]n\b"
    r"|\bdeğil\w*\b|\byok\w*\b"
)
_DURUM_DEGIL = re.compile(r"^(?:\w+\s+)?değil\w*\b")
_SUREKLILIK_ITIBAREN = re.compile(r"\b(?:itibaren|beri|sonra|boyunca|boyu|kadar)\b")
_BUTUN_SURE_MANTIK = re.compile(r"\b(?:bütün|tüm|hep|sürekli|gün\s+boyu|gece\s+boyu|akşam\s+boyu)\b")
_YAKLASIK_SAAT = re.compile(r"\b(?:civar\w*|sular\w*|sıralar\w*|dolaylar\w*|yaklaşık|takriben|gibi)\b")
_YUMUSAMA = {"k": "ğ", "p": "b", "ç": "c", "t": "d"}
_TEMAS_NESNELER = (
    ("bıçak", "bıçak"), ("bıçağ", "bıçak"), ("çakı", "bıçak"),
    ("silah", "silah"), ("tabanca", "tabanca"), ("tüfek", "tüfek"), ("tüfeğ", "tüfek"),
    ("kapı", "kapı"), ("kasa", "kasa"), ("çanta", "çanta"), ("telefon", "telefon"),
    ("araba", "araç"), ("araç", "araç"), ("arac", "araç"), ("pencere", "pencere"),
    ("bardak", "bardak"), ("bardağ", "bardak"), ("şişe", "şişe"), ("dosya", "dosya"),
    ("zarf", "zarf"), ("sopa", "sopa"), ("anahtar", "anahtar"), ("masa", "masa"),
    ("cüzdan", "cüzdan"), ("kutu", "kutu"), ("evrak", "evrak"), ("senet", "senet"), ("sened", "senet"),
)


def _temas_nesneleri(cumle):
    """Fiziksel temas ('temas') koşulu için cümledeki hedef nesne köklerini çıkarır."""
    ck = kucult(cumle or "")
    return {kan for on_ek, kan in _TEMAS_NESNELER if re.search(r"(?<!\w)" + re.escape(on_ek), ck)}


def _temas_nesnesi_uyumlu(d, g):
    if d["kosul"] not in ("temas", "kap_acik"):
        return True
    na = _temas_nesneleri(d.get("cumle", ""))
    nb = _temas_nesneleri(g.get("cumle", ""))
    if na and nb and not (na & nb):
        return False
    return True


def bilgi_tabani_yukle(yol=None):
    global _ONBELLEK
    if yol is None and _ONBELLEK is not None:
        return _ONBELLEK
    hedef = yol or _TABAN_YOLU
    if not os.path.exists(hedef):
        return {"sayisal_kosullar": [], "durumlar": [], "gereksinimler": []}
    with open(hedef, "r", encoding="utf-8") as f:
        veri = json.load(f)
    if yol is None:
        _ONBELLEK = veri
    return veri


def _yan_parcalar(cumle):
    """Cümleyi tırnak içi aktarmalardan arındırıp 'ama/fakat/virgül' noktalarından yan parçalara böler."""
    temiz = _TIRNAK.sub(" ", cumle)
    parcalar = [p.strip() for p in _YAN_BAGLAC.split(temiz) if p.strip()]
    return parcalar or [temiz]


def _sayisal_eslesir(val, op, esik):
    if op == ">=":
        return val >= esik
    if op == "<=":
        return val <= esik
    if op == ">":
        return val > esik
    if op == "<":
        return val < esik
    return False


@lru_cache(maxsize=1024)
def _metin_desen(kalip):
    if len(kalip) >= 3 and kalip[-1] in _YUMUSAMA:
        yumusak = kalip[:-1] + _YUMUSAMA[kalip[-1]]
        desen = r"(?<!\w)(?:" + re.escape(kalip) + r"|" + re.escape(yumusak) + r"[aeıioöuü])"
    else:
        desen = r"(?<!\w)" + re.escape(kalip)
    return re.compile(desen)


def _metin_bul(metin, kalip):
    """Kelime sınırı gözeterek Türkçe ekli ve ünsüz yumuşamalı eşleşme döndürür ('kayak' -> 'kayak' veya 'kayağa')."""
    if not kalip:
        return None
    on_ek = kalip[:-1] if (len(kalip) >= 3 and kalip[-1] in _YUMUSAMA) else kalip
    if on_ek not in metin:
        return None
    return _metin_desen(kalip).search(metin)


def _metin_eslesir(metin, kalip):
    """Kelime sınırı gözeterek Türkçe ekli ve ünsüz yumuşamalı eşleşme."""
    return bool(_metin_bul(metin, kalip))


def _durum_olumsuzlanmis_mi(parca_kucuk, bitis_idx):
    """Durum tetikleyicisinden hemen sonra 'değil/değildi/değilmiş' geliyorsa True."""
    sonrasi = parca_kucuk[bitis_idx:].lstrip()
    return bool(_DURUM_DEGIL.match(sonrasi))


def _parca_olumsuz_mu(parca_kucuk, eylem_kalip):
    """Eylem kalıbından sonra gelen fiil/zarf-fiil olumsuzsa ('televizyon izleyemedim', 'televizyonu açmadan') True."""
    m = _metin_bul(parca_kucuk, eylem_kalip)
    if not m:
        return False
    sonrasi = parca_kucuk[m.end():]
    if not sonrasi.strip():
        return False
    return bool(_OLUMSUZ_IPUCU.search(sonrasi))


def _zaman_uyumlu(d, g):
    """Durum (d) ile eylem gereksinimi (g) arasındaki zaman uyumu.
    Destekler: birebir eşitlik, 'itibaren/beri/sonra' sürekliliği (23:00'ten itibaren -> 23:40),
    gece yarısını geçen saat aralığı kapsaması, 'bütün gün/gece' kapsaması, normalde 15 dk
    ve 'civarı/sularında/gibi' yaklaşık ifadelerde 30 dk saat toleransı."""
    z1, z2 = d["zaman"], g["zaman"]
    if z1 is None or z2 is None:
        return True
    tol_dk = 30 if (d.get("yaklasik") or g.get("yaklasik")) else 15
    tol_saat = tol_dk / 60.0
    if zaman_esit(z1, z2, saat_tolerans_dk=tol_dk):
        return True
    (g1, d1, s1), (g2, d2, s2) = z1, z2
    # Durum saat aralığı veriyorsa: 21:00-23:00 veya 23:30-02:00 arası (ertesi gün geçişi dahil)
    if d.get("aralik") and s2 is not None:
        if aralik_gun_uyumlu(g1, d["aralik"], g2, s2, tol=tol_saat) and saat_aralikta_mi(s2, d["aralik"], tol=tol_saat):
            return True
    gun_uygun = (g1 is None or g2 is None or gun_esit(g1, g2) or gun_kapsar(g1, g2))
    if not gun_uygun:
        return False
    # "23:00'ten itibaren / beri / sonra" sürekliliği: s2 >= s1
    if d.get("itibaren") and s1 is not None and s2 is not None:
        if s2 >= s1 - 1e-6:
            return True
    # "bütün gün / tüm gün / gece boyu" kapsaması
    if d.get("butun"):
        if d1 is None or d2 is None or d1 == d2 or (s2 is not None and saat_dilimle_uyumlu(s2, d1)):
            return True
    # Birinde gün var ötekinde gün yok ama saatler tolerans içinde (<= 15 dk, yaklaşıkta <= 30 dk)
    if (g1 is None or g2 is None) and s1 is not None and s2 is not None:
        if abs(s1 - s2) <= tol_saat + 1e-6:
            return True
    return False


def mantik_celiskileri_bul(konusma, iddia_cikarilmaz_fn=None):
    """Konuşma listesinde ön koşul <-> durum çelişkilerini bulur."""
    taban = bilgi_tabani_yukle()
    kisiler, adlar = {}, {}

    for s in konusma:
        if iddia_cikarilmaz_fn and iddia_cikarilmaz_fn(s["cumle"]):
            continue
        k_anahtar = konusmaci_anahtari(s["konusmaci"])
        adlar.setdefault(k_anahtar, konusmaci_temel_adi(s["konusmaci"]))
        kayit = kisiler.setdefault(k_anahtar, {"durumlar": [], "gereksinimler": []})

        onceki_zaman = None
        cumle_zb = zaman_bul(s["cumle"])
        cumle_aralik = cumle_zb.get("aralik")
        cumle_kucuk = kucult(s["cumle"])
        cumle_itibaren = bool(_SUREKLILIK_ITIBAREN.search(cumle_kucuk))
        cumle_butun = bool(_BUTUN_SURE_MANTIK.search(cumle_kucuk))
        cumle_yaklasik = bool(_YAKLASIK_SAAT.search(cumle_kucuk))
        for yan_no, parca in enumerate(_yan_parcalar(s["cumle"])):
            pk = kucult(parca)
            zb = zaman_bul(parca)
            z = zaman_anahtari(zb) or onceki_zaman
            onceki_zaman = z
            parca_aralik = zb.get("aralik") or cumle_aralik
            parca_itibaren = bool(_SUREKLILIK_ITIBAREN.search(pk)) or cumle_itibaren
            parca_butun = bool(_BUTUN_SURE_MANTIK.search(pk)) or cumle_butun
            parca_yaklasik = bool(_YAKLASIK_SAAT.search(pk)) or cumle_yaklasik

            # 1) Sayısal koşullar
            for sk in taban.get("sayisal_kosullar", []):
                haric_baglam = sk.get("haric_baglam", [])
                if haric_baglam and any(_metin_eslesir(pk, hb) for hb in haric_baglam):
                    continue
                for m in re.finditer(sk["desen"], pk):
                    try:
                        val = float(m.group(1).replace(",", "."))
                    except ValueError:
                        continue
                    if _sayisal_eslesir(val, sk["operator"], sk["esik"]):
                        for kosul, deger in sk["etki"].items():
                            kayit["durumlar"].append({
                                "kosul": kosul, "deger": deger,
                                "gerekce": sk["gerekce"].format(deger=m.group(1)),
                                "zaman": z, "aralik": parca_aralik,
                                "itibaren": parca_itibaren, "butun": parca_butun, "yaklasik": parca_yaklasik,
                                "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                            })

            # 2) Metin durum tetikleyicileri ("elektrik kesik değildi" gibi olumsuzlananlar hariç)
            for d in taban.get("durumlar", []):
                esl = None
                for ifade in d["ifade"]:
                    m_dur = _metin_bul(pk, ifade)
                    if m_dur and not _durum_olumsuzlanmis_mi(pk, m_dur.end()):
                        esl = m_dur
                        break
                if esl:
                    for kosul, deger in d["etki"].items():
                        kayit["durumlar"].append({
                            "kosul": kosul, "deger": deger, "gerekce": d["gerekce"],
                            "zaman": z, "aralik": parca_aralik,
                            "itibaren": parca_itibaren, "butun": parca_butun, "yaklasik": parca_yaklasik,
                            "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                        })

            # 3) Eylem ön koşulları
            for g in taban.get("gereksinimler", []):
                eylem_haric = g.get("eylem_haric", {})
                for eylem in g["eylemler"]:
                    haric_list = eylem_haric.get(eylem, [])
                    if haric_list and any(_metin_eslesir(pk, h) for h in haric_list):
                        continue
                    esl_eylem = _metin_eslesir(pk, eylem)
                    if not esl_eylem and eylem == "telefonda konuş":
                        esl_eylem = bool(re.search(r"\btelefond(?:a|an)\b[^.,;]{0,25}\b(?:konuş|görüş)", pk))
                    if esl_eylem and not _parca_olumsuz_mu(pk, eylem if _metin_eslesir(pk, eylem) else "konuş"):
                        kayit["gereksinimler"].append({
                            "kosul": g["kosul"], "beklenen": g["beklenen"],
                            "eylem": eylem, "aciklama": g["aciklama"],
                            "zaman": z, "yaklasik": parca_yaklasik, "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                        })
                        break

    sonuc, gorulen = [], set()
    for k_anahtar, kayit in kisiler.items():
        for d in kayit["durumlar"]:
            for g in kayit["gereksinimler"]:
                if d["kosul"] != g["kosul"] or d["deger"] == g["beklenen"]:
                    continue
                if not _temas_nesnesi_uyumlu(d, g):
                    continue
                if not _zaman_uyumlu(d, g):
                    continue
                sira_a, sira_b = (d["sira"], g["sira"]) if d["sira"] <= g["sira"] else (g["sira"], d["sira"])
                anahtar = (k_anahtar, sira_a, sira_b, d["kosul"])
                if anahtar in gorulen:
                    continue
                gorulen.add(anahtar)
                ifade_a = {"sira": d["sira"], "cumle": d["cumle"]}
                ifade_b = {"sira": g["sira"], "cumle": g["cumle"]}
                if ifade_a["sira"] > ifade_b["sira"]:
                    ifade_a, ifade_b = ifade_b, ifade_a
                sonuc.append({
                    "konusmaci": adlar[k_anahtar],
                    "tur": "mantik",
                    "guc": "yüksek",
                    "gerekce": f'ön koşul çelişkisi: "{g["eylem"]}" ({g["aciklama"]}), ancak {d["gerekce"]}',
                    "ifade_a": ifade_a,
                    "ifade_b": ifade_b,
                })
    return sonuc


def _satir_mantik_cikar(s, taban):
    """Tek bir konuşma satırından durum ve eylem ön-koşul kayıtlarını çıkarır."""
    durumlar, gereksinimler = [], []
    onceki_zaman = None
    cumle_zb = zaman_bul(s["cumle"])
    cumle_aralik = cumle_zb.get("aralik")
    cumle_kucuk = kucult(s["cumle"])
    cumle_itibaren = bool(_SUREKLILIK_ITIBAREN.search(cumle_kucuk))
    cumle_butun = bool(_BUTUN_SURE_MANTIK.search(cumle_kucuk))
    cumle_yaklasik = bool(_YAKLASIK_SAAT.search(cumle_kucuk))
    for yan_no, parca in enumerate(_yan_parcalar(s["cumle"])):
        pk = kucult(parca)
        zb = zaman_bul(parca)
        z = zaman_anahtari(zb) or onceki_zaman
        onceki_zaman = z
        parca_aralik = zb.get("aralik") or cumle_aralik
        parca_itibaren = bool(_SUREKLILIK_ITIBAREN.search(pk)) or cumle_itibaren
        parca_butun = bool(_BUTUN_SURE_MANTIK.search(pk)) or cumle_butun
        parca_yaklasik = bool(_YAKLASIK_SAAT.search(pk)) or cumle_yaklasik

        for d in taban.get("durumlar", []):
            esl = None
            for ifade in d["ifade"]:
                m_dur = _metin_bul(pk, ifade)
                if m_dur and not _durum_olumsuzlanmis_mi(pk, m_dur.end()):
                    esl = m_dur
                    break
            if esl:
                for kosul, deger in d["etki"].items():
                    durumlar.append({
                        "kosul": kosul, "deger": deger, "gerekce": d["gerekce"],
                        "zaman": z, "aralik": parca_aralik,
                        "itibaren": parca_itibaren, "butun": parca_butun, "yaklasik": parca_yaklasik,
                        "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                        "konusmaci": s.get("konusmaci") or s.get("kisi_adi", ""),
                    })

        for g in taban.get("gereksinimler", []):
            eylem_haric = g.get("eylem_haric", {})
            for eylem in g["eylemler"]:
                haric_list = eylem_haric.get(eylem, [])
                if haric_list and any(_metin_eslesir(pk, h) for h in haric_list):
                    continue
                esl_eylem = _metin_eslesir(pk, eylem)
                if not esl_eylem and eylem == "telefonda konuş":
                    esl_eylem = bool(re.search(r"\btelefond(?:a|an)\b[^.,;]{0,25}\b(?:konuş|görüş)", pk))
                if esl_eylem and not _parca_olumsuz_mu(pk, eylem if _metin_eslesir(pk, eylem) else "konuş"):
                    gereksinimler.append({
                        "kosul": g["kosul"], "beklenen": g["beklenen"],
                        "eylem": eylem, "aciklama": g["aciklama"],
                        "zaman": z, "yaklasik": parca_yaklasik, "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                        "konusmaci": s.get("konusmaci") or s.get("kisi_adi", ""),
                    })
                    break
    return durumlar, gereksinimler


def capraz_mantik_celiskileri_bul(
    delil_satirlar,
    ifade_satirlar,
    taban=None,
    izinli_kosullar=None,
    tur_ad="delil_ifade_mantik",
    gerekce_onek="delil-ifade ön koşul çelişkisi",
):
    """Maddi delil satırları (HTS, Kamera, Kriminal vb.) ile şüpheli beyanları veya farklı tanıklar
    arasındaki ön-koşul çelişkilerini bulur.
    Örn: Şüpheli 'telefonum kapalıydı' <-> HTS 'sesli arama yapıldığı görüldü'."""
    taban = taban if taban is not None else bilgi_tabani_yukle()
    d_durum, d_gerek = [], []
    for ds in delil_satirlar:
        du, ge = _satir_mantik_cikar(ds, taban)
        d_durum.extend(du)
        d_gerek.extend(ge)
    i_durum, i_gerek = [], []
    for fs in ifade_satirlar:
        du, ge = _satir_mantik_cikar(fs, taban)
        i_durum.extend(du)
        i_gerek.extend(ge)

    sonuc, gorulen = [], set()
    for durumlar, gereksinimler in ((i_durum, d_gerek), (d_durum, i_gerek)):
        for d in durumlar:
            if izinli_kosullar is not None and d["kosul"] not in izinli_kosullar:
                continue
            for g in gereksinimler:
                if d["kosul"] != g["kosul"] or d["deger"] == g["beklenen"]:
                    continue
                if konusmaci_anahtari(d["konusmaci"]) == konusmaci_anahtari(g["konusmaci"]):
                    continue
                if not _temas_nesnesi_uyumlu(d, g):
                    continue
                if not _zaman_uyumlu(d, g):
                    continue
                sira_a, sira_b = (d["sira"], g["sira"]) if d["sira"] <= g["sira"] else (g["sira"], d["sira"])
                anahtar = (sira_a, sira_b, d["kosul"])
                if anahtar in gorulen:
                    continue
                gorulen.add(anahtar)
                a = {"sira": d["sira"], "konusmaci": d["konusmaci"], "cumle": d["cumle"]}
                b = {"sira": g["sira"], "konusmaci": g["konusmaci"], "cumle": g["cumle"]}
                if a["sira"] > b["sira"]:
                    a, b = b, a
                sonuc.append({
                    "konusmaci": f'{d["konusmaci"]} ↔ {g["konusmaci"]}',
                    "tur": tur_ad,
                    "guc": "yüksek",
                    "gerekce": f'{gerekce_onek}: {g["konusmaci"]} "{g["eylem"]}" ({g["aciklama"]}) belirtirken {d["konusmaci"]} {d["gerekce"]}',
                    "ifade_a": a,
                    "ifade_b": b,
                })
    return sonuc


# ---------------------------------------------------------------------------
# Zincirleme Çıkarım (Multi-Hop / 3+ Cümle Mantık Grafı)
# ---------------------------------------------------------------------------

_ZINCIR_ARAC_YOK_RE = re.compile(
    r"\b(?:arabam|aracım|otomobilim|arabamız|aracımız)\s+(?:tamirde\w*|serviste\w*|arızalı\w*|bozuk\w*|sanayide\w*|yok\w*|çekil\w*|satıl\w*)"
    r"|\b(?:arabam|aracım)\s+çalışmıyor\w*"
    r"|\b(?:arabayı|aracı)\s+(?:tamire|servise|sanayiye)\s+(?:verdim|bıraktım)\b"
)
_ZINCIR_ALT_ULASIM_YOK_RE = re.compile(
    r"\b(?:taksiye|taksi|otobüse|otobüs|dolmuşa|metroya|trene|uçağa|toplu\s+taşıma\w*)\s+(?:(?:de|da)\s+)?(?:binmedim|kullanmadım|gitmedim)\b"
    r"|\b(?:kimse\w*\s+(?:beni\s+)?bırakmadı|kimsenin\s+aracına\s+binmedim|yürüyerek\s+gitmedim)\b"
)
_ZINCIR_KENDI_ARACI_RE = re.compile(
    r"\b(?:kendi\s+(?:aracımla|arabamla)|arabamla|aracımla)\b"
)
_ZINCIR_SEYAHAT_FIIL_RE = re.compile(
    r"\b(?:gittim|çıktım|döndüm|geldim|ulaştım|geçtim|vardım)\b"
)
_ZINCIR_UZAK_YER_RE = re.compile(
    r"\b(?:istanbul|ankara|izmir|antalya|bursa|adana|konya|gaziantep|mersin|kayseri|eskişehir|trabzon|samsun|diyarbakır|bodrum|çeşme|marmaris|fethiye|havaalanı|havalimanı|otogar|başka\s+şehir|şehir\s+dış)\w*"
)

_ZINCIR_NAKIT_YOK_RE = re.compile(
    r"\b(?:nakit\s+param\s+yok\w*|cebimde\s+(?:hiç\s+)?(?:nakit\s+)?para\s+yok\w*|üzerimde\s+(?:hiç\s+)?(?:nakit|para)\s+yok\w*|hiç\s+nakit\s+yok\w*|yanımda\s+(?:hiç\s+)?(?:nakit|para)\s+yok\w*)\b"
)
_ZINCIR_KART_YOK_RE = re.compile(
    r"\b(?:kart\w*\s+(?:da\s+|de\s+)?(?:kullanmadım|iptal\w*|bloke\w*|yok\w*|yanımda\s+değil\w*)|kredi\s+kart\w*\s+(?:da\s+|de\s+)?(?:yok\w*|iptal\w*|kullanmadım)|havale\s+yapmadım|eft\s+yapmadım|mobil\s+bankacılık\s+kullanmadım)\b"
)
_ZINCIR_ODEME_YAPILDI_RE = re.compile(
    r"\b(?:hesabı\s+ödedim|ödeme\s+yaptım|satın\s+aldım|alışveriş\s+yaptım|faturayı\s+ödedim|parasını\s+ödedim|ücretini\s+ödedim|nakit\s+(?:\d[\d.,]*\s*(?:tl|lira|dolar|euro)\s+)?ödedim|\d[\d.,]*\s*(?:tl|lira|dolar|euro)\s+(?:nakit\s+)?ödedim)\b"
)

_ZINCIR_TEK_ANAHTAR_RE = re.compile(
    r"\b(?:anahtar\w*\s+(?:sadece|yalnızca|tek)\s+|(?:sadece|yalnızca)\s+)([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})(?:\s+(?:Bey|Hanım))?['’]?(?:da|de|ta|te)\w*"
    r"|\btek\s+anahtar\w*[^.\n]{0,35}?\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})(?:\s+(?:Bey|Hanım))?['’]?(?:da|de|ta|te)\w*"
)
_ZINCIR_ANAHTARLA_GIRIS_RE = re.compile(
    r"\b(?:anahtarla\s+(?:giril\w*|açıl\w*|girdi\w*|açtı\w*)|kapı\s+zorlanmadan\s+açıl\w*|kilit\s+kırılmadan\s+(?:giril\w*|açıl\w*))\b"
)
_ZINCIR_KISI_YOK_RE = re.compile(
    r"\b(?:şehir\s+dışında\w*|evde\s+değil\w*|ofiste\s+değil\w*|burada\s+değil\w*|gelmedi\w*|yoktu\w*|yurt\s+dışında\w*)\b"
)

_ZINCIR_BIRLIKTE_RE = re.compile(
    r"\b(?:[Bb]ütün\s+(?:gün|gece|akşam)|[Tt]üm\s+(?:gün|gece|akşam)|[Hh]ep)\s+([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})(?:['’]?(?:le|la|yle|yla|in|ın|un|ün))?\s+(?:ile\s+)?(?:birlikteydim|beraberdim|yanındaydım)\b"
    r"|\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})(?:['’]?(?:ten|tan|den|dan))\s+hiç\s+ayrılmadım\b"
)
_ZINCIR_SEHIR_BULUNMA_RE = re.compile(
    r"\b(istanbul|ankara|izmir|antalya|bursa|adana|konya|gaziantep|mersin|kayseri|eskişehir|trabzon|samsun|diyarbakır|bodrum|çeşme|marmaris|fethiye)['’]?(?:da|de|ta|te)(?:yd[ıiuü]m?|yd[ıiuü]|ym[ıiuü]ş|m)?\b"
)


def _zincir_zaman_uyumlu(kayitlar):
    """Zincirdeki tüm öncüllerin zaman anahtarlarının birbiriyle çakışmadığını doğrular.
    Aynı gün içinde genel gün beyanı ('Dün nakit param yoktu') ile dilimli beyan ('Dün akşam ödedim') uyumludur."""
    for i in range(len(kayitlar)):
        for j in range(i + 1, len(kayitlar)):
            a, b = kayitlar[i], kayitlar[j]
            if _zaman_uyumlu(a, b) or _zaman_uyumlu(b, a):
                continue
            za, zb = a.get("zaman"), b.get("zaman")
            if za and zb:
                (g1, d1, s1), (g2, d2, s2) = za, zb
                if (g1 is None or g2 is None or gun_esit(g1, g2) or gun_kapsar(g1, g2)):
                    if (d1 is None and s1 is None) or (d2 is None and s2 is None):
                        continue
            return False
    return True


def _zincir_satir_bilgisi(s):
    zb = zaman_bul(s["cumle"])
    ck = kucult(s["cumle"])
    return {
        "sira": s["sira"],
        "konusmaci": s.get("konusmaci", ""),
        "cumle": s["cumle"],
        "zaman": zaman_anahtari(zb),
        "aralik": zb.get("aralik"),
        "itibaren": bool(_SUREKLILIK_ITIBAREN.search(ck)),
        "butun": bool(_BUTUN_SURE_MANTIK.search(ck)),
        "yaklasik": bool(_YAKLASIK_SAAT.search(ck)),
    }


def _zincir_bulgu_olustur(konusmaci_ad, zincir_satirlar, gerekce):
    """3+ (veya 2+) satırlık zincir bulgusunu standart kart şemasına çevirir."""
    sirali = sorted(zincir_satirlar, key=lambda x: x["sira"])
    # Kart şeması gereği ifade_a ilk öncül, ifade_b sonuç satırı; tüm zincir `zincir_ifadeler`'de
    return {
        "konusmaci": konusmaci_ad,
        "tur": "mantik_zincir",
        "guc": "yüksek",
        "gerekce": gerekce,
        "ifade_a": {"sira": sirali[0]["sira"], "cumle": sirali[0]["cumle"]},
        "ifade_b": {"sira": sirali[-1]["sira"], "cumle": sirali[-1]["cumle"]},
        "zincir_ifadeler": [
            {"sira": x["sira"], "konusmaci": x["konusmaci"], "cumle": x["cumle"]}
            for x in sirali
        ],
    }


def zincir_celiskileri_bul(konusma, iddia_cikarilmaz_fn=None):
    """3+ cümlelik (multi-hop) dolaylı mantık zincir çelişkilerini tespit eder:
      1. Ulaşım / araç zinciri (arabam tamirdeydi + taksiye binmedim + kendi aracımla/uzak yere gittim)
      2. Ödeme kaynağı zinciri (nakit param yoktu + kart kullanmadım + ödeme yaptım)
      3. Tekil anahtar / erişim zinciri (anahtar sadece X'teydi + X şehir dışındaydı + eve anahtarla girildi)
      4. Geçişli konum / birliktelik zinciri (hep X ileydim + X Ankara'daydı + ben İstanbul'daydım)
    """
    if not konusma or len(konusma) < 2:
        return []

    satirlar_kisiye = {}
    adlar = {}
    tum_satirlar = []

    for s in konusma:
        if iddia_cikarilmaz_fn and iddia_cikarilmaz_fn(s["cumle"]):
            continue
        bilgi = _zincir_satir_bilgisi(s)
        ka = konusmaci_anahtari(s["konusmaci"])
        adlar.setdefault(ka, konusmaci_temel_adi(s["konusmaci"]))
        satirlar_kisiye.setdefault(ka, []).append(bilgi)
        tum_satirlar.append((ka, bilgi))

    sonuc, gorulen = [], set()

    # 1 & 2) Aynı konuşmacı içinde Ulaşım Zinciri ve Ödeme Kaynağı Zinciri
    for ka, liste in satirlar_kisiye.items():
        arac_yok = []
        alt_ulasim_yok = []
        kendi_araci_gitti = []
        uzak_gitti = []
        nakit_yok = []
        kart_yok = []
        odeme_yapti = []

        for b in liste:
            ck = kucult(b["cumle"])
            if _ZINCIR_ARAC_YOK_RE.search(ck) and not _OLUMSUZ_IPUCU.search(ck.split("tamirde")[-1] if "tamirde" in ck else ""):
                arac_yok.append(b)
            if _ZINCIR_ALT_ULASIM_YOK_RE.search(ck):
                alt_ulasim_yok.append(b)
            if _ZINCIR_KENDI_ARACI_RE.search(ck) and _ZINCIR_SEYAHAT_FIIL_RE.search(ck) and not _OLUMSUZ_IPUCU.search(ck):
                kendi_araci_gitti.append(b)
            elif _ZINCIR_UZAK_YER_RE.search(ck) and _ZINCIR_SEYAHAT_FIIL_RE.search(ck) and not _OLUMSUZ_IPUCU.search(ck):
                uzak_gitti.append(b)

            if _ZINCIR_NAKIT_YOK_RE.search(ck):
                nakit_yok.append(b)
            if _ZINCIR_KART_YOK_RE.search(ck):
                kart_yok.append(b)
            if _ZINCIR_ODEME_YAPILDI_RE.search(ck) and not _OLUMSUZ_IPUCU.search(ck):
                odeme_yapti.append(b)

        # 1a) Araba tamirde (+ opsiyonel taksiye binmedim) + kendi aracımla gittim
        for a in arac_yok:
            for c in kendi_araci_gitti:
                if a["sira"] == c["sira"]:
                    continue
                uygun_b = [b for b in alt_ulasim_yok if b["sira"] not in (a["sira"], c["sira"]) and _zincir_zaman_uyumlu([a, b, c])]
                if uygun_b:
                    zincir = [a, uygun_b[0], c]
                elif _zincir_zaman_uyumlu([a, c]):
                    zincir = [a, c]
                else:
                    continue
                anahtar = (ka, tuple(sorted(x["sira"] for x in zincir)), "ulasim_arac")
                if anahtar in gorulen:
                    continue
                gorulen.add(anahtar)
                gerekce = (
                    f"zincirleme ulaşım çelişkisi ({len(zincir)} ifade): araç tamirde/kullanılamaz "
                    + ("ve alternatif ulaşım reddedilmişken " if uygun_b else "beyanına rağmen ")
                    + "kendi aracıyla seyahat edildiği belirtiliyor"
                )
                sonuc.append(_zincir_bulgu_olustur(adlar[ka], zincir, gerekce))

        # 1b) 3-hop: Araba tamirde + alternatif ulaşım kullanmadım + uzak yere gittim
        for a in arac_yok:
            for b in alt_ulasim_yok:
                if a["sira"] == b["sira"]:
                    continue
                for c in uzak_gitti:
                    if c["sira"] in (a["sira"], b["sira"]):
                        continue
                    zincir = [a, b, c]
                    if not _zincir_zaman_uyumlu(zincir):
                        continue
                    anahtar = (ka, tuple(sorted(x["sira"] for x in zincir)), "ulasim_3hop")
                    if anahtar in gorulen:
                        continue
                    gorulen.add(anahtar)
                    sonuc.append(_zincir_bulgu_olustur(
                        adlar[ka],
                        zincir,
                        "zincirleme ulaşım çelişkisi (3 ifade): kendi aracı kullanılamaz ve alternatif ulaşım kullanılmadığı beyan edildiği halde uzak konuma gidildiği belirtiliyor",
                    ))

        # 2) 2/3-hop: Nakit yok + kart/havale kullanılmadı + ödeme yapıldı
        for a in nakit_yok:
            for b in kart_yok:
                for c in odeme_yapti:
                    if c["sira"] in (a["sira"], b["sira"]):
                        continue
                    zincir = [a, c] if a["sira"] == b["sira"] else [a, b, c]
                    if not _zincir_zaman_uyumlu(zincir):
                        continue
                    anahtar = (ka, tuple(sorted(x["sira"] for x in zincir)), "odeme_3hop")
                    if anahtar in gorulen:
                        continue
                    gorulen.add(anahtar)
                    sonuc.append(_zincir_bulgu_olustur(
                        adlar[ka],
                        zincir,
                        f"zincirleme ödeme kaynağı çelişkisi ({len(zincir)} ifade): hem nakit olmadığı hem kart/havale kullanılmadığı halde ödeme/alışveriş yapıldığı belirtiliyor",
                    ))

    # 3) 3-hop: Tekil anahtar / erişim zinciri (aynı konuşmacı veya çapraz delil-ifade)
    tek_anahtarlar = []
    anahtarla_girisler = []
    for ka, b in tum_satirlar:
        m = _ZINCIR_TEK_ANAHTAR_RE.search(b["cumle"])
        if m:
            kisi_ad = m.group(1) or m.group(2)
            if kisi_ad:
                tek_anahtarlar.append((ka, b, kucult(kisi_ad)))
        if _ZINCIR_ANAHTARLA_GIRIS_RE.search(kucult(b["cumle"])):
            anahtarla_girisler.append((ka, b))

    for ka_a, a, kisi_kucuk in tek_anahtarlar:
        for ka_b, b in tum_satirlar:
            if b["sira"] == a["sira"]:
                continue
            bk = kucult(b["cumle"])
            if kisi_kucuk in bk and _ZINCIR_KISI_YOK_RE.search(bk):
                for ka_c, c in anahtarla_girisler:
                    if c["sira"] in (a["sira"], b["sira"]):
                        continue
                    zincir = [a, b, c]
                    if not _zincir_zaman_uyumlu(zincir):
                        continue
                    anahtar = ("erisim_3hop", tuple(sorted(x["sira"] for x in zincir)))
                    if anahtar in gorulen:
                        continue
                    gorulen.add(anahtar)
                    kon_ad = adlar[ka_a] if (ka_a == ka_b == ka_c) else f"{adlar[ka_a]} ↔ {adlar[ka_c]}"
                    sonuc.append(_zincir_bulgu_olustur(
                        kon_ad,
                        zincir,
                        f'zincirleme erişim çelişkisi (3 ifade): tek anahtarın "{kisi_kucuk.capitalize()}" adlı kişide olduğu ve bu kişinin orada bulunmadığı belirtilirken kapının anahtarla/zorlanmadan açıldığı ifade ediliyor',
                    ))

    # 4) 3-hop: Geçişli konum / birliktelik zinciri (A: hep X ileydim + B: X şehir1'deydi + C: ben şehir2'deydim)
    for ka, liste in satirlar_kisiye.items():
        birliktelikler = []
        kendi_sehirler = []
        for b in liste:
            m = _ZINCIR_BIRLIKTE_RE.search(b["cumle"])
            if m:
                kisi = kucult(m.group(1) or m.group(2))
                birliktelikler.append((b, kisi))
            ms = _ZINCIR_SEHIR_BULUNMA_RE.search(kucult(b["cumle"]))
            if ms and not _OLUMSUZ_IPUCU.search(kucult(b["cumle"])):
                # 1. tekil şahıs ekiyle kendi bulunduğu şehir
                if re.search(r"(?:yd[ıiuü]m|d[ıiuü]m|t[ıiuü]m|\bben\b)", kucult(b["cumle"])):
                    kendi_sehirler.append((b, ms.group(1)))

        for a, kisi in birliktelikler:
            for _, b in tum_satirlar:
                if b["sira"] == a["sira"]:
                    continue
                bk = kucult(b["cumle"])
                if kisi not in bk:
                    continue
                ms_b = _ZINCIR_SEHIR_BULUNMA_RE.search(bk)
                if not ms_b or _OLUMSUZ_IPUCU.search(bk):
                    continue
                kisi_sehir = ms_b.group(1)
                for c, kendi_sehir in kendi_sehirler:
                    if c["sira"] in (a["sira"], b["sira"]) or kendi_sehir == kisi_sehir:
                        continue
                    zincir = [a, b, c]
                    if not _zincir_zaman_uyumlu(zincir):
                        continue
                    anahtar = (ka, tuple(sorted(x["sira"] for x in zincir)), "gecisli_konum")
                    if anahtar in gorulen:
                        continue
                    gorulen.add(anahtar)
                    sonuc.append(_zincir_bulgu_olustur(
                        adlar[ka],
                        zincir,
                        f'zincirleme konum çelişkisi (3 ifade): bütün süre "{kisi.capitalize()}" ile birlikte olunduğu ve bu kişinin "{kisi_sehir}" konumunda bulunduğu belirtilirken konuşmacının "{kendi_sehir}" konumunda olduğu ifade ediliyor',
                    ))

    return sonuc
