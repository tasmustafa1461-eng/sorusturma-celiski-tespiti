"""Sembolik mantık ve ön koşul çelişki motoru (yapay zekâsız, saf Python).

bilgi_tabani.json içindeki:
  1. Sayısal koşullar (örn. 47 derece -> kar=False)
  2. Durum tetikleyicileri (örn. elektrik kesik -> elektrik=False, kurak -> kar=False)
  3. Eylem ön koşulları (örn. kayak -> kar=True, fırın -> elektrik=True)
üzerinden aynı konuşmacının beyanları arasındaki mantıksal/fiziksel çelişkileri yakalar.
"""
import json
import os
import re

from on_isleme import konusmaci_anahtari, konusmaci_temel_adi, kucult
from zaman import gun_kapsar, saat_dilimle_uyumlu, zaman_anahtari, zaman_bul, zaman_esit

_TABAN_YOLU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bilgi_tabani.json")
_ONBELLEK = None

_YAN_BAGLAC = re.compile(r"\b(?:ama|fakat|ancak|lakin|oysa|oysaki)\b|[,;]|(?<!\d):|:(?!\d)")
_TIRNAK = re.compile(r"(?:(?<=\s)|^)[\"“”‘'«](.+?)[\"“”’'»](?=[\s.,!?;:]|$)")
_OLUMSUZ_IPUCU = re.compile(
    r"\b\w+(?:ma|me|mı|mi|mu|mü)(?:d[ıiuü]|y?acak|y?ecek|yor|m|z)\w*\b"
    r"|\b\w+(?:ma|me)d[ae]n\b"
    r"|\bdeğil\w*\b|\byok\w*\b"
)
_DURUM_DEGIL = re.compile(r"^(?:\w+\s+)?değil\w*\b")
_SUREKLILIK_ITIBAREN = re.compile(r"\b(?:itibaren|beri|sonra|boyunca|boyu)\b")
_BUTUN_SURE_MANTIK = re.compile(r"\b(?:bütün|tüm|hep|sürekli|gün\s+boyu|gece\s+boyu|akşam\s+boyu)\b")
_YUMUSAMA = {"k": "ğ", "p": "b", "ç": "c", "t": "d"}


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


def _metin_bul(metin, kalip):
    """Kelime sınırı gözeterek Türkçe ekli ve ünsüz yumuşamalı eşleşme döndürür ('kayak' -> 'kayak' veya 'kayağa')."""
    if len(kalip) >= 3 and kalip[-1] in _YUMUSAMA:
        yumusak = kalip[:-1] + _YUMUSAMA[kalip[-1]]
        desen = r"(?<!\w)(?:" + re.escape(kalip) + r"|" + re.escape(yumusak) + r"[aeıioöuü])"
    else:
        desen = r"(?<!\w)" + re.escape(kalip)
    return re.search(desen, metin)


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
    saat aralığı kapsaması, 'bütün gün/gece' kapsaması ve 15 dk yakın saat toleransı."""
    z1, z2 = d["zaman"], g["zaman"]
    if z1 is None or z2 is None:
        return True
    if zaman_esit(z1, z2, saat_tolerans_dk=15):
        return True
    (g1, d1, s1), (g2, d2, s2) = z1, z2
    gun_uygun = (g1 is None or g2 is None or g1 == g2 or gun_kapsar(g1, g2))
    if not gun_uygun:
        return False
    # Durum saat aralığı veriyorsa: 21:00-23:00 arası -> 22:15
    if d.get("aralik") and s2 is not None:
        if d["aralik"][0] - 1e-6 <= s2 <= d["aralik"][1] + 1e-6:
            return True
    # "23:00'ten itibaren / beri / sonra" sürekliliği: s2 >= s1
    if d.get("itibaren") and s1 is not None and s2 is not None:
        if s2 >= s1 - 1e-6:
            return True
    # "bütün gün / tüm gün / gece boyu" kapsaması
    if d.get("butun"):
        if d1 is None or d2 is None or d1 == d2 or (s2 is not None and saat_dilimle_uyumlu(s2, d1)):
            return True
    # Birinde gün var ötekinde gün yok ama saatler yakın (<= 15 dk)
    if (g1 is None or g2 is None) and s1 is not None and s2 is not None:
        if abs(s1 - s2) <= (15.0 / 60.0) + 1e-6:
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
        for yan_no, parca in enumerate(_yan_parcalar(s["cumle"])):
            pk = kucult(parca)
            zb = zaman_bul(parca)
            z = zaman_anahtari(zb) or onceki_zaman
            onceki_zaman = z
            parca_aralik = zb.get("aralik") or cumle_aralik
            parca_itibaren = bool(_SUREKLILIK_ITIBAREN.search(pk)) or cumle_itibaren
            parca_butun = bool(_BUTUN_SURE_MANTIK.search(pk)) or cumle_butun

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
                                "itibaren": parca_itibaren, "butun": parca_butun,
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
                            "itibaren": parca_itibaren, "butun": parca_butun,
                            "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                        })

            # 3) Eylem ön koşulları
            for g in taban.get("gereksinimler", []):
                eylem_haric = g.get("eylem_haric", {})
                for eylem in g["eylemler"]:
                    haric_list = eylem_haric.get(eylem, [])
                    if haric_list and any(_metin_eslesir(pk, h) for h in haric_list):
                        continue
                    if _metin_eslesir(pk, eylem) and not _parca_olumsuz_mu(pk, eylem):
                        kayit["gereksinimler"].append({
                            "kosul": g["kosul"], "beklenen": g["beklenen"],
                            "eylem": eylem, "aciklama": g["aciklama"],
                            "zaman": z, "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                        })
                        break

    sonuc, gorulen = [], set()
    for k_anahtar, kayit in kisiler.items():
        for d in kayit["durumlar"]:
            for g in kayit["gereksinimler"]:
                if d["kosul"] != g["kosul"] or d["deger"] == g["beklenen"]:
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
