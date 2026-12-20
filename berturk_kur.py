"""Sadece sabitlenmiş model dosyalarını indirir. Konuşma dosyasını açmaz."""
from huggingface_hub import snapshot_download, try_to_load_from_cache
from berturk import MODEL, SURUM
from yerel_nlp import KOK


def kur(sadece_berturk=False):
    gerekli = ["config.json", "model.safetensors", "tokenizer_config.json", "vocab.txt"]
    if not all(isinstance(try_to_load_from_cache(MODEL, f, revision=SURUM), str)
               for f in gerekli):
        snapshot_download(MODEL, revision=SURUM, allow_patterns=gerekli)
    if sadece_berturk:
        return
    mdeberta_repo = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"
    mdeberta_rev = "8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c"
    hedef = KOK / "mdeberta-xnli"
    dosyalar = gerekli[:-1] + ["tokenizer.json", "spm.model", "special_tokens_map.json", "added_tokens.json"]
    if isinstance(try_to_load_from_cache(mdeberta_repo, "config.json"), str):
        return
    if not all((hedef / f).is_file() for f in dosyalar):
        snapshot_download(mdeberta_repo,
                          revision=mdeberta_rev,
                          local_dir=hedef, allow_patterns=dosyalar)


if __name__ == "__main__":
    import sys
    kur(sadece_berturk="--sadece-berturk" in sys.argv[1:])
