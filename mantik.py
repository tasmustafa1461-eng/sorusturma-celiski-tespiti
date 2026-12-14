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

from on_isleme import kelimeler_ekli, kucult
from zaman import zaman_anahtari, zaman_kelimelerden

_TABAN_YOLU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bilgi_tabani.json")
_ONBELLEK = None

_YAN_BAGLAC = re.compile(r"\b(?:ama|fakat|ancak|lakin|oysa|oysaki)\b|[,;:]")
_TIRNAK = re.compile(r"(?:(?<=\s)|^)[\"“”‘'«](.+?)[\"“”’'»](?=[\s.,!?;:]|$)")
_OLUMSUZ_IPUCU = re.compile(r"\b\w+(?:ma|me|mı|mi|mu|mü)(?:d[ıiuü]|y?acak|y?ecek|yor|m|z)\w*\b|\bdeğil\w*\b|\byok\w*\b")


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


def _metin_eslesir(metin, kalip):
    """Kelime sınırı gözeterek Türkçe ekli eşleşme ('kayak' -> 'kayak', 'kayağa' değil ama 'kurak' -> 'kurak')."""
    return bool(re.search(r"(?<!\w)" + re.escape(kalip), metin))


def _parca_olumsuz_mu(parca_kucuk, eylem_kalip):
    """Eylem kalıbından sonra gelen fiil olumsuzsa (örn. 'televizyon izleyemedim') True."""
    idx = parca_kucuk.find(eylem_kalip)
    if idx < 0:
        return False
    sonrasi = parca_kucuk[idx + len(eylem_kalip):]
    if not sonrasi.strip():
        return False
    return bool(_OLUMSUZ_IPUCU.search(sonrasi))


def _zaman_uyumlu(z1, z2):
    if z1 is None or z2 is None:
        return True
    return z1 == z2


def mantik_celiskileri_bul(konusma, iddia_cikarilmaz_fn=None):
    """Konuşma listesinde ön koşul <-> durum çelişkilerini bulur."""
    taban = bilgi_tabani_yukle()
    kisiler, adlar = {}, {}

    for s in konusma:
        if iddia_cikarilmaz_fn and iddia_cikarilmaz_fn(s["cumle"]):
            continue
        k_anahtar = " ".join(kucult(s["konusmaci"]).split())
        adlar.setdefault(k_anahtar, s["konusmaci"])
        kayit = kisiler.setdefault(k_anahtar, {"durumlar": [], "gereksinimler": []})

        onceki_zaman = None
        for yan_no, parca in enumerate(_yan_parcalar(s["cumle"])):
            pk = kucult(parca)
            kel = [k for k, _ in kelimeler_ekli(parca)]
            z = zaman_anahtari(zaman_kelimelerden(kel)) or onceki_zaman
            onceki_zaman = z

            # 1) Sayısal koşullar
            for sk in taban.get("sayisal_kosullar", []):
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
                                "zaman": z, "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                            })

            # 2) Metin durum tetikleyicileri
            for d in taban.get("durumlar", []):
                if any(_metin_eslesir(pk, ifade) for ifade in d["ifade"]):
                    for kosul, deger in d["etki"].items():
                        kayit["durumlar"].append({
                            "kosul": kosul, "deger": deger, "gerekce": d["gerekce"],
                            "zaman": z, "sira": s["sira"], "yan": yan_no, "cumle": s["cumle"],
                        })

            # 3) Eylem ön koşulları
            for g in taban.get("gereksinimler", []):
                for eylem in g["eylemler"]:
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
                if not _zaman_uyumlu(d["zaman"], g["zaman"]):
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
