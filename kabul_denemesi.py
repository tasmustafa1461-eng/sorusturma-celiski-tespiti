"""Belgenin 7. bölümündeki "Denemenin gerçek çıktısı" tablosunu bugünkü kodla yeniden üretir.

Kullanım:  python kabul_denemesi.py

Her satırda: şimdiki sonuç, beklenen sonuç ve 'ok' ya da 'KIRMIZI'.
"""
import os
import subprocess
import sys
import tempfile

from celiski import celiskileri_bul, govde, iddialari_cikar
from on_isleme import cumlelere_ayir, konusma_oku
from risk import cumleyi_tara
from zaman import anahtar_metni

KLASOR = os.path.dirname(os.path.abspath(__file__))
kirmizi = 0


def guc(c1, c2):
    r = celiskileri_bul([{"sira": 1, "konusmaci": "K", "cumle": c1},
                         {"sira": 2, "konusmaci": "K", "cumle": c2}])
    return r[0]["guc"] if r else "yok"


def satir(simdi, bekl, metin, uyar=lambda s, b: s == b):
    global kirmizi
    durum = "ok" if uyar(simdi, bekl) else "KIRMIZI"
    kirmizi += durum != "ok"
    print(f"   {str(simdi):<7} (bekl. {str(bekl):<6}) {durum:<8} {metin}")


def main():
    print("A) ÇELİŞKİ KURALI (şimdiki / olması gereken)")
    for c1, c2 in [
        ("Geçen hafta Ankara'ya gittim.", "Bu hafta Ankara'ya gitmedim."),
        ("Dün Ali'yi gördüm.", "Dün akşam Ali'yi görmedim."),
        ("Saat sekizde Ali'yi gördüm.", "Saat dokuzda Ali'yi görmedim."),
        ("Ali'yi gördün mü?", "Ali'yi görmedim."),
        ("Dün neredeydin?", "Dün evdeydim."),
        ("Ali'yi gördüm.", "Ali'yi görmeyeceğim."),
        ("Sanırım Ali'yi gördüm.", "Ali'yi görmedim."),
        ("Ali 'geldim' dedi.", "Ali gelmedi."),
        ("O dün geldi.", "O dün gelmedi."),
        ("Ali'yi görmedim.", "Ali'nin kardeşini gördüm."),
    ]:
        satir(guc(c1, c2), "yok", f"{c1} / {c2}")

    print("\nB) KORUNMASI GEREKENLER")
    for c1, c2, b in [
        ("Dün Ali'yi gördüm.", "Dün Ali'yi hiç görmedim.", "yüksek"),
        ("Dün sabah işteydim.", "Dün akşam evdeydim.", "yok"),
        ("Saat 8'de Ali'yi gördüm.", "Saat 8'de Ali'yi görmedim.", "var"),
        ("Saat 8'de Ali'yi gördüm.", "Saat 9'da Ali'yi görmedim.", "yok"),
    ]:
        satir(guc(c1, c2), b, f"{c1} / {c2}",
              lambda s, b: (s != "yok") if b == "var" else s == b)

    print("\nC) KONUŞMACI ADI, SATIR İÇİ, KISALTMA, GÖVDE")
    k = konusma_oku("Tanık: Dün Ali'yi gördüm.\ntanık: Dün Ali'yi görmedim.")
    satir("var" if celiskileri_bul(k) else "yok", "var", "Tanık / tanık (aynı kişi)")
    satir(len(cumlelere_ayir("Dr. Ali geldi.")), 1, "'Dr. Ali geldi.' cümle sayısı")
    satir(govde("ankara"), "ankara", "govde('ankara')")
    satir(govde("kafede"), "kafe", "govde('kafede')")

    print("\nD) RİSK KURALI (puan / olması gereken)")
    for c, b in [
        ("Defteri unuttum.", "0"), ("Bu bir inanç meselesi.", "0"), ("İcraat çok iyiydi.", "0"),
        ("Şimdilik bekleyelim.", "0"), ("Bu bir facia değil, acil değil.", "0"),
        ("Hemen eve geldim, şimdi yemek yiyorum.", "0"), ("Kodu kimseyle paylaşma.", ">0"),
        ("Bana güvenin, acele edin.", ">0"), ("Kimseye söylemeyin, yoksa bloke olur.", "5"),
        ("Doğrulama kodunu söyler misiniz?", "3"), ("IBAN numaranı ver.", "3"),
    ]:
        p, bulunan = cumleyi_tara(c)
        ok = (p > 0) if b == ">0" else p == int(b)
        global kirmizi
        kirmizi += not ok
        print(f"   {p} puan (bekl. {b:<3}) {'ok' if ok else 'KIRMIZI':<8} {c:<40} "
              f"[{', '.join(a for a, _ in bulunan) or '-'}]")

    print("\nE) ZAMANI YAN CÜMLE DÜZEYİNDE ATAMAK")
    c = "Dün Ali'yi gördüm ama bugün Ali'yi görmedim."
    for i in iddialari_cikar(c):
        print(f"   iddia: {i['anahtar']} {'olumlu' if i['olumlu'] else 'olumsuz'} | zaman: {anahtar_metni(i['zaman'])}")
    r = celiskileri_bul([{"sira": 1, "konusmaci": "K", "cumle": c}])
    satir("çelişki" if r else "yok", "yok", c)

    print("\nF) UTF-8 OLMAYAN DOSYA (Windows ANSI)")
    with tempfile.TemporaryDirectory() as d:
        yol = os.path.join(d, "ansi.txt")
        with open(yol, "w", encoding="cp1254") as f:
            f.write("Tanık: Dün akşam evdeydim.\n")
        p = subprocess.run([sys.executable, os.path.join(KLASOR, "calistir.py"), yol],
                           capture_output=True, text=True, encoding="utf-8",
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    uyari = next((s for s in p.stdout.splitlines() if "UTF-8" in s), "")
    satir(p.returncode, 0, f"çıkış kodu | {uyari[:70]}")

    print(f"\n-> {kirmizi} satır beklenenden farklı")
    return kirmizi


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
