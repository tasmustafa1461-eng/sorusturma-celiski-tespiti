"""Yerel, isteğe bağlı NLI ve BİLGE (BILGEM-AI/Bilge-embedding-1B) karşılaştırması.

Ağdan kod veya ağırlık indirmez (`HF_HUB_OFFLINE=1`, `local_files_only=True`).
BİLGE özel model kodu yükleme öncesinde SHA-256 özetiyle doğrulanır.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path

KOK = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "CeliskiNLP"
BILGE = (
    Path.home()
    / ".cache/huggingface/hub/models--BILGEM-AI--Bilge-embedding-1B"
    / "snapshots/fe3d333f21dca7dc28d62bffc9d9a8660f2efd16"
)
KOD_SHA = "483ac5fc0d47cb4dc453757f52f9d90fb945d217547b2b1b1f52b9d94a141220"


def bilge_mevcut_mu():
    """BİLGE yerel snapshot'ının ve torch/transformers paketlerinin mevcut olup olmadığını döndürür."""
    return bool(
        importlib.util.find_spec("torch")
        and importlib.util.find_spec("transformers")
        and (BILGE / "modeling_llama_bidirect.py").is_file()
    )


def baslat():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
    import torch
    return torch, "cuda" if torch.cuda.is_available() else "cpu"


class NLI:
    def __init__(self):
        self.torch, self.cihaz = baslat()
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        yol = KOK / "mdeberta-xnli"
        self.tok = AutoTokenizer.from_pretrained(yol, local_files_only=True)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            yol, local_files_only=True, use_safetensors=True
        ).eval().to(self.cihaz)
        self.indis = self.model.config.label2id["contradiction"]

    def puanla(self, ciftler):
        """İki yöndeki çelişki puanını verir. Uzun çiftleri kesmeden atlar."""
        for i in range(0, len(ciftler), 8):
            with self.torch.inference_mode():
                grup = ciftler[i:i + 8]
                girdiler = [(x, y) for a, b in grup for x, y in ((a, b), (b, a))]
                kod = self.tok(
                    [x for x, _ in girdiler],
                    [y for _, y in girdiler],
                    padding=False,
                    truncation=False,
                    return_token_type_ids=False,
                )
                uygun = [j for j, ids in enumerate(kod["input_ids"]) if len(ids) <= 512]
                skor = [None] * len(girdiler)
                if uygun:
                    batch = self.tok.pad(
                        [{"input_ids": kod["input_ids"][j]} for j in uygun],
                        padding=True,
                        return_tensors="pt",
                        verbose=False,
                    ).to(self.cihaz)
                    p = self.model(**batch).logits.float().softmax(-1)[:, self.indis].tolist()
                    for j, deger in zip(uygun, p):
                        skor[j] = deger
            yield from zip(skor[::2], skor[1::2])


def bilge_vektorler(metinler):
    """BİLGE STS yönergesi ve maskeli ortalama ile L2-normalize vektörler üretir."""
    torch, cihaz = baslat()
    from transformers import AutoTokenizer, AutoModel
    dosya = BILGE / "modeling_llama_bidirect.py"
    if not dosya.is_file():
        raise FileNotFoundError(f"Yerel BİLGE modeli bulunamadı: {BILGE}")
    if hashlib.sha256(dosya.read_bytes()).hexdigest() != KOD_SHA:
        raise RuntimeError("Yerel BİLGE kodu doğrulanamadı (SHA-256 uyuşmazlığı).")
    tok = AutoTokenizer.from_pretrained(BILGE, local_files_only=True)
    model = AutoModel.from_pretrained(
        BILGE,
        local_files_only=True,
        trust_remote_code=True,
        use_safetensors=True,
        dtype=torch.bfloat16 if cihaz == "cuda" else torch.float32,
        attn_implementation="eager",
    ).eval().to(cihaz)
    prompt = json.loads((BILGE / "config_sentence_transformers.json").read_text("utf-8"))["prompts"]["sts"]
    for i in range(0, len(metinler), 8):
        with torch.inference_mode():
            grup = [prompt + t for t in metinler[i:i + 8]]
            batch = tok(
                grup,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt",
                return_token_type_ids=False,
            ).to(cihaz)
            h = model(**batch).last_hidden_state
            m = batch["attention_mask"].unsqueeze(-1)
            v = torch.nn.functional.normalize(((h * m).sum(1) / m.sum(1)).float(), dim=1)
            sonuc = v.cpu().tolist()
        yield from sonuc


def bilge_benzerlik(ciftler):
    import math
    tekil = list(dict.fromkeys(t for cift in ciftler for t in cift))
    vektor = dict(zip(tekil, bilge_vektorler(tekil)))
    for a, b in ciftler:
        yield math.fsum(x * y for x, y in zip(vektor[a], vektor[b]))


def bilge_benzer_ifadeler(konusma, hedef_sira=None, ust_n=5, benzerlik_fn=None):
    """Seçilen ifadeye (varsayılan son ifade) konu bakımından en yakın satırları döndürür."""
    if len(konusma) < 2:
        return {
            "hedef": None,
            "benzerler": [],
            "not": "Konu benzerliği çelişki göstermez. En fazla ilk 512 token kullanılır.",
        }
    if hedef_sira is not None:
        hedef = next((s for s in konusma if s["sira"] == hedef_sira), konusma[-1])
    else:
        hedef = konusma[-1]
    diger = [s for s in konusma if s["sira"] != hedef["sira"]]
    fn = benzerlik_fn or bilge_benzerlik
    puanlar = list(fn([(s["cumle"], hedef["cumle"]) for s in diger]))
    sirali = sorted(zip(puanlar, diger), key=lambda p: p[0], reverse=True)
    return {
        "hedef": {
            "sira": hedef["sira"],
            "konusmaci": hedef.get("konusmaci", ""),
            "cumle": hedef["cumle"],
        },
        "benzerler": [
            {
                "sira": s["sira"],
                "konusmaci": s.get("konusmaci", ""),
                "cumle": s["cumle"],
                "puan": round(float(puan), 4),
            }
            for puan, s in sirali[:ust_n]
        ],
        "not": "Konu benzerliği çelişki göstermez. En fazla ilk 512 token kullanılır.",
    }


def benzerleri_goster(konusma, hedef_sira=None, ust_n=5, benzerlik_fn=None):
    """Seçilen ifadeye konu bakımından yakın satırları terminale yazdırır."""
    sonuc = bilge_benzer_ifadeler(konusma, hedef_sira=hedef_sira, ust_n=ust_n, benzerlik_fn=benzerlik_fn)
    if not sonuc["hedef"]:
        return
    h = sonuc["hedef"]
    print(f"\n=== BİLGE · #{h['sira']} İLE BENZER İFADELER ===")
    print(sonuc["not"])
    for b in sonuc["benzerler"]:
        print(f"{b['puan']:.3f} · #{b['sira']} [{b['konusmaci']}] {b['cumle']}")
