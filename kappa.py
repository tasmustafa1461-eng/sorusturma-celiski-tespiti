"""Etiketleyiciler arası uyum: Cohen's kappa (taslak, v0.2).

İki kişi aynı cümle çiftlerini birbirinden habersiz etiketler. Ham uyum yüzdesi
yanıltır, çünkü iki kişi rastgele etiketlese bile bir miktar anlaşır. Kappa bu
şans payını çıkarır:  kappa = (gözlenen uyum - şans uyumu) / (1 - şans uyumu)

Kabaca okuma: 0,8 üstü çok iyi; 0,6-0,8 iyi; 0,4-0,6 orta; 0,4 altı zayıf.
Etiketleyiciler zayıf anlaşıyorsa sorun model değil, etiket tanımıdır:
önce etiketleme kılavuzu düzeltilir.

Kullanım: python kappa.py etiketler_a.txt etiketler_b.txt   (her satırda bir etiket)
"""
import sys
from collections import Counter


def cohen_kappa(a, b):
    if len(a) != len(b) or not a:
        raise ValueError("İki liste aynı uzunlukta ve boş olmamalı")
    n = len(a)
    gozlenen = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    sans = sum(ca[k] * cb[k] for k in set(a) | set(b)) / (n * n)
    if sans == 1:
        return 1.0, gozlenen
    return (gozlenen - sans) / (1 - sans), gozlenen


def anlasmazliklar(a, b):
    """Hangi etiket çiftinde ayrışıldığını sayar: {('celiski','baglam_yetersiz'): 3, ...}"""
    return Counter((x, y) for x, y in zip(a, b) if x != y)


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    oku = lambda yol: [s.strip() for s in open(yol, encoding="utf-8") if s.strip()]
    a, b = oku(sys.argv[1]), oku(sys.argv[2])
    k, g = cohen_kappa(a, b)
    print(f"Çift sayısı: {len(a)} | ham uyum: {g:.1%} | kappa: {k:.2f}")
    for (x, y), adet in anlasmazliklar(a, b).most_common():
        print(f"  A '{x}' / B '{y}': {adet}")


if __name__ == "__main__":
    main()
