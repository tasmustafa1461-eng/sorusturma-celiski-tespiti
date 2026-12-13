"""Sıfır ek kurulumlu yerel web arayüzü (saf Python — veriler bilgisayarınızda kalır).

Kullanım:
    py -3 arayuz.py
    py -3 arayuz.py --port 8765 --no-browser

Yalnızca 127.0.0.1 üzerinde dinler. Yapay zekâ kutucuğu işaretlenmediği sürece
hiçbir metin bilgisayarın dışına gönderilmez.
"""
import base64
import datetime
import html
import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from anlamsal import anlamsal_analiz
from celiski import tum_celiskileri_bul, zaman_cizelgesi_olustur
from duzeltme import etiketle
from maskeleme import maskele
from on_isleme import docx_metin_oku, konusma_oku_ayrintili, tutanak_oku
from risk import konusmayi_tara

UYARI_NOTU = (
    "Not: Bu çıktı delil değildir. Olası tutarsızlık, yalan anlamına gelmez; dürüst insanlar da "
    "çelişebilir ve kendi sözünü düzeltebilir. 'Eşleşme gücü' kalibre edilmiş bir olasılık değildir; "
    "yalnızca kuralın ne kadar çok koşulunun tuttuğunu gösterir. Nihai değerlendirme soruşturmacıya aittir."
)

ORNEK_METIN = """# Tarih: 2026-12-13
Kamera Kaydı: Dün saat 22:15'te Atatürk Mahallesi Gazi Caddesi No: 14 banka önünde maskeli 3 kişi mavi araba ile görüntülendi.
PTS Kaydı: Dün saat 22:18'de 34 ABC 123 plakalı mavi araba meydan çıkışından geçti.
Kriminal Rapor: Olay yerinde bıçak vardı.

Görgü Tanığı: Dün saat 22:15'te şahsı bankada müşahade ettim.
Maskeliydi, 3 kişiydiler ve siyah motorla kaçtılar.
Duyduğuma göre elinde silah vardı.

Şüpheli: Dün 20:00 ile 23:00 arası ikametimdeydim, ikametimden çıkmadım.
Tek başımaydım, maske takmadım ve yanımda bıçak yoktu.
Herhangi bir suretle silah yoktu."""


def analiz_et(metin, maskele_acik=True, ai_acik=False, kisi_adlari=None):
    """Metni analiz edip arayüz ve HTML rapor için yapılandırılmış sözlük döndürür."""
    ham_metin = metin or ""
    sayac = {}
    islenen = ham_metin
    if maskele_acik:
        islenen, sayac = maskele(islenen, kisi_adlari=kisi_adlari)

    konusma = tutanak_oku(islenen)
    if not konusma:
        konusma, _ = konusma_oku_ayrintili(islenen)

    tum = tum_celiskileri_bul(konusma)
    kendi_ici = etiketle(tum["kendi_ici"])
    delil_ifade = tum["delil_ifade"]
    tanik_supheli = tum["tanik_supheli"]
    capraz = tum["capraz"]
    riskler = konusmayi_tara(konusma)
    cizelge = zaman_cizelgesi_olustur(konusma)

    ai_sonuc = None
    ai_hata = None
    if ai_acik and konusma:
        try:
            ai_sonuc = anlamsal_analiz(konusma)
        except Exception as e:
            ai_hata = str(e)

    return {
        "tarih": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "cumle_sayisi": len(konusma),
        "maske_sayac": sayac,
        "delil_ifade": delil_ifade,
        "tanik_supheli": tanik_supheli,
        "capraz": capraz,
        "kendi_ici": kendi_ici,
        "riskler": riskler,
        "zaman_cizelgesi": cizelge,
        "ai": ai_sonuc,
        "ai_hata": ai_hata,
        "uyari": UYARI_NOTU,
    }


def _esc(deger):
    return html.escape(str(deger or ""), quote=True)


def _kart_html(baslik, guc, konusmaci, a, b, gerekce, renk_sinif):
    a_etiket = f"#{a['sira']}" + (f" ({a['konusmaci']})" if a.get("konusmaci") else "")
    b_etiket = f"#{b['sira']}" + (f" ({b['konusmaci']})" if b.get("konusmaci") else "")
    guc_sinif = "guc-dusuk" if guc == "düşük" else ("guc-orta" if guc == "orta" else "guc-yuksek")
    return (
        f'<div class="kart {renk_sinif}">'
        f'<div class="kart-ust"><span class="rozet">{_esc(baslik)}</span>'
        f'<span class="konusmaci">{_esc(konusmaci)}</span>'
        f'<span class="guc {guc_sinif}">{_esc(guc.upper())}</span></div>'
        f'<div class="satir"><b>{_esc(a_etiket)}:</b> "{_esc(a["cumle"])}"</div>'
        f'<div class="satir"><b>{_esc(b_etiket)}:</b> "{_esc(b["cumle"])}"</div>'
        f'<div class="gerekce"><b>Gerekçe:</b> {_esc(gerekce)}</div>'
        f"</div>"
    )


def html_rapor_olustur(sonuc):
    """Tek başına açılabilir ve yazdırılabilir HTML çalışma raporu üretir."""
    bolumler = []

    def bolum_ekle(ad, liste, kart_baslik, renk):
        if not liste:
            return
        kartlar = []
        for c in liste:
            b_ad = (c.get("etiket") or kart_baslik).upper()
            kartlar.append(_kart_html(b_ad, c["guc"], c["konusmaci"], c["ifade_a"], c["ifade_b"], c["gerekce"], renk))
        bolumler.append(f"<h2>{_esc(ad)} ({len(liste)})</h2>" + "".join(kartlar))

    bolum_ekle("Delil ↔ İfade Çelişkileri", sonuc["delil_ifade"], "DELİL-İFADE ÇELİŞKİSİ", "kart-delil")
    bolum_ekle("Tanık ↔ Şüpheli Çelişkileri", sonuc["tanik_supheli"], "TANIK-ŞÜPHELİ ÇELİŞKİSİ", "kart-tanik")
    bolum_ekle("Çapraz İfade Farkları (Tanıklar Arası)", sonuc["capraz"], "ÇAPRAZ BEYAN FARKI", "kart-capraz")
    bolum_ekle("Kendi-İçi Tutarsızlıklar", sonuc["kendi_ici"], "OLASI TUTARSIZLIK", "kart-kendi")

    if sonuc["zaman_cizelgesi"]:
        satirlar = "".join(
            f"<tr><td>{_esc(z['zaman_metni'])}</td><td>#{z['sira']}</td>"
            f"<td>{_esc(z['konusmaci'])}</td><td>{_esc(z['cumle'])}</td></tr>"
            for z in sonuc["zaman_cizelgesi"]
        )
        bolumler.append(
            f"<h2>Zaman Çizelgesi ({len(sonuc['zaman_cizelgesi'])} kayıt)</h2>"
            f"<table><thead><tr><th>Zaman</th><th>Satır</th><th>Kaynak / Rol</th><th>İfade</th></tr></thead>"
            f"<tbody>{satirlar}</tbody></table>"
        )

    if sonuc["riskler"]:
        r_kart = "".join(
            f'<div class="kart kart-risk"><div class="kart-ust"><span class="rozet">RİSK ({_esc(r["seviye"])})</span>'
            f'<span class="konusmaci">#{r["sira"]} {_esc(r["konusmaci"])}</span></div>'
            f'<div class="satir">"{_esc(r["cumle"])}"</div>'
            f'<div class="gerekce">'
            + "; ".join(f'{_esc(ad)}: "{_esc(k)}"' for ad, k in r["kaliplar"])
            + "</div></div>"
            for r in sonuc["riskler"]
        )
        bolumler.append(f"<h2>Riskli Kalıplar ({len(sonuc['riskler'])})</h2>{r_kart}")

    if sonuc.get("ai") and sonuc["ai"].get("tutarsizliklar"):
        ai_kart = "".join(
            _kart_html(c["etiket"].upper(), c["guc"], c["konusmaci"], c["ifade_a"], c["ifade_b"], c["gerekce"], "kart-ai")
            for c in sonuc["ai"]["tutarsizliklar"]
        )
        bolumler.append(f"<h2>Yapay Zekâ Anlamsal Analizi ({_esc(sonuc['ai']['model'])})</h2>{ai_kart}")

    if not bolumler:
        bolumler.append("<p>Desteklenen kalıplarda çelişki veya riskli ifade bulunamadı.</p>")

    maske_ozet = ", ".join(f"{k}={v}" for k, v in sonuc["maske_sayac"].items()) or "Yok"
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Soruşturma Çelişki Analiz Raporu — {_esc(sonuc['tarih'])}</title>
<style>
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; max-width: 960px; margin: 24px auto; padding: 0 18px; color: #1e293b; line-height: 1.5; }}
  h1 {{ font-size: 22px; margin-bottom: 4px; color: #0f172a; }}
  h2 {{ font-size: 16px; margin-top: 24px; border-bottom: 2px solid #e2e8f0; padding-bottom: 6px; color: #0f172a; }}
  .meta {{ color: #475569; font-size: 13px; margin-bottom: 18px; }}
  .kart {{ border: 1px solid #cbd5e1; border-left: 5px solid #334155; border-radius: 6px; padding: 12px 14px; margin: 10px 0; background: #fff; }}
  .kart-delil {{ border-left-color: #dc2626; background: #fef2f2; }}
  .kart-tanik {{ border-left-color: #ea580c; background: #fff7ed; }}
  .kart-capraz {{ border-left-color: #7c3aed; background: #f5f3ff; }}
  .kart-kendi {{ border-left-color: #2563eb; background: #eff6ff; }}
  .kart-risk {{ border-left-color: #ca8a04; background: #fefce8; }}
  .kart-ai {{ border-left-color: #0d9488; background: #f0fdfa; }}
  .kart-ust {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 6px; font-size: 12px; }}
  .rozet {{ font-weight: 700; letter-spacing: .3px; }}
  .konusmaci {{ color: #334155; font-weight: 600; }}
  .guc {{ margin-left: auto; padding: 2px 8px; border-radius: 10px; font-weight: 700; font-size: 11px; }}
  .guc-yuksek {{ background: #fee2e2; color: #991b1b; }}
  .guc-orta {{ background: #fef3c7; color: #92400e; }}
  .guc-dusuk {{ background: #e2e8f0; color: #475569; }}
  .satir {{ font-size: 14px; margin: 3px 0; }}
  .gerekce {{ font-size: 13px; color: #334155; margin-top: 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 7px 9px; text-align: left; }}
  th {{ background: #f1f5f9; }}
  .uyari {{ margin-top: 28px; padding: 12px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; color: #475569; }}
</style>
</head>
<body>
  <h1>Soruşturma Çelişki ve Delil Analiz Raporu</h1>
  <div class="meta">Tarih: {_esc(sonuc['tarih'])} | İncelenen cümle: {sonuc['cumle_sayisi']} | Maskelenen veri: {_esc(maske_ozet)}</div>
  {"".join(bolumler)}
  <div class="uyari">{_esc(sonuc['uyari'])}</div>
</body>
</html>"""


ANA_SAYFA_HTML = f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Soruşturma Çelişki ve Delil Analizi (Yerel)</title>
<style>
  :root {{ --bg: #0f172a; --panel: #1e293b; --border: #334155; --text: #f1f5f9; --muted: #94a3b8; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: 'Segoe UI', system-ui, sans-serif; background: var(--bg); color: var(--text); }}
  header {{ background: #020617; border-bottom: 1px solid var(--border); padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }}
  header h1 {{ margin: 0; font-size: 18px; }}
  .durum-pil {{ font-size: 12px; padding: 4px 10px; border-radius: 999px; background: #064e3b; color: #6ee7b7; border: 1px solid #047857; }}
  main {{ max-width: 1120px; margin: 20px auto; padding: 0 18px 40px; }}
  .panel {{ background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 16px; margin-bottom: 18px; }}
  textarea {{ width: 100%; min-height: 210px; background: #0b1120; color: #e2e8f0; border: 1px solid var(--border); border-radius: 8px; padding: 12px; font-family: Consolas, monospace; font-size: 13.5px; line-height: 1.5; resize: vertical; }}
  .kontroller {{ display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 12px; }}
  button {{ cursor: pointer; border: none; border-radius: 7px; padding: 9px 16px; font-weight: 600; font-size: 13.5px; }}
  .btn-ana {{ background: #2563eb; color: #fff; }}
  .btn-ana:hover {{ background: #1d4ed8; }}
  .btn-ikincil {{ background: #334155; color: #f1f5f9; }}
  .btn-ikincil:hover {{ background: #475569; }}
  .btn-rapor {{ background: #0d9488; color: #fff; margin-left: auto; }}
  .btn-rapor:hover {{ background: #0f766e; }}
  label.secenek {{ display: inline-flex; align-items: center; gap: 6px; font-size: 13px; color: #cbd5e1; cursor: pointer; }}
  .dosya-btn {{ font-size: 13px; color: #93c5fd; cursor: pointer; padding: 7px 12px; border: 1px dashed #475569; border-radius: 7px; }}
  .ozet-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr)); gap: 10px; margin-bottom: 16px; }}
  .ozet-kutu {{ background: #0b1120; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; }}
  .ozet-sayi {{ font-size: 22px; font-weight: 700; }}
  .ozet-etiket {{ font-size: 11.5px; color: var(--muted); }}
  h2 {{ font-size: 15px; margin: 18px 0 8px; color: #e2e8f0; border-bottom: 1px solid var(--border); padding-bottom: 5px; }}
  .kart {{ background: #0b1120; border: 1px solid var(--border); border-left: 5px solid #64748b; border-radius: 8px; padding: 12px 14px; margin: 10px 0; }}
  .kart-delil {{ border-left-color: #ef4444; }}
  .kart-tanik {{ border-left-color: #f97316; }}
  .kart-capraz {{ border-left-color: #a855f7; }}
  .kart-kendi {{ border-left-color: #3b82f6; }}
  .kart-risk {{ border-left-color: #eab308; }}
  .kart-ai {{ border-left-color: #14b8a6; }}
  .kart-ust {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 6px; font-size: 12px; }}
  .rozet {{ font-weight: 700; color: #f8fafc; }}
  .konusmaci {{ color: #93c5fd; font-weight: 600; }}
  .guc {{ margin-left: auto; padding: 2px 8px; border-radius: 999px; font-weight: 700; font-size: 11px; }}
  .guc-yuksek {{ background: #7f1d1d; color: #fecaca; }}
  .guc-orta {{ background: #78350f; color: #fde68a; }}
  .guc-dusuk {{ background: #334155; color: #cbd5e1; }}
  .satir {{ font-size: 13.5px; margin: 4px 0; color: #e2e8f0; }}
  .gerekce {{ font-size: 13px; color: #94a3b8; margin-top: 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }}
  th, td {{ border: 1px solid var(--border); padding: 7px 9px; text-align: left; }}
  th {{ background: #0b1120; color: #94a3b8; }}
  .uyari {{ font-size: 12px; color: var(--muted); margin-top: 14px; padding: 10px; background: #0b1120; border-radius: 7px; border: 1px solid var(--border); }}
  .gizli {{ display: none; }}
</style>
</head>
<body>
<header>
  <h1>Soruşturma Çelişki ve Delil Analizi</h1>
  <span class="durum-pil">Çevrimdışı Yerel Mod (127.0.0.1)</span>
</header>
<main>
  <div class="panel">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; flex-wrap:wrap; gap:8px;">
      <span style="font-size:13px; color:#cbd5e1;">Delil, Görgü Tanığı ve Şüpheli ifadelerini yapıştırın veya birden fazla <code>.txt</code> / <code>.docx</code> tutanak dosyası seçin:</span>
      <label class="dosya-btn">
        + Tutanak / Delil Dosyası Yükle (.txt, .docx)
        <input id="dosyaSec" type="file" accept=".txt,.docx" multiple style="display:none">
      </label>
    </div>
    <textarea id="metin" placeholder="Kamera Kaydı: ...&#10;Görgü Tanığı: ...&#10;Şüpheli: ..."></textarea>
    <div class="kontroller">
      <button class="btn-ana" id="btnAnaliz">Analiz Et</button>
      <button class="btn-ikincil" id="btnOrnek">Örnek Soruşturma Yükle</button>
      <button class="btn-ikincil" id="btnTemizle">Temizle</button>
      <label class="secenek"><input type="checkbox" id="chkMaskele" checked> Kişisel Veri Maskele (Plaka, Adres, TCKN, IBAN)</label>
      <label class="secenek" title="Gerçek soruşturma dosyalarında kapalı tutun"><input type="checkbox" id="chkAi"> İsteğe Bağlı Yapay Zekâ (Yalnız kurgusal test)</label>
      <button class="btn-rapor gizli" id="btnRapor">HTML Rapor İndir</button>
    </div>
  </div>
  <div id="sonucAlani" class="panel gizli"></div>
</main>
<script>
const ORNEK = {json.dumps(ORNEK_METIN, ensure_ascii=False)};
let sonSonuc = null;

function esc(s) {{
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}}

document.getElementById('btnOrnek').onclick = () => {{
  document.getElementById('metin').value = ORNEK;
}};

document.getElementById('btnTemizle').onclick = () => {{
  document.getElementById('metin').value = '';
  document.getElementById('sonucAlani').classList.add('gizli');
  document.getElementById('btnRapor').classList.add('gizli');
  sonSonuc = null;
}};

document.getElementById('dosyaSec').onchange = async (e) => {{
  const dosyalar = Array.from(e.target.files || []);
  if (!dosyalar.length) return;
  const parcalar = [];
  for (const d of dosyalar) {{
    let icerik = '';
    if (d.name.toLowerCase().endsWith('.docx')) {{
      const buf = await d.arrayBuffer();
      const bytes = new Uint8Array(buf);
      let bin = '';
      for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
      const r = await fetch('/api/dosya_oku', {{
        method: 'POST',
        headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify({{ad: d.name, b64: btoa(bin)}}),
      }});
      const j = await r.json();
      if (j.hata) {{ alert(d.name + ': ' + j.hata); continue; }}
      icerik = j.metin || '';
    }} else {{
      icerik = await d.text();
    }}
    parcalar.push('# Dosya: ' + d.name + '\\n' + icerik.trim());
  }}
  const alan = document.getElementById('metin');
  alan.value = (alan.value.trim() ? alan.value.trim() + '\\n\\n' : '') + parcalar.join('\\n\\n');
  e.target.value = '';
}};

function kartHtml(baslik, guc, konusmaci, a, b, gerekce, sinif) {{
  const gSinif = guc === 'düşük' ? 'guc-dusuk' : (guc === 'orta' ? 'guc-orta' : 'guc-yuksek');
  const aEt = '#' + a.sira + (a.konusmaci ? ' (' + a.konusmaci + ')' : '');
  const bEt = '#' + b.sira + (b.konusmaci ? ' (' + b.konusmaci + ')' : '');
  return `<div class="kart ${{sinif}}">
    <div class="kart-ust"><span class="rozet">${{esc(baslik)}}</span><span class="konusmaci">${{esc(konusmaci)}}</span><span class="guc ${{gSinif}}">${{esc(guc.toUpperCase())}}</span></div>
    <div class="satir"><b>${{esc(aEt)}}:</b> "${{esc(a.cumle)}}"</div>
    <div class="satir"><b>${{esc(bEt)}}:</b> "${{esc(b.cumle)}}"</div>
    <div class="gerekce"><b>Gerekçe:</b> ${{esc(gerekce)}}</div>
  </div>`;
}}

function renderSonuc(s) {{
  const alan = document.getElementById('sonucAlani');
  const maskeMetin = Object.entries(s.maske_sayac || {{}}).map(([k,v]) => `${{k}}=${{v}}`).join(', ') || 'Yok';
  let out = `<div class="ozet-grid">
    <div class="ozet-kutu"><div class="ozet-sayi">${{s.cumle_sayisi}}</div><div class="ozet-etiket">İncelenen Cümle</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#f87171">${{s.delil_ifade.length}}</div><div class="ozet-etiket">Delil ↔ İfade</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#fb923c">${{s.tanik_supheli.length}}</div><div class="ozet-etiket">Tanık ↔ Şüpheli</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#c084fc">${{s.capraz.length}}</div><div class="ozet-etiket">Çapraz (Tanıklar)</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#60a5fa">${{s.kendi_ici.length}}</div><div class="ozet-etiket">Kendi-İçi</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#facc15">${{s.riskler.length}}</div><div class="ozet-etiket">Riskli Kalıp</div></div>
  </div>
  <div style="font-size:12.5px; color:#94a3b8; margin-bottom:10px;">Maskelenen kişisel veri: <b>${{esc(maskeMetin)}}</b></div>`;

  const bolumler = [
    ['Delil ↔ İfade Çelişkileri', s.delil_ifade, 'DELİL-İFADE ÇELİŞKİSİ', 'kart-delil'],
    ['Tanık ↔ Şüpheli Çelişkileri', s.tanik_supheli, 'TANIK-ŞÜPHELİ ÇELİŞKİSİ', 'kart-tanik'],
    ['Çapraz İfade Farkları (Tanıklar Arası)', s.capraz, 'ÇAPRAZ BEYAN FARKI', 'kart-capraz'],
    ['Kendi-İçi Tutarsızlıklar', s.kendi_ici, 'OLASI TUTARSIZLIK', 'kart-kendi'],
  ];
  let toplam = 0;
  for (const [ad, liste, baslik, sinif] of bolumler) {{
    if (!liste.length) continue;
    toplam += liste.length;
    out += `<h2>${{ad}} (${{liste.length}})</h2>` + liste.map(c => kartHtml((c.etiket || baslik).toUpperCase(), c.guc, c.konusmaci, c.ifade_a, c.ifade_b, c.gerekce, sinif)).join('');
  }}

  if (s.zaman_cizelgesi.length) {{
    out += `<h2>Zaman Çizelgesi (${{s.zaman_cizelgesi.length}} kayıt)</h2><table><thead><tr><th>Zaman</th><th>Satır</th><th>Kaynak / Rol</th><th>İfade</th></tr></thead><tbody>`
      + s.zaman_cizelgesi.map(z => `<tr><td><b>${{esc(z.zaman_metni)}}</b></td><td>#${{z.sira}}</td><td>${{esc(z.konusmaci)}}</td><td>${{esc(z.cumle)}}</td></tr>`).join('')
      + `</tbody></table>`;
  }}

  if (s.riskler.length) {{
    out += `<h2>Riskli Kalıplar (${{s.riskler.length}})</h2>` + s.riskler.map(r => `<div class="kart kart-risk">
      <div class="kart-ust"><span class="rozet">RİSK (${{esc(r.seviye)}})</span><span class="konusmaci">#${{r.sira}} ${{esc(r.konusmaci)}}</span></div>
      <div class="satir">"${{esc(r.cumle)}}"</div>
      <div class="gerekce">${{r.kaliplar.map(([a,k]) => `${{esc(a)}}: "${{esc(k)}}"`).join(' ; ')}}</div>
    </div>`).join('');
  }}

  if (s.ai_hata) {{
    out += `<h2>Yapay Zekâ Katmanı</h2><div class="kart kart-risk">${{esc(s.ai_hata)}}</div>`;
  }} else if (s.ai) {{
    const at = s.ai.tutarsizliklar || [];
    out += `<h2>Yapay Zekâ Anlamsal Analizi (${{esc(s.ai.model)}} — ${{at.length}} bulgu)</h2>`
      + (at.length ? at.map(c => kartHtml(c.etiket.toUpperCase(), c.guc, c.konusmaci, c.ifade_a, c.ifade_b, c.gerekce, 'kart-ai')).join('')
                   : '<div style="font-size:13px; color:#94a3b8;">Ek anlamsal tutarsızlık bulunamadı.</div>');
  }}

  if (!toplam && !s.riskler.length && !(s.ai && (s.ai.tutarsizliklar || []).length)) {{
    out += '<div style="margin:12px 0; color:#94a3b8;">Desteklenen kalıplarda çelişki bulunamadı.</div>';
  }}
  out += `<div class="uyari">${{esc(s.uyari)}}</div>`;
  alan.innerHTML = out;
  alan.classList.remove('gizli');
  document.getElementById('btnRapor').classList.remove('gizli');
}}

document.getElementById('btnAnaliz').onclick = async () => {{
  const metin = document.getElementById('metin').value;
  if (!metin.trim()) return;
  const btn = document.getElementById('btnAnaliz');
  btn.disabled = true; btn.textContent = 'Analiz ediliyor...';
  try {{
    const r = await fetch('/api/analiz', {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{
        metin,
        maskele: document.getElementById('chkMaskele').checked,
        ai: document.getElementById('chkAi').checked,
      }}),
    }});
    sonSonuc = await r.json();
    renderSonuc(sonSonuc);
  }} finally {{
    btn.disabled = false; btn.textContent = 'Analiz Et';
  }}
}};

document.getElementById('btnRapor').onclick = async () => {{
  const metin = document.getElementById('metin').value;
  const r = await fetch('/api/rapor', {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{
      metin,
      maskele: document.getElementById('chkMaskele').checked,
      ai: document.getElementById('chkAi').checked,
    }}),
  }});
  const blob = await r.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = 'sorusturma_raporu.html';
  a.click();
  URL.revokeObjectURL(url);
}};
</script>
</body>
</html>"""


class ArayuzIsleyici(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return  # terminalde gereksiz istek gürültüsü yapma

    def _json_oku(self):
        uzunluk = int(self.headers.get("Content-Length", "0"))
        ham = self.rfile.read(uzunluk).decode("utf-8") if uzunluk else "{}"
        return json.loads(ham)

    def _gonder(self, kod, icerik_turu, veri_bytes, ek_basliklar=None):
        self.send_response(kod)
        self.send_header("Content-Type", icerik_turu)
        self.send_header("Content-Length", str(len(veri_bytes)))
        for k, v in (ek_basliklar or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(veri_bytes)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._gonder(200, "text/html; charset=utf-8", ANA_SAYFA_HTML.encode("utf-8"))
        else:
            self._gonder(404, "text/plain; charset=utf-8", b"Bulunamadi")

    def do_POST(self):
        if self.path == "/api/dosya_oku":
            try:
                istek = self._json_oku()
                ham = base64.b64decode(istek.get("b64", ""))
                metin = docx_metin_oku(ham)
                self._gonder(200, "application/json; charset=utf-8", json.dumps({"metin": metin}, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self._gonder(400, "application/json; charset=utf-8", json.dumps({"hata": str(e)}, ensure_ascii=False).encode("utf-8"))
            return
        if self.path not in ("/api/analiz", "/api/rapor"):
            self._gonder(404, "text/plain; charset=utf-8", b"Bulunamadi")
            return
        try:
            istek = self._json_oku()
            sonuc = analiz_et(
                istek.get("metin", ""),
                maskele_acik=bool(istek.get("maskele", True)),
                ai_acik=bool(istek.get("ai", False)),
                kisi_adlari=istek.get("kisi_adlari"),
            )
        except Exception as e:
            self._gonder(400, "application/json; charset=utf-8", json.dumps({"hata": str(e)}, ensure_ascii=False).encode("utf-8"))
            return

        if self.path == "/api/analiz":
            self._gonder(200, "application/json; charset=utf-8", json.dumps(sonuc, ensure_ascii=False).encode("utf-8"))
        else:
            rapor = html_rapor_olustur(sonuc).encode("utf-8")
            self._gonder(
                200,
                "text/html; charset=utf-8",
                rapor,
                {"Content-Disposition": 'attachment; filename="sorusturma_raporu.html"'},
            )


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    port = 8765
    tarayici_ac = "--no-browser" not in argv
    if "--port" in argv:
        idx = argv.index("--port")
        if idx + 1 < len(argv):
            port = int(argv[idx + 1])

    sunucu = HTTPServer(("127.0.0.1", port), ArayuzIsleyici)
    url = f"http://127.0.0.1:{port}"
    print(f"Yerel soruşturma arayüzü çalışıyor: {url}")
    print("Kapatmak için Ctrl+C tuşlarına basın.")
    if tarayici_ac:
        webbrowser.open(url)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        print("\nArayüz kapatıldı.")
    finally:
        sunucu.server_close()


if __name__ == "__main__":
    main()
