"""Çevrimdışı Türkçe/Çok-Dilli NLI Cross-Encoder katmanı (opsiyonel bağımlılık).

Saf Python çekirdeğini bozmaz: `torch` ve `transformers` yalnızca gerçek model
yüklenirken (lazy import) içe aktarılır. Testlerde `puanlayici` enjekte edilerek
sıfır dış bağımlılıkla çalıştırılabilir.

Varsayılan model: `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli`
  * Türkçe dahil 100 dilde XNLI/MNLI eğitilmiş 278M parametreli cross-encoder.
  * Metinler asla dış ağa gönderilmez; model yerel önbelleğe bir kez indirildikten
    sonra tamamen çevrimdışı (CPU veya GPU) çıkarım yapar.
  * Simetrik (çift yönlü) puanlama: hem `(A, B)` hem `(B, A)` tek batch'te hesaplanır.
  * Deterministik ön-eleme kalkanları (`anlamsal._deterministik_elensin_mi` ve
    `anlamsal._baglam_yetersiz_mi`) NLI'den önce çalışarak yanlış alarmları engeller.

Çıktı delil değildir; "yalancı / dolandırıcı" hükmü vermez, insan incelemesine yardım eder.
"""
from collections import defaultdict
from itertools import combinations
import re

from anlamsal import _baglam_yetersiz_mi, _deterministik_elensin_mi
from celiski import konusmaci_rolu
from on_isleme import ascii_katla, kelimelere_ayir, konusmaci_anahtari, konusmaci_temel_adi, kucult

VARSAYILAN_NLI_MODEL = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"
VARSAYILAN_ESIK_ORTA = 0.70
VARSAYILAN_ESIK_YUKSEK = 0.85
VARSAYILAN_CAPRAZ_ESIK_ORTA = 0.78
VARSAYILAN_MIN_YON_ESIK = 0.40
VARSAYILAN_ADAY_PENCERE_ESIK = 40
VARSAYILAN_MAKS_ADAY = 400
VARSAYILAN_BATCH_BOYUT = 32

_ADAY_DURAK = frozenset({
    "bir", "ve", "ile", "ama", "fakat", "ancak", "için", "gibi", "daha", "çok", "sonra", "önce",
    "ben", "sen", "biz", "siz", "onlar", "bunu", "şunu", "bana", "sana", "beni", "seni",
    "hiç", "hep", "tüm", "bütün", "olan", "olarak", "kadar", "diye", "var", "yok", "değil",
    "evet", "hayır", "saat", "gün", "gece", "akşam", "sabah", "dün", "bugün", "yarın",
})
_ADAY_OLUMSUZ_RE = re.compile(
    r"\b(?:değil\w*|yok\w*|hiç\w*|asla|kimse\w*)\b|\b\w+(?:ma|me)(?:d[ıiuü]|y?acak|y?ecek|z)\w*\b"
)

_GUC_SIRASI = {"düşük": 1, "orta": 2, "yüksek": 3}
_MODEL_ONBELLEK = {}


def _esik_dogrula(ad, deger):
    """NLI olasılık eşiğinin [0.0, 1.0] aralığında sonlu bir sayı olduğunu doğrular."""
    try:
        sayi = float(deger)
    except (TypeError, ValueError) as e:
        raise ValueError(f"{ad} sayısal olmalıdır (verilen: {deger!r}).") from e
    if not (0.0 <= sayi <= 1.0):
        raise ValueError(f"{ad} 0.0 ile 1.0 arasında olmalıdır (verilen: {sayi}).")
    return sayi


def nli_mevcut_mu():
    """`torch` ve `transformers` paketlerinin kurulu olup olmadığını döndürür."""
    import importlib.util

    return bool(
        importlib.util.find_spec("torch")
        and importlib.util.find_spec("transformers")
    )


def _etiket_indeksleri_bul(id2label):
    """Model yapılandırmasından contradiction / entailment / neutral indekslerini çözer."""
    indeksler = {}
    for ham_idx, etiket in (id2label or {}).items():
        idx = int(ham_idx)
        ad = str(etiket).strip().lower()
        if "contra" in ad:
            indeksler["contradiction"] = idx
        elif "entail" in ad:
            indeksler["entailment"] = idx
        elif "neut" in ad:
            indeksler["neutral"] = idx
    if "contradiction" not in indeksler:
        # Standart XNLI/MNLI sırası: 0=entailment, 1=neutral, 2=contradiction
        indeksler.setdefault("entailment", 0)
        indeksler.setdefault("neutral", 1)
        indeksler.setdefault("contradiction", 2)
    return indeksler


def _modeli_yukle(model_adi=None, sadece_yerel=False, cihaz=None):
    """Tokenizer ve NLI sınıflandırma modelini yerel önbellekten (veya ilk kez indirerek) yükler."""
    ad = model_adi or VARSAYILAN_NLI_MODEL
    anahtar = (ad, bool(sadece_yerel), cihaz or "auto")
    if anahtar in _MODEL_ONBELLEK:
        return _MODEL_ONBELLEK[anahtar]

    try:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
    except ImportError as e:
        raise RuntimeError(
            "NLI cross-encoder katmanı için `torch`, `transformers`, `sentencepiece` ve `protobuf` "
            "paketleri gereklidir. Kurulum: "
            "`pip install torch transformers sentencepiece protobuf`"
        ) from e

    if cihaz:
        hedef_cihaz = cihaz
    elif torch.cuda.is_available():
        hedef_cihaz = "cuda"
    else:
        hedef_cihaz = "cpu"

    def _yukle(local_only):
        tok = AutoTokenizer.from_pretrained(ad, local_files_only=local_only)
        mdl = AutoModelForSequenceClassification.from_pretrained(ad, local_files_only=local_only)
        return tok, mdl

    try:
        tokenizer, model = _yukle(local_only=True)
    except Exception:
        if sadece_yerel:
            raise RuntimeError(
                f"NLI modeli yerel önbellekte bulunamadı ({ad}) ve çevrimdışı kip (`sadece_yerel=True`) açık."
            )
        tokenizer, model = _yukle(local_only=False)

    model.to(hedef_cihaz)
    model.eval()
    indeksler = _etiket_indeksleri_bul(getattr(model.config, "id2label", None))
    paket = {
        "tokenizer": tokenizer,
        "model": model,
        "cihaz": hedef_cihaz,
        "indeksler": indeksler,
        "model_adi": ad,
    }
    _MODEL_ONBELLEK[anahtar] = paket
    return paket


def _tek_yonlu_olasiliklar(ciftler, paket):
    """[(premise, hypothesis), ...] listesi için 3 sınıflı olasılık sözlükleri döndürür."""
    import torch

    tokenizer = paket["tokenizer"]
    model = paket["model"]
    cihaz = paket["cihaz"]
    indeksler = paket["indeksler"]

    premisler = [a for a, _ in ciftler]
    hipotezler = [b for _, b in ciftler]
    girdi = tokenizer(
        premisler,
        hipotezler,
        padding=True,
        truncation=True,
        max_length=256,
        return_tensors="pt",
    )
    girdi = {k: v.to(cihaz) for k, v in girdi.items()}

    with torch.no_grad():
        logits = model(**girdi).logits
        olas = torch.softmax(logits, dim=-1).detach().cpu().tolist()

    sonuclar = []
    i_c = indeksler["contradiction"]
    i_e = indeksler.get("entailment", 0)
    i_n = indeksler.get("neutral", 1)
    for satir in olas:
        sonuclar.append({
            "contradiction": float(satir[i_c]),
            "entailment": float(satir[i_e]),
            "neutral": float(satir[i_n]),
        })
    return sonuclar


def cift_puanla(
    cumle_a,
    cumle_b,
    model=None,
    esik_orta=VARSAYILAN_ESIK_ORTA,
    esik_yuksek=VARSAYILAN_ESIK_YUKSEK,
    min_yon_esik=VARSAYILAN_MIN_YON_ESIK,
    kalkan_acik=True,
    farkli_konusmaci=False,
    sadece_yerel=False,
    cihaz=None,
    puanlayici=None,
    ifade_tarihi_a=None,
    ifade_tarihi_b=None,
):
    """İki cümleyi simetrik NLI cross-encoder + deterministik kalkanlarla 3 sınıfa ayırır.

    Dönüş:
      {
        "sinif": "celiski" | "tutarli" | "belirsiz",
        "guc": "yüksek" | "orta" | "düşük",
        "celiski_olasiligi": float,
        "celiski_min": float,
        "celiski_maks": float,
        "tutarli_olasiligi": float,
        "belirsiz_olasiligi": float,
        "elendi": bool,
        "neden": str,
      }
    """
    esik_orta = _esik_dogrula("esik_orta", esik_orta)
    esik_yuksek = _esik_dogrula("esik_yuksek", esik_yuksek)
    min_yon_esik = _esik_dogrula("min_yon_esik", min_yon_esik)
    if kalkan_acik:
        if _baglam_yetersiz_mi(
            cumle_a,
            cumle_b,
            ifade_tarihi_a=ifade_tarihi_a,
            ifade_tarihi_b=ifade_tarihi_b,
        ):
            return {
                "sinif": "belirsiz",
                "guc": "düşük",
                "celiski_olasiligi": 0.0,
                "celiski_min": 0.0,
                "celiski_maks": 0.0,
                "tutarli_olasiligi": 0.0,
                "belirsiz_olasiligi": 1.0,
                "elendi": True,
                "neden": "Deterministik kalkan: bağlam yetersiz (tahmin, belirsiz özne veya geniş-dar zaman).",
            }
        if _deterministik_elensin_mi(
            cumle_a,
            cumle_b,
            farkli_konusmaci=farkli_konusmaci,
            ifade_tarihi_a=ifade_tarihi_a,
            ifade_tarihi_b=ifade_tarihi_b,
        ):
            return {
                "sinif": "tutarli",
                "guc": "düşük",
                "celiski_olasiligi": 0.0,
                "celiski_min": 0.0,
                "celiski_maks": 0.0,
                "tutarli_olasiligi": 1.0,
                "belirsiz_olasiligi": 0.0,
                "elendi": True,
                "neden": "Deterministik kalkan: farklı zaman, özne, nesne veya uyumlu yapı.",
            }

    if puanlayici is not None:
        ab = puanlayici(cumle_a, cumle_b)
        ba = puanlayici(cumle_b, cumle_a)
    else:
        paket = _modeli_yukle(model_adi=model, sadece_yerel=sadece_yerel, cihaz=cihaz)
        ab, ba = _tek_yonlu_olasiliklar([(cumle_a, cumle_b), (cumle_b, cumle_a)], paket)

    c_ab = float(ab.get("contradiction", 0.0))
    c_ba = float(ba.get("contradiction", 0.0))
    e_ort = (float(ab.get("entailment", 0.0)) + float(ba.get("entailment", 0.0))) / 2.0
    n_ort = (float(ab.get("neutral", 0.0)) + float(ba.get("neutral", 0.0))) / 2.0
    c_ort = (c_ab + c_ba) / 2.0
    c_min = min(c_ab, c_ba)
    c_maks = max(c_ab, c_ba)

    # Çift yönlü tutarlılık: ortalama eşiği geçmeli VE zayıf yön aşırı düşük olmamalı
    if c_ort >= esik_yuksek and c_min >= min_yon_esik:
        sinif, guc = "celiski", "yüksek"
        neden = f"NLI cross-encoder yüksek çelişki skoru (ort={c_ort:.2f}, yönler={c_ab:.2f}/{c_ba:.2f})."
    elif c_ort >= esik_orta and c_min >= min_yon_esik:
        sinif, guc = "celiski", "orta"
        neden = f"NLI cross-encoder orta çelişki skoru (ort={c_ort:.2f}, yönler={c_ab:.2f}/{c_ba:.2f})."
    elif n_ort >= e_ort:
        sinif, guc = "belirsiz", "düşük"
        neden = f"NLI cross-encoder çelişki eşiğinin altında (celiski={c_ort:.2f}, belirsiz={n_ort:.2f})."
    else:
        sinif, guc = "tutarli", "düşük"
        neden = f"NLI cross-encoder tutarlı/uyumlu (celiski={c_ort:.2f}, tutarli={e_ort:.2f})."

    return {
        "sinif": sinif,
        "guc": guc,
        "celiski_olasiligi": round(c_ort, 4),
        "celiski_min": round(c_min, 4),
        "celiski_maks": round(c_maks, 4),
        "tutarli_olasiligi": round(e_ort, 4),
        "belirsiz_olasiligi": round(n_ort, 4),
        "elendi": False,
        "neden": neden,
    }


def _satir_anahtarlari(cumle):
    """Büyük tutanak aday seçici (inverted index) için satırdan içerik kökleri ve sayı/özel-ad belirteçleri çıkarır."""
    kelimeler = kelimelere_ayir(cumle or "")
    kokler = set()
    for w in kelimeler:
        if len(w) < 3 or w in _ADAY_DURAK:
            continue
        katli = ascii_katla(w)
        kokler.add(katli[:5] if len(katli) >= 5 else katli)
    sayilar = set(re.findall(r"\b\d+(?:[:.,]\d+)?\b", cumle or ""))
    olumsuz = bool(_ADAY_OLUMSUZ_RE.search(kucult(cumle or "")))
    return kokler, sayilar, olumsuz


def aday_ciftleri_sec(
    konusma,
    capraz_dahil=False,
    maks_aday=VARSAYILAN_MAKS_ADAY,
    pencere_esik=VARSAYILAN_ADAY_PENCERE_ESIK,
):
    """NLI cross-encoder öncesi aday cümle çiftlerini seçer.

    - Küçük tutanaklarda (`len(konusma) <= pencere_esik`): tüm uygun çiftleri döndürür (0 recall kaybı).
    - Büyük tutanaklarda (örn. 500+ satır): ters indeks (inverted index) ile ortak içerik kökü / sayı /
      zıt kutup paylaşan çiftleri O(N^2) tam tarama yapmadan hızlıca puanlayıp en iyi `maks_aday` çifti seçer.
    Dönüş: [(ia, ib, farkli_konusmaci), ...]
    """
    n = len(konusma or [])
    if n < 2:
        return []

    if n <= pencere_esik:
        sonuc = []
        for ia, ib in combinations(konusma, 2):
            farkli = konusmaci_anahtari(ia.get("konusmaci", "")) != konusmaci_anahtari(ib.get("konusmaci", ""))
            if farkli and not capraz_dahil:
                continue
            sonuc.append((ia, ib, farkli))
        return sonuc

    # Büyük tutanaklar için ters indeks tabanlı hızlı aday seçimi
    kon_anahtarlar = [konusmaci_anahtari(s.get("konusmaci", "")) for s in konusma]
    ozellikler = [_satir_anahtarlari(s.get("cumle", "")) for s in konusma]

    ters_indeks = defaultdict(list)
    for idx, (kokler, sayilar, _) in enumerate(ozellikler):
        for k in kokler:
            ters_indeks[k].append(idx)
        for sy in sayilar:
            ters_indeks[f"#{sy}"].append(idx)

    # Aşırı yaygın terimleri (belgenin >%30'unda geçen) atla
    yaygin_esik = max(25, int(n * 0.30))
    cift_skor = defaultdict(float)

    for anahtar, indeksler in ters_indeks.items():
        if len(indeksler) < 2 or len(indeksler) > yaygin_esik:
            continue
        agirlik = 1.5 if anahtar.startswith("#") else (1.0 / (1.0 + 0.1 * len(indeksler)))
        for pos_a in range(len(indeksler)):
            i = indeksler[pos_a]
            for pos_b in range(pos_a + 1, len(indeksler)):
                j = indeksler[pos_b]
                farkli = kon_anahtarlar[i] != kon_anahtarlar[j]
                if farkli and not capraz_dahil:
                    continue
                cift_skor[(i, j)] += agirlik

    # Zıt kutupluluk bonusu (+0.6) ve konuşmacı-içi yakınlık bonusu
    puanli = []
    for (i, j), taban_skor in cift_skor.items():
        farkli = kon_anahtarlar[i] != kon_anahtarlar[j]
        olumsuz_i = ozellikler[i][2]
        olumsuz_j = ozellikler[j][2]
        skor = taban_skor + (0.6 if olumsuz_i != olumsuz_j else 0.0)
        if not farkli:
            skor += 0.25
        puanli.append((skor, i, j, farkli))

    puanli.sort(key=lambda x: (-x[0], x[1], x[2]))
    secilen = puanli[:max(1, int(maks_aday))]
    return [(konusma[i], konusma[j], farkli) for _, i, j, farkli in secilen]


def _nli_sinif_karari(ab, ba, esik_orta, esik_yuksek, min_yon_esik):
    """Tek bir çiftin (A->B) ve (B->A) olasılıklarından 3-sınıflı karar sözlüğü üretir."""
    c_ab = float(ab.get("contradiction", 0.0))
    c_ba = float(ba.get("contradiction", 0.0))
    e_ort = (float(ab.get("entailment", 0.0)) + float(ba.get("entailment", 0.0))) / 2.0
    n_ort = (float(ab.get("neutral", 0.0)) + float(ba.get("neutral", 0.0))) / 2.0
    c_ort = (c_ab + c_ba) / 2.0
    c_min = min(c_ab, c_ba)
    c_maks = max(c_ab, c_ba)

    if c_ort >= esik_yuksek and c_min >= min_yon_esik:
        sinif, guc = "celiski", "yüksek"
        neden = f"NLI cross-encoder yüksek çelişki skoru (ort={c_ort:.2f}, yönler={c_ab:.2f}/{c_ba:.2f})."
    elif c_ort >= esik_orta and c_min >= min_yon_esik:
        sinif, guc = "celiski", "orta"
        neden = f"NLI cross-encoder orta çelişki skoru (ort={c_ort:.2f}, yönler={c_ab:.2f}/{c_ba:.2f})."
    elif n_ort >= e_ort:
        sinif, guc = "belirsiz", "düşük"
        neden = f"NLI cross-encoder çelişki eşiğinin altında (celiski={c_ort:.2f}, belirsiz={n_ort:.2f})."
    else:
        sinif, guc = "tutarli", "düşük"
        neden = f"NLI cross-encoder tutarlı/uyumlu (celiski={c_ort:.2f}, tutarli={e_ort:.2f})."

    return {
        "sinif": sinif,
        "guc": guc,
        "celiski_olasiligi": round(c_ort, 4),
        "celiski_min": round(c_min, 4),
        "celiski_maks": round(c_maks, 4),
        "tutarli_olasiligi": round(e_ort, 4),
        "belirsiz_olasiligi": round(n_ort, 4),
        "elendi": False,
        "neden": neden,
    }


def _capraz_etiket_belirle(kon_a, kon_b):
    roller = {konusmaci_rolu(kon_a), konusmaci_rolu(kon_b)}
    if "delil" in roller:
        return "delil-ifade çelişkisi"
    if roller == {"tanık", "şüpheli"}:
        return "tanık-şüpheli çelişkisi"
    return "çapraz beyan farkı"


def nli_analiz(
    konusma,
    model=None,
    min_guc="orta",
    capraz_dahil=False,
    esik_orta=VARSAYILAN_ESIK_ORTA,
    esik_yuksek=VARSAYILAN_ESIK_YUKSEK,
    capraz_esik_orta=VARSAYILAN_CAPRAZ_ESIK_ORTA,
    min_yon_esik=VARSAYILAN_MIN_YON_ESIK,
    kalkan_acik=True,
    sadece_yerel=False,
    cihaz=None,
    puanlayici=None,
    maks_aday=VARSAYILAN_MAKS_ADAY,
    pencere_esik=VARSAYILAN_ADAY_PENCERE_ESIK,
    batch_boyut=VARSAYILAN_BATCH_BOYUT,
):
    """Konuşmadaki cümle çiftlerini çevrimdışı NLI cross-encoder ile tarar.

    Büyük tutanaklarda (len(konusma) > pencere_esik) akıllı aday seçici (inverted index)
    ve mini-batch çıkarım kullanarak CPU maliyetini dramatik biçimde azaltır.

    `anlamsal_analiz` ile uyumlu şema döndürür:
      {'tutarsizliklar': [...], 'riskler': [], 'model': ..., 'saglayici': 'nli',
       'cevrimdisi': True, 'parca_sayisi': 1, 'aday_sayisi': int, 'elenen_sayisi': int}
    """
    esik_orta = _esik_dogrula("esik_orta", esik_orta)
    esik_yuksek = _esik_dogrula("esik_yuksek", esik_yuksek)
    capraz_esik_orta = _esik_dogrula("capraz_esik_orta", capraz_esik_orta)
    min_yon_esik = _esik_dogrula("min_yon_esik", min_yon_esik)
    secilen_model = model or VARSAYILAN_NLI_MODEL
    if not konusma:
        return {
            "tutarsizliklar": [],
            "riskler": [],
            "model": secilen_model,
            "saglayici": "nli",
            "cevrimdisi": True,
            "parca_sayisi": 0,
            "aday_sayisi": 0,
            "elenen_sayisi": 0,
        }

    esik_seviye = _GUC_SIRASI.get(min_guc, 2)
    ham_adaylar = aday_ciftleri_sec(
        konusma,
        capraz_dahil=capraz_dahil,
        maks_aday=maks_aday,
        pencere_esik=pencere_esik,
    )

    # Deterministik ön-eleme (modeli hiç yormadan FP adaylarını düşür)
    gecen_adaylar = []
    elenen_sayisi = 0
    for ia, ib, farkli in ham_adaylar:
        if kalkan_acik:
            if _baglam_yetersiz_mi(
                ia["cumle"], ib["cumle"],
                ifade_tarihi_a=ia.get("ifade_tarihi"),
                ifade_tarihi_b=ib.get("ifade_tarihi"),
            ) or _deterministik_elensin_mi(
                ia["cumle"], ib["cumle"],
                farkli_konusmaci=farkli,
                ifade_tarihi_a=ia.get("ifade_tarihi"),
                ifade_tarihi_b=ib.get("ifade_tarihi"),
            ):
                elenen_sayisi += 1
                continue
        gecen_adaylar.append((ia, ib, farkli))

    tutarsizliklar = []
    if not gecen_adaylar:
        return {
            "tutarsizliklar": [],
            "riskler": [],
            "model": secilen_model,
            "saglayici": "nli",
            "cevrimdisi": True,
            "parca_sayisi": 1,
            "aday_sayisi": 0,
            "elenen_sayisi": elenen_sayisi,
        }

    # Puanlama: testlerde enjekte edilen puanlayıcı veya gerçek modelde mini-batch çıkarım
    sonuc_ciftleri = []
    if puanlayici is not None:
        for ia, ib, farkli in gecen_adaylar:
            ab = puanlayici(ia["cumle"], ib["cumle"])
            ba = puanlayici(ib["cumle"], ia["cumle"])
            etkin_esik = max(esik_orta, capraz_esik_orta) if farkli else esik_orta
            sonuc_ciftleri.append((ia, ib, farkli, _nli_sinif_karari(ab, ba, etkin_esik, esik_yuksek, min_yon_esik)))
    else:
        paket = _modeli_yukle(model_adi=secilen_model, sadece_yerel=sadece_yerel, cihaz=cihaz)
        yonlu_ciftler = []
        for ia, ib, _ in gecen_adaylar:
            yonlu_ciftler.append((ia["cumle"], ib["cumle"]))
            yonlu_ciftler.append((ib["cumle"], ia["cumle"]))
        tum_olas = []
        adim = max(2, int(batch_boyut))
        for bas in range(0, len(yonlu_ciftler), adim):
            tum_olas.extend(_tek_yonlu_olasiliklar(yonlu_ciftler[bas:bas + adim], paket))
        for idx, (ia, ib, farkli) in enumerate(gecen_adaylar):
            ab = tum_olas[2 * idx]
            ba = tum_olas[2 * idx + 1]
            etkin_esik = max(esik_orta, capraz_esik_orta) if farkli else esik_orta
            sonuc_ciftleri.append((ia, ib, farkli, _nli_sinif_karari(ab, ba, etkin_esik, esik_yuksek, min_yon_esik)))

    for ia, ib, farkli, sonuc in sonuc_ciftleri:
        if sonuc["sinif"] != "celiski":
            continue
        if _GUC_SIRASI.get(sonuc["guc"], 1) < esik_seviye:
            continue

        if farkli:
            konusmaci_ad = (
                f"{konusmaci_temel_adi(ia['konusmaci'])} ↔ {konusmaci_temel_adi(ib['konusmaci'])}"
            )
            etiket = _capraz_etiket_belirle(ia["konusmaci"], ib["konusmaci"])
        else:
            konusmaci_ad = konusmaci_temel_adi(ia["konusmaci"])
            etiket = "olası tutarsızlık"

        tutarsizliklar.append({
            "konusmaci": konusmaci_ad,
            "ifade_a": ia,
            "ifade_b": ib,
            "etiket": etiket,
            "guc": sonuc["guc"],
            "gerekce": sonuc["neden"],
            "nli_skor": sonuc["celiski_olasiligi"],
            "sinif": sonuc["sinif"],
            "kaynak": "nli_cross_encoder",
        })

    return {
        "tutarsizliklar": tutarsizliklar,
        "riskler": [],
        "model": secilen_model,
        "saglayici": "nli",
        "cevrimdisi": True,
        "parca_sayisi": 1,
        "aday_sayisi": len(gecen_adaylar),
        "elenen_sayisi": elenen_sayisi,
    }
