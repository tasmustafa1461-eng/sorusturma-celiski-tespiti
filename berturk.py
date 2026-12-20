"""Yerel BERTurk (dbmdz/bert-base-turkish-cased) ile en yakın iki karşıt risk örneğini gösterir.

Saf Python çekirdeğini bozmaz: `torch` ve `transformers` yalnızca gerçek model
yüklenirken içe aktarılır. Testlerde `model` enjekte edilerek sıfır dış
bağımlılıkla çalıştırılabilir.

Not: Benzerlik farkı bir olasılık veya otomatik karar değildir; yalnız insan
incelemesine yardımcı karşılaştırma sunar.
"""
import csv
import importlib.util
from pathlib import Path

MODEL = "dbmdz/bert-base-turkish-cased"
SURUM = "b6e1de16c983e0f2c70664591ea3f22810072608"


def _berturk_snapshot_mevcut_mu():
    """Yerel HuggingFace önbelleğinde BERTurk model ağırlıklarının bulunup bulunmadığını kontrol eder."""
    kok = Path.home() / ".cache" / "huggingface" / "hub" / "models--dbmdz--bert-base-turkish-cased" / "snapshots" / SURUM
    return (kok / "model.safetensors").is_file() or (kok / "pytorch_model.bin").is_file()


def berturk_mevcut_mu():
    """`torch`, `transformers` paketlerinin ve yerel BERTurk ağırlıklarının mevcut olup olmadığını döndürür."""
    return bool(
        importlib.util.find_spec("torch")
        and importlib.util.find_spec("transformers")
        and _berturk_snapshot_mevcut_mu()
    )


def _veri_yolu(ad):
    yerel = Path(__file__).parent / "veri" / ad
    if yerel.is_file():
        return yerel
    try:
        from on_isleme import kaynak_klasoru
        return Path(kaynak_klasoru()) / "veri" / ad
    except Exception:
        return yerel


def veri(ad):
    with _veri_yolu(ad).open(encoding="utf-8-sig", newline="") as f:
        return [
            (r["cumle"], int(r["riskli"]))
            for r in csv.DictReader(line for line in f if not line.startswith("#"))
        ]


class Berturk:
    def __init__(self):
        from yerel_nlp import baslat
        self.torch, self.cihaz = baslat()
        from transformers import BertModel, BertTokenizerFast
        args = dict(revision=SURUM, local_files_only=True)
        from transformers.utils import logging
        logging.set_verbosity_error()
        try:
            self.tok = BertTokenizerFast.from_pretrained(MODEL, **args)
            try:
                self.model = BertModel.from_pretrained(
                    MODEL, **args, use_safetensors=True, add_pooling_layer=False
                ).eval().to(self.cihaz)
            except OSError:
                self.model = BertModel.from_pretrained(
                    MODEL, **args, use_safetensors=False, add_pooling_layer=False
                ).eval().to(self.cihaz)
        except OSError as e:
            raise FileNotFoundError(
                "Yerel BERTurk modeli önbellekte bulunamadı. "
                "Çevrimdışı kullanım için önce BERTurk.cmd veya 'python berturk_kur.py' ile modeli indirin."
            ) from e
        self.ornek = veri("risk_veri_v1.csv")
        self.matris = self.kodla([x for x, _ in self.ornek])[0]
        self.gruplar = [[i for i, (_, y) in enumerate(self.ornek) if y == k] for k in (0, 1)]

    def kodla(self, metin):
        t = self.torch
        kod = self.tok(metin, truncation=False, padding=False, verbose=False)
        sec = [i for i, ids in enumerate(kod["input_ids"]) if len(ids) <= 512]
        if not sec:
            return None, []
        with t.inference_mode():
            sonuc = []
            for j in range(0, len(sec), 12):
                grup = [{k: v[i] for k, v in kod.items()} for i in sec[j:j + 12]]
                x = self.tok.pad(grup, padding=True, return_tensors="pt", verbose=False).to(self.cihaz)
                h = self.model(**x).last_hidden_state
                maske = x.attention_mask.unsqueeze(-1)
                sonuc.append(t.nn.functional.normalize((h * maske).sum(1) / maske.sum(1)))
            return t.cat(sonuc), sec

    def karsilastir(self, metin):
        for j in range(0, len(metin), 24):
            grup = metin[j:j + 24]
            h, sec = self.kodla(grup)
            sonuc = [None] * len(grup)
            if sec:
                for i, skor in zip(sec, (h @ self.matris.T).tolist()):
                    iyi, risk = [max(g, key=skor.__getitem__) for g in self.gruplar]
                    sonuc[i] = (skor[risk] - skor[iyi], self.ornek[risk][0], self.ornek[iyi][0])
            yield from sonuc


def koruyucu(cumle):
    from risk import cumleyi_tara, KORUYUCU_AD
    _, bulunan = cumleyi_tara(cumle)
    return {ad for ad, _ in bulunan} == {KORUYUCU_AD}


def berturk_analiz_et(konusma, model=None):
    """Konuşmadaki her cümleyi yerel BERTurk ile risk/masum referans örnekleriyle karşılaştırır.

    Yapılandırılmış sözlük döndürür; Web arayüzü, HTML rapor ve CLI ortak biçimde tüketir.
    """
    if not konusma:
        return {
            "model": MODEL,
            "surum": SURUM,
            "cihaz": None,
            "referans_sayisi": 0,
            "sonuclar": [],
            "pozitif_sayisi": 0,
            "not": "Pozitif fark riskli örneğe daha yakın. Benzerlik bir olasılık veya karar değildir.",
        }
    etkin_model = model if model is not None else Berturk()
    cumleler = [s["cumle"] for s in konusma]
    sonuclar = []
    pozitif = 0
    for s, ham in zip(konusma, etkin_model.karsilastir(cumleler)):
        kayit = {
            "sira": s["sira"],
            "konusmaci": s.get("konusmaci", ""),
            "cumle": s["cumle"],
        }
        if ham is None:
            kayit["durum"] = "uzun"
            kayit["fark"] = None
            kayit["aciklama"] = "512 token sınırı aşıldı, atlandı."
        elif koruyucu(s["cumle"]):
            kayit["durum"] = "koruyucu"
            kayit["fark"] = None
            kayit["aciklama"] = "Olası koruyucu uyarı. Benzerlik tek başına yanıltabileceği için fark gösterilmedi."
        else:
            fark, risk_ornek, iyi_ornek = ham
            fark_r = round(float(fark), 4)
            if fark_r > 0:
                pozitif += 1
            kayit["durum"] = "ok"
            kayit["fark"] = fark_r
            kayit["riskli_ornek"] = risk_ornek
            kayit["masum_ornek"] = iyi_ornek
        sonuclar.append(kayit)
    return {
        "model": MODEL,
        "surum": SURUM,
        "cihaz": getattr(etkin_model, "cihaz", None),
        "referans_sayisi": len(getattr(etkin_model, "ornek", [])),
        "sonuclar": sonuclar,
        "pozitif_sayisi": pozitif,
        "not": "Pozitif fark riskli örneğe daha yakın. Benzerlik bir olasılık veya karar değildir.",
    }


def incele(konusma, model=None):
    print("\n=== BERTurk · RİSK ÖRNEKLERİYLE KARŞILAŞTIRMA ===")
    print("Pozitif fark riskli örneğe daha yakın. Benzerlik bir olasılık veya karar değildir.")
    if not konusma:
        return
    rapor = berturk_analiz_et(konusma, model=model)
    for k in rapor["sonuclar"]:
        print(f"#{k['sira']} {k['cumle']}")
        if k["durum"] == "uzun":
            print(f"  {k['aciklama']}")
        elif k["durum"] == "koruyucu":
            print(f"  {k['aciklama']}")
        else:
            print(f"  Fark {k['fark']:+.3f} | Riskli örnek: {k['riskli_ornek']}\n  Masum örnek: {k['masum_ornek']}")
