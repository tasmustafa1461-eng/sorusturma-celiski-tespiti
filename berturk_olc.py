"""BERTurk risk karşılaştırma başarım ölçümü (v2-v6 kurgusal risk test setleri)."""
from pathlib import Path
from berturk import Berturk, veri

if __name__ == "__main__":
    model = Berturk()
    ref = {x.casefold() for x, _ in model.ornek}
    print("Referans", len(ref))
    veri_dir = Path(__file__).parent / "veri"
    for p in sorted(veri_dir.glob("risk_test_v*.csv")):
        test = veri(p.name)
        ornek = [(x, y) for x, y in test if x.casefold() not in ref]
        skor = list(model.karsilastir([x for x, _ in ornek]))
        assert all(s is not None for s in skor)
        print(
            p.stem,
            "ortak", len(test) - len(ornek),
            "TP FP TN FN",
            [
                sum((int(s[0] > 0), y) == pair for s, (_, y) in zip(skor, ornek))
                for pair in [(1, 1), (1, 0), (0, 0), (0, 1)]
            ],
        )
    assert list(model.karsilastir(["ev " * 600])) == [None]
