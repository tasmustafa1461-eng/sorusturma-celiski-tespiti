"""Kendini düzeltme işareti (v0.1.1: calistir.py çıktısına bağlı).

"Dün akşam işteydim aslında." gibi cümleler çoğu zaman yalan değil, kişinin kendi
sözünü düzeltmesidir. Bu modül, bir tutarsızlık çiftinin SONRAKİ cümlesinde düzeltme
işareti varsa çifti "olası düzeltme" olarak etiketler.

Çifti silmez, gücünü düşürmez: düzeltme de incelenmesi gereken bir bilgidir.
Sadece etiketini ve gerekçesini değiştirir. Karar yine insana aittir.
"""
from on_isleme import kelimelere_ayir

# Kelime dizisi olarak aranır (alt dize değil). "yani" bilerek yok: dolgu sözü olarak
# çok sık geçer, neredeyse her cümleyi işaretlerdi.
ISARETLER = [
    ("aslında",),
    ("pardon",),
    ("affedersiniz",),
    ("yanlış", "söyledim"),
    ("yanlış", "hatırlamışım"),
    ("yanılmışım",),
    ("karıştırdım",),
    ("karıştırmışım",),
    ("düzeltiyorum",),
    ("demek", "istediğim"),
    ("hayır", "hayır"),
]


def duzeltme_isareti(cumle):
    """Cümlede düzeltme işareti varsa işareti (metin olarak), yoksa None döndürür."""
    kel = kelimelere_ayir(cumle)
    for isaret in ISARETLER:
        n = len(isaret)
        for i in range(len(kel) - n + 1):
            if tuple(kel[i:i + n]) == isaret:
                return " ".join(isaret)
    return None


def etiketle(tutarsizliklar):
    """celiskileri_bul() çıktısına 'etiket' alanı ekler.
    Sonraki cümlede düzeltme işareti varsa: 'olası düzeltme', yoksa 'olası tutarsızlık'."""
    for t in tutarsizliklar:
        isaret = duzeltme_isareti(t["ifade_b"]["cumle"])
        if isaret:
            t["etiket"] = "olası düzeltme"
            t["gerekce"] += f'; sonraki cümlede düzeltme işareti: "{isaret}"'
        else:
            t["etiket"] = "olası tutarsızlık"
    return tutarsizliklar
