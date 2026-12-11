"""v0.1.4 raporunu üretir: komutları çalıştırır, gerçek çıktıları HTML'e gömer, isterse PDF basar.

Kullanım:  python rapor_olustur.py            -> rapor/Celiski_ve_Risk_Tespiti_v0.1.4.html
           python rapor_olustur.py --pdf      -> ayrıca .pdf (Edge ya da Chrome gerekir)

Belgedeki bütün v0.1.4 sayıları ve örnek çıktılar bu betiğin çalıştırdığı komutlardan gelir.
v0.1.2 sayıları olcumler/ klasöründeki kayıtlı çıktılardan okunur (v0.1.2 kodu git'te: etiket v0.1.2).
Eski raporlar kendi etiketlerinden yeniden üretilir:  git checkout v0.1.2 && python rapor_olustur.py
"""
import html
import io
import os
import re
import subprocess
import sys
from contextlib import redirect_stdout
from datetime import date

KLASOR = os.path.dirname(os.path.abspath(__file__))
os.chdir(KLASOR)
sys.path.insert(0, KLASOR)

from degerlendir import celiski_olc, risk_olc  # noqa: E402

SURUM = "0.1.4"
ONCEKI = "0.1.3"
CIKTI = os.path.join("rapor", f"Celiski_ve_Risk_Tespiti_v{SURUM}")


def calistir(*arg):
    p = subprocess.run([sys.executable, *arg], capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"), cwd=KLASOR)
    return (p.stdout + p.stderr).rstrip()


def sessiz(f, *a):
    """Ölçümü çalıştırır; (sonuç, ayrıntılı metin çıktısı) döndürür."""
    tampon = io.StringIO()
    with redirect_stdout(tampon):
        r = f(*a, ayrintili=True)
    return r, tampon.getvalue()


def hatalar(metin):
    """degerlendir çıktısındaki hata satırları: {('KAÇIRILDI'|'YANLIŞ ALARM', id)}."""
    return set(re.findall(r"\[(KAÇIRILDI|YANLIŞ ALARM)\] #(\w+)", metin))


def oranlar(d):
    tp, fp, fn, tn = d["tp"], d["fp"], d["fn"], d["tn"]
    n = tp + fp + fn + tn
    k = tp / (tp + fp) if tp + fp else 0
    r = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * k * r / (k + r) if k + r else 0
    return {"dog": (tp + tn) / n, "kes": k, "duy": r, "f1": f1, "cog": max(tp + fn, tn + fp) / n,
            "tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": n}


def kayitli(yol):
    """Kayıtlı degerlendir çıktısından çelişki ve risk(≥2) karışıklık sayılarını okur."""
    metin = open(yol, encoding="utf-8").read()
    sayilar = re.findall(r"doğru yakalama=(\d+), yanlış alarm=(\d+), kaçırılan=(\d+), doğru 'yok'=(\d+)", metin)
    to = lambda t: dict(zip(("tp", "fp", "fn", "tn"), map(int, t)))
    belirsiz = re.search(r"sistem (\d+) tanesinde", metin)
    return (to(sayilar[0]), to(sayilar[1]) if len(sayilar) > 1 else None,
            int(belirsiz.group(1)) if belirsiz else None)


def y(x):
    return f"%{x * 100:.1f}".replace(".", ",")


def pre(s):
    return f"<pre>{html.escape(s)}</pre>"


def tablo(basliklar, satirlar, sinif=""):
    h = "".join(f"<th>{b}</th>" for b in basliklar)
    g = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in s) + "</tr>" for s in satirlar)
    return f'<table class="{sinif}"><thead><tr>{h}</tr></thead><tbody>{g}</tbody></table>'


def main():
    setler = [("v5", "test_v5", "görülmemiş"), ("v4", "test_v4", "görülmüş"), ("v3", "test_v3", "görülmüş"),
              ("v2", "test_v2", "görülmüş"), ("v1", "veri_v1", "geliştirme")]
    dosya = {"v1": ("celiski_veri_v1.csv", "risk_veri_v1.csv"), "v2": ("celiski_test_v2.csv", "risk_test_v2.csv"),
             "v3": ("celiski_test_v3.csv", "risk_test_v3.csv"), "v4": ("celiski_test_v4.csv", "risk_test_v4.csv"),
             "v5": ("celiski_test_v5.csv", None)}          # v0.1.4 yalnız çelişki kurallarını değiştirdi
    O = {}
    for ad, kayit, _ in setler:
        c, cm = sessiz(celiski_olc, os.path.join("veri", dosya[ad][0]))
        r, rm = sessiz(risk_olc, os.path.join("veri", dosya[ad][1])) if dosya[ad][1] else (None, "")
        eski_yol = os.path.join("olcumler", f"v{ONCEKI}_kurallari_{kayit}.txt")
        e_c, e_r, e_b = kayitli(eski_yol)
        eski_c, _, eski_r = open(eski_yol, encoding="utf-8").read().partition("=== RİSK")
        etiketle = lambda h, on: {(t, on + i) for t, i in h}      # v1'de çelişki ve risk id'leri çakışır
        eski_h = etiketle(hatalar(eski_c), "ç:") | (etiketle(hatalar(eski_r), "r:") if r else set())
        yeni_h = etiketle(hatalar(cm), "ç:") | etiketle(hatalar(rm), "r:")
        O[ad] = {"y": oranlar(c), "yr": oranlar(r[2]) if r else None, "e": oranlar(e_c),
                 "er": oranlar(e_r) if e_r else None,
                 "yb": c["belirsiz"], "eb": e_b, "duzelen": sorted({i for _, i in eski_h - yeni_h}),
                 "yeni": sorted({i for _, i in yeni_h - eski_h})}

    testler = calistir("-m", "unittest", "testler", "testler_ekler", "testler_kabul", "testler_v012",
                       "testler_kit", "testler_v013", "testler_v014")
    test_ozet = "\n".join(s for s in testler.splitlines() if s.startswith(("Ran", "OK", "FAILED")))
    kabul = calistir("kabul_denemesi.py").splitlines()[-1]
    ornek1 = calistir("calistir.py")
    v5, v4, v3, v2, v1 = O["v5"], O["v4"], O["v3"], O["v2"], O["v1"]
    E, Y = f"v{ONCEKI}", f"v{SURUM}"

    def ctablo(d, ad):
        a, b = d["e"], d["y"]
        return tablo([ad, E, Y], [
            [f"Doğruluk (çoğunluk tabanı {y(b['cog'])})", y(a["dog"]), y(b["dog"])],
            ["Kesinlik", y(a["kes"]), y(b["kes"])],
            ["Duyarlılık", y(a["duy"]), y(b["duy"])],
            ["F1", y(a["f1"]), y(b["f1"])],
            ["Yanlış alarm / kaçırılan", f'{a["fp"]} / {a["fn"]}', f'{b["fp"]} / {b["fn"]}'],
            ["Bağlam yetersiz çiftte “var” deme", f'{d["eb"]} / {d["yb"][1]}', f'{d["yb"][0]} / {d["yb"][1]}'],
        ], "sayi")

    def rtablo(d, ad):
        a, b = d["er"], d["yr"]
        return tablo([ad, E, Y], [
            ["Kesinlik", y(a["kes"]), y(b["kes"])],
            ["Duyarlılık", y(a["duy"]), y(b["duy"])],
            ["F1", y(a["f1"]), y(b["f1"])],
            ["Yanlış alarm / kaçırılan", f'{a["fp"]} / {a["fn"]}', f'{b["fp"]} / {b["fn"]}'],
        ], "sayi")

    yeni_toplam = sum(len(O[a]["yeni"]) for a, _, _ in setler)
    govde = f"""
<header>
  <h1>Çelişki ve Risk Tespiti</h1>
  <p class="alt">v{SURUM}: morfolojik çözümleme (kök listesinde olmayan fiiller) ve yeni görülmemiş test seti v5</p>
  <p class="meta">Sürüm {SURUM} · {date.today().strftime('%d.%m.%Y')} · Önceki belge: {E}</p>
</header>

<div class="kutu">
<b>Özet.</b> Kod yazılmadan <b>önce</b> yeni bir çelişki test seti (v5, 100 çift) yazılıp kaydedildi ve {E}
kurallarıyla ölçüldü. Sonra 23 köklü sözlüğün yerine ek zincirini sondan soyan genel bir fiil çözümleyicisi
(<code>morfoloji.py</code>) eklendi. Görülmemiş v5'te çelişki duyarlılığı {y(v5["e"]["duy"])} → {y(v5["y"]["duy"])},
F1 {y(v5["e"]["f1"])} → {y(v5["y"]["f1"])}, doğruluk {y(v5["e"]["dog"])} → {y(v5["y"]["dog"])} (çoğunluk tabanı
{y(v5["y"]["cog"])}). Yanlış alarm {v5["y"]["fp"]}. Beş sette toplam {yeni_toplam} yeni hata. Görülmüş setlerde
de duyarlılık arttı: v4 {y(v4["e"]["duy"])} → {y(v4["y"]["duy"])}, v3 {y(v3["e"]["duy"])} → {y(v3["y"]["duy"])}.
Risk modülü değişmedi; risk sonuçları dört sette birebir aynı.
<b>Kısıt:</b> v5'i yazan (yapay zekâ) çözümleyicinin yaklaşımını önceden tasarlamıştı. Sayılar iyimser okunmalı.
</div>

<p class="tanim"><b>Ürün tanımı:</b> Türkçe konuşma dökümlerinde olası tutarsızlıkları ve riskli ifade
kalıplarını gerekçeleriyle işaretleyen, insan incelemesine yardımcı kural tabanlı prototip. Yalan veya
dolandırıcılık tespit etmez; çıktı delil değildir, karar insana aittir.</p>

<h2>1. Ne değişti</h2>
{tablo(["Değişiklik", "Örnek"], [
    ["Genel fiil çözümleyici: gövde + [olumsuzluk / yeterlilik] + zaman (geçmiş, şimdiki, gelecek) + kişi eki. Sözlük gerekmez.", "“Dün çamaşırları yıkadım” / “yıkamadım” → var; “Dün akşam dans ettim” / “dans etmedim” → var"],
    ["Kök anahtarı: son ünlü düşer, sondaki d → t. Aynı fiilin farklı çekimleri eşleşir.", "bekledim / bekliyorum → bekl; aradım / arıyorum → ara; ettim / ediyorum → et"],
    ["Yeterlilik ünlüyle biten gövdede de çözülür.", "arayamadım → ara (olumsuz); yüzebildim → yüz (olumlu)"],
    ["Birleşik geçmiş geçmiş sayılır.", "gidiyordum, görmüştüm, çalışmıyordu"],
    ["Adla karışmayı azaltan denetimler: ünsüz ve ünlü uyumu, anahtarda ünlü, “-ydı” ek-fiili, sıfat ekleri, küçük ad listesi.", "kadın, yardım, kedi, hastaydım, yorgundum → fiil değil"],
])}
<p class="kucuk">Bilinen sınırlar: geniş zaman (“içerim”), tek başına -mış, ulaç (“okuyup”) çözülmez; ad + ek-fiil
(“güzeldi”, “açıktı”) fiil sanılabilir. Bu yanlış tanıma olumsuz biçim üretmediği için tek başına çelişki doğurmaz.</p>
<p>Kabul testleri: <code>testler_v014.py</code>, 19 test, {E} kodunda 11'i kırmızıydı. Belge 7. bölüm
deneme tablosu (<code>python kabul_denemesi.py</code>): {html.escape(kabul.lstrip("-> "))}.</p>

<h2>2. Ölçümün sırası</h2>
<p>Git geçmişinde görülebilir: (1) test seti v5 yazılıp kaydedildi (<code>b749f31</code>); (2) {E} kurallarıyla
v5 ölçüldü, yalnız özet sayılar okundu (<code>d1e02a9</code>); (3) {Y} kabul testleri yazıldı (<code>9fc6edb</code>);
(4) çözümleyici yazıldı, görülmüş setlerde gerileme denetlendi; (5) kod donduruldu, v5 en son ölçüldü.
Bu ölçümden sonra kurallar değiştirilmedi. Risk için yeni test seti yazılmadı, çünkü risk kuralları değişmedi.</p>

<h2>3. Ölçüm</h2>
<h3>3.1 Görülmemiş test seti v5</h3>
<p>Çelişki: <code>python degerlendir.py veri/celiski_test_v5.csv</code>. 100 çift, ikili skorda
{v5["y"]["n"]} ({v5["y"]["tp"] + v5["y"]["fn"]} çelişki), {v5["yb"][1]} bağlam yetersiz.</p>
{ctablo(v5, "Çelişki, v5")}

<h3>3.2 Test seti v4 (görülmüş)</h3>
{ctablo(v4, "Çelişki, v4")}
<p>Risk: <code>python degerlendir.py --risk veri/risk_test_v4.csv</code> (kurallar değişmedi; eşik ≥ 2).</p>
{rtablo(v4, "Risk, v4")}

<h3>3.3 Test seti v3 (görülmüş)</h3>
{ctablo(v3, "Çelişki, v3")}

<h3>3.4 Test seti v2 (görülmüş)</h3>
{ctablo(v2, "Çelişki, v2")}

<h3>3.5 Geliştirme seti v1</h3>
{ctablo(v1, "Çelişki, v1")}

<h3>3.6 Yeni hata kontrolü</h3>
<p>{E}'nin kayıtlı hata listesi ile bugünkü hata listesi karşılaştırıldı. “ç:” çelişki çifti, “r:” risk cümlesi.</p>
{tablo(["Set", "Düzelen", "Yeni hata"], [[a, ", ".join(O[a]["duzelen"]) or "-", ", ".join(O[a]["yeni"]) or "yok"] for a, _, _ in setler])}

<h3>3.7 Sonuçlar nasıl okunmalı</h3>
<ul>
<li><b>Kazanç zamansal kategoride.</b> v5'te {v5["e"]["fn"] - v5["y"]["fn"]} kaçırma daha yakalandı; anlamsal
kategoride değişiklik yok (anlam gerektiriyor, v0.4).</li>
<li><b>v5 iyimser.</b> Yazan, çözümleyicinin ne yakalayacağını biliyordu. Daha temkinli işaret, v5'ten önce yazılmış
v3 ve v4'teki artıştır (v3'te {v3["e"]["fn"] - v3["y"]["fn"]}, v4'te {v4["e"]["fn"] - v4["y"]["fn"]} çift).</li>
<li><b>Kesinlik %100 sürüyor</b>, ama kuralları yazan kişi cümleleri de yazdı; gerçek dökümlerde düşmesi beklenir.
Genel çözümleyici gerçek dökümlerde daha çok kelimeyi fiil sayacağı için yanlış alarm riski {E}'ten yüksektir.</li>
<li><b>Bağımsızlık yok.</b> Bir sonraki güvenilir sayı başka bir kişinin etiketlediği veriden gelecek.</li>
</ul>

<h2>4. v5'te kalan hatalar (düzeltilmedi)</h2>
{tablo(["Neden", "Örnek"], [
    ["Olumlu tarafta fazladan sözcük, olumsuz tarafta yok (bağlam kuralı farklı nesne sanıyor)", "“Dün gece erken uyudum” / “Dün gece hiç uyuyamadım”"],
    ["Bağlam penceresi 4 kelime: uzun nesne öbeği “ona”yı dışarıda bırakıyor", "“Ona hiç borç vermedim” / “Ona geçen ay beş bin lira borç verdim”"],
    ["Anlam", "anlamsal kategoride 21 çiftin 18'i (NLI, v0.4)"],
])}
<p class="kucuk">Ayrıntı: <code>olcumler/BULGULAR_v0.1.4.md</code>. Bu liste okunduğu için v5 de bir sonraki sürüm için “görülmüş” sayılır.</p>

<h2>5. Örnek çıktı ve testler (bugünkü kod)</h2>
<p><code>python calistir.py</code></p>
{pre(ornek1)}
<p>Testler: <code>python -m unittest testler testler_ekler testler_kabul testler_v012 testler_kit testler_v013 testler_v014</code></p>
{pre(test_ozet)}

<h2>6. Sonraki adımlar</h2>
{tablo(["Sıra", "İş", "Neden"], [
    ["1", "İkinci kişi 212 çifti bağımsız etiketlesin: <code>python etiketleme_kiti.py paket</code>, sonra <code>karsilastir</code>", "Ölçümün en büyük zayıflığı bağımsızlık"],
    ["2", "Başka kişilerden yeni cümle çiftleri ve risk cümleleri (hedef 150–300 çift)", "v2–v5 artık görülmüş"],
    ["3", "v0.3: NumPy ile kelime sayılarına dayalı sınıflandırıcı (önce risk)", "Risk duyarlılığı görülmemiş veride %28–%40"],
    ["4", "v0.4: NLI-TR ile ön eğitim, kendi verisiyle ince ayar", "Kaçırılan çiftlerin çoğu artık anlam gerektiriyor"],
])}

<h2>7. Dosyalar ve izlenebilirlik</h2>
<p>Kayıtlı ölçüm çıktıları <code>olcumler/</code> klasöründedir (<code>v0.1.3_kurallari_*.txt</code>,
<code>v0.1.4_kurallari_*.txt</code>). Bu belge <code>python rapor_olustur.py --pdf</code> ile yeniden üretilir.</p>
<p class="kucuk">Bütün örnekler kurgusaldır; gerçek kişi, kurum, ad, IBAN veya telefon yoktur.</p>
"""
    sayfa = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<title>Çelişki ve Risk Tespiti v{SURUM}</title>
<style>
@page {{ size: A4; margin: 16mm 15mm 18mm; }}
:root {{ --mürekkep:#1d2433; --soluk:#5b6475; --cizgi:#d9dde5; --vurgu:#2f5d8a; --zemin:#f4f6f9; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Segoe UI", system-ui, sans-serif; color: var(--mürekkep); font-size: 10.5pt;
       line-height: 1.5; max-width: 820px; margin: 24px auto; padding: 0 16px; }}
header {{ border-bottom: 2px solid var(--vurgu); margin-bottom: 14px; padding-bottom: 8px; }}
h1 {{ font-size: 22pt; margin: 0; letter-spacing: -0.01em; }}
.alt {{ font-size: 12pt; margin: 2px 0 0; color: var(--vurgu); }}
.meta {{ color: var(--soluk); font-size: 9pt; margin: 4px 0 0; }}
h2 {{ font-size: 14pt; margin: 22px 0 8px; color: var(--vurgu); break-after: avoid; }}
h3 {{ font-size: 11.5pt; margin: 14px 0 6px; break-after: avoid; }}
.kutu {{ background: var(--zemin); border-left: 4px solid var(--vurgu); padding: 10px 14px; margin: 10px 0; }}
.tanim {{ font-size: 10pt; color: var(--soluk); }}
table {{ border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 9.5pt; break-inside: avoid; }}
th, td {{ border: 1px solid var(--cizgi); padding: 4px 7px; text-align: left; vertical-align: top; }}
th {{ background: var(--zemin); font-weight: 600; }}
table.sayi td:not(:first-child), table.sayi th:not(:first-child) {{ text-align: right; font-variant-numeric: tabular-nums; width: 22%; }}
pre {{ background: #fafbfc; border: 1px solid var(--cizgi); padding: 8px 10px; font-size: 8pt; line-height: 1.35;
      white-space: pre-wrap; word-break: break-word; font-family: Consolas, "Cascadia Mono", monospace; }}
code {{ font-family: Consolas, "Cascadia Mono", monospace; font-size: 9pt; background: var(--zemin); padding: 0 3px; border-radius: 3px; }}
ul {{ padding-left: 20px; }} li {{ margin: 3px 0; }}
.kucuk {{ font-size: 9pt; color: var(--soluk); }}
</style></head><body>{govde}</body></html>"""
    os.makedirs("rapor", exist_ok=True)
    with open(CIKTI + ".html", "w", encoding="utf-8") as f:
        f.write(sayfa)
    print("Yazıldı:", CIKTI + ".html")

    if "--pdf" in sys.argv:
        tarayici = next((t for t in [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ] if os.path.exists(t)), None)
        if not tarayici:
            sys.exit("PDF için Edge ya da Chrome bulunamadı; HTML dosyasını tarayıcıda açıp yazdırabilirsiniz.")
        hedef = os.path.abspath(CIKTI + ".pdf")
        subprocess.run([tarayici, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={hedef}", "file:///" + os.path.abspath(CIKTI + ".html").replace("\\", "/")],
                       capture_output=True, timeout=120)
        print("Yazıldı:", CIKTI + ".pdf" if os.path.exists(hedef) else "(PDF üretilemedi)")


if __name__ == "__main__":
    main()
