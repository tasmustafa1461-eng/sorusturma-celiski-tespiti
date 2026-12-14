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
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from anlamsal import anlamsal_analiz
from celiski import tum_celiskileri_bul, zaman_cizelgesi_olustur
from duzeltme import etiketle
from maskeleme import maskele
from on_isleme import docx_metin_oku, konusma_oku_ayrintili, tutanak_oku, udf_metin_oku
from risk import konusmayi_tara
from sorusturma_ek import (
    bulgulari_zenginlestir,
    ifade_fark_analizi,
    varlik_iliski_ozeti,
    zamir_coz,
    zaman_bosluklari_bul,
)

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

_DURUM_ETIKET = {
    "onemli": ("ÖNEMLİ", "durum-onemli"),
    "incelendi": ("İNCELENDİ", "durum-incelendi"),
    "degil": ("ÇELİŞKİ DEĞİL", "durum-degil"),
}


def _orijinal_cumleleri_geri_koy(tum_bulgular, orijinal_harita):
    """Zamir çözümleme sonrası kartlarda her zaman kullanıcının orijinal cümlesi görünsün."""
    for kat in ("delil_ifade", "tanik_supheli", "capraz", "kendi_ici"):
        for c in tum_bulgular.get(kat, []):
            for alan in ("ifade_a", "ifade_b"):
                sira = c.get(alan, {}).get("sira")
                if sira in orijinal_harita:
                    c[alan]["cumle"] = orijinal_harita[sira]


def analiz_et(
    metin,
    maskele_acik=True,
    ai_acik=False,
    kisi_adlari=None,
    onceki_bulgu_idleri=None,
    notlar=None,
):
    """Metni analiz edip arayüz ve HTML rapor için yapılandırılmış sözlük döndürür."""
    ham_metin = metin or ""
    sayac = {}
    islenen = ham_metin
    if maskele_acik:
        islenen, sayac = maskele(islenen, kisi_adlari=kisi_adlari)

    konusma = tutanak_oku(islenen)
    if not konusma:
        konusma, _ = konusma_oku_ayrintili(islenen)

    orijinal_harita = {s["sira"]: s["cumle"] for s in konusma}
    konusma_analiz, zamir_cozumleri = zamir_coz(konusma)

    tum = tum_celiskileri_bul(konusma_analiz)
    tum["kendi_ici"] = etiketle(tum["kendi_ici"])
    _orijinal_cumleleri_geri_koy(tum, orijinal_harita)

    yeni_bulgu_sayisi = bulgulari_zenginlestir(tum, onceki_id_kumesi=onceki_bulgu_idleri)

    riskler = konusmayi_tara(konusma)
    cizelge = zaman_cizelgesi_olustur(konusma)
    bosluklar = zaman_bosluklari_bul(cizelge)
    ifade_farklari = ifade_fark_analizi(konusma)
    varlik_ozeti = varlik_iliski_ozeti(konusma)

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
        "cumleler": [
            {"sira": s["sira"], "konusmaci": s["konusmaci"], "cumle": s["cumle"]}
            for s in konusma
        ],
        "maske_sayac": sayac,
        "delil_ifade": tum["delil_ifade"],
        "tanik_supheli": tum["tanik_supheli"],
        "capraz": tum["capraz"],
        "kendi_ici": tum["kendi_ici"],
        "yeni_bulgu_sayisi": yeni_bulgu_sayisi,
        "riskler": riskler,
        "zaman_cizelgesi": cizelge,
        "zaman_bosluklari": bosluklar,
        "ifade_farklari": ifade_farklari,
        "varlik_ozeti": varlik_ozeti,
        "zamir_cozumleri": zamir_cozumleri,
        "notlar": notlar or {},
        "ai": ai_sonuc,
        "ai_hata": ai_hata,
        "uyari": UYARI_NOTU,
    }


def _esc(deger):
    return html.escape(str(deger or ""), quote=True)


def _kart_html(baslik, guc, konusmaci, a, b, gerekce, renk_sinif, sorular=None, not_kayit=None):
    a_etiket = f"#{a['sira']}" + (f" ({a['konusmaci']})" if a.get("konusmaci") else "")
    b_etiket = f"#{b['sira']}" + (f" ({b['konusmaci']})" if b.get("konusmaci") else "")
    guc_sinif = "guc-dusuk" if guc == "düşük" else ("guc-orta" if guc == "orta" else "guc-yuksek")

    durum_html = ""
    not_html = ""
    if not_kayit:
        d_kod = not_kayit.get("durum", "")
        if d_kod in _DURUM_ETIKET:
            d_ad, d_sinif = _DURUM_ETIKET[d_kod]
            durum_html = f'<span class="durum-rozet {d_sinif}">{_esc(d_ad)}</span>'
        if not_kayit.get("not"):
            not_html = f'<div class="inceleme-not"><b>Soruşturmacı Notu:</b> {_esc(not_kayit["not"])}</div>'

    soru_html = ""
    if sorular:
        maddeler = "".join(f"<li>{_esc(s)}</li>" for s in sorular)
        soru_html = f'<div class="soru-kutu"><b>Doğrulama / Takip Sorusu Önerisi:</b><ul>{maddeler}</ul></div>'

    return (
        f'<div class="kart {renk_sinif}">'
        f'<div class="kart-ust"><span class="rozet">{_esc(baslik)}</span>'
        f'<span class="konusmaci">{_esc(konusmaci)}</span>'
        f'{durum_html}'
        f'<span class="guc {guc_sinif}">{_esc(guc.upper())}</span></div>'
        f'<div class="satir"><b>{_esc(a_etiket)}:</b> "{_esc(a["cumle"])}"</div>'
        f'<div class="satir"><b>{_esc(b_etiket)}:</b> "{_esc(b["cumle"])}"</div>'
        f'<div class="gerekce"><b>Gerekçe:</b> {_esc(gerekce)}</div>'
        f'{soru_html}{not_html}'
        f"</div>"
    )


def html_rapor_olustur(sonuc, notlar=None):
    """Tek başına açılabilir ve yazdırılabilir HTML çalışma raporu üretir."""
    not_harita = notlar if notlar is not None else sonuc.get("notlar") or {}
    bolumler = []

    def bolum_ekle(ad, liste, kart_baslik, renk):
        if not liste:
            return
        kartlar = []
        for c in liste:
            b_ad = (c.get("etiket") or kart_baslik).upper()
            n_kayit = not_harita.get(c.get("kart_id", ""))
            kartlar.append(
                _kart_html(
                    b_ad,
                    c["guc"],
                    c["konusmaci"],
                    c["ifade_a"],
                    c["ifade_b"],
                    c["gerekce"],
                    renk,
                    sorular=c.get("takip_sorulari"),
                    not_kayit=n_kayit,
                )
            )
        bolumler.append(f"<h2>{_esc(ad)} ({len(liste)})</h2>" + "".join(kartlar))

    bolum_ekle("Delil ↔ İfade Çelişkileri", sonuc["delil_ifade"], "DELİL-İFADE ÇELİŞKİSİ", "kart-delil")
    bolum_ekle("Tanık ↔ Şüpheli Çelişkileri", sonuc["tanik_supheli"], "TANIK-ŞÜPHELİ ÇELİŞKİSİ", "kart-tanik")
    bolum_ekle("Çapraz İfade Farkları (Tanıklar Arası)", sonuc["capraz"], "ÇAPRAZ BEYAN FARKI", "kart-capraz")
    bolum_ekle("Kendi-İçi Tutarsızlıklar", sonuc["kendi_ici"], "OLASI TUTARSIZLIK", "kart-kendi")

    if sonuc.get("ifade_farklari"):
        fark_kartlar = []
        for f in sonuc["ifade_farklari"]:
            satirlar = []
            for d in f["degisen"]:
                satirlar.append(f'<li><b>Değişen ({_esc(d["alan"])}):</b> "{_esc(d["once"])}" → "{_esc(d["sonra"])}"</li>')
            for e in f["eklenen"]:
                satirlar.append(f'<li><b>Sonradan Eklenen ({_esc(e["alan"])}):</b> {_esc(e["deger"])}</li>')
            for c in f["cikarilan"]:
                satirlar.append(f'<li><b>İlk İfadeden Çıkarılan ({_esc(c["alan"])}):</b> {_esc(c["deger"])}</li>')
            fark_kartlar.append(
                f'<div class="kart kart-capraz"><div class="kart-ust"><span class="rozet">İFADE FARKI</span>'
                f'<span class="konusmaci">{_esc(f["konusmaci"])}: {_esc(f["ilk_surum"])} → {_esc(f["sonraki_surum"])}</span></div>'
                f'<ul>{"".join(satirlar)}</ul></div>'
            )
        bolumler.append(f"<h2>Ön İfade ↔ Ek İfade Karşılaştırması ({len(sonuc['ifade_farklari'])})</h2>" + "".join(fark_kartlar))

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

    if sonuc.get("zaman_bosluklari"):
        b_satir = "".join(
            f"<tr><td><b>{_esc(b['baslangic'])} – {_esc(b['bitis'])}</b></td>"
            f"<td>{_esc(b['sure_metni'])}</td><td>{_esc(b['onceki_kayit'])} → {_esc(b['sonraki_kayit'])}</td></tr>"
            for b in sonuc["zaman_bosluklari"]
        )
        bolumler.append(
            f"<h2>Zaman Boşlukları / Açıklanmamış Aralıklar ({len(sonuc['zaman_bosluklari'])})</h2>"
            f"<table><thead><tr><th>Aralık</th><th>Süre</th><th>Komşu Kayıtlar</th></tr></thead>"
            f"<tbody>{b_satir}</tbody></table>"
        )

    varlik = sonuc.get("varlik_ozeti") or {}
    if varlik.get("kaynaklar"):
        v_satir = "".join(
            f"<tr><td><b>{_esc(k['konusmaci'])}</b></td>"
            f"<td>{_esc(', '.join(k['mekanlar']) or '—')}</td>"
            f"<td>{_esc(', '.join(k['plakalar']) or '—')}</td>"
            f"<td>{_esc(', '.join(k['kisiler']) or '—')}</td>"
            f"<td>{_esc(', '.join(k['saatler']) or '—')}</td></tr>"
            for k in varlik["kaynaklar"]
        )
        ortak_html = ""
        if varlik.get("ortak_baglar"):
            o_m = "".join(
                f"<li><b>{_esc(o['tur'])} ({_esc(o['deger'])}):</b> {_esc(', '.join(o['kaynaklar']))}</li>"
                for o in varlik["ortak_baglar"]
            )
            ortak_html = f'<div class="soru-kutu"><b>Birden Fazla Kaynakta Ortak Geçen Varlıklar:</b><ul>{o_m}</ul></div>'
        bolumler.append(
            f"<h2>Kişi / Plaka / Mekân İlişki Özeti</h2>"
            f"<table><thead><tr><th>Kaynak</th><th>Mekânlar</th><th>Plakalar</th><th>Kişiler</th><th>Saatler</th></tr></thead>"
            f"<tbody>{v_satir}</tbody></table>{ortak_html}"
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
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; max-width: 980px; margin: 24px auto; padding: 0 18px; color: #1e293b; line-height: 1.5; }}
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
  .durum-rozet {{ padding: 2px 8px; border-radius: 10px; font-weight: 700; font-size: 11px; }}
  .durum-onemli {{ background: #fee2e2; color: #991b1b; }}
  .durum-incelendi {{ background: #dcfce7; color: #166534; }}
  .durum-degil {{ background: #e2e8f0; color: #475569; }}
  .satir {{ font-size: 14px; margin: 3px 0; }}
  .gerekce {{ font-size: 13px; color: #334155; margin-top: 6px; }}
  .soru-kutu {{ font-size: 12.5px; color: #1e293b; margin-top: 8px; padding: 8px 10px; background: rgba(15,23,42,.04); border-radius: 5px; }}
  .soru-kutu ul {{ margin: 4px 0 0 18px; padding: 0; }}
  .inceleme-not {{ font-size: 12.5px; color: #0f172a; margin-top: 6px; padding: 6px 10px; background: #fef9c3; border-radius: 5px; }}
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
  .ust-sag {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
  .durum-pil {{ font-size: 12px; padding: 4px 10px; border-radius: 999px; background: #064e3b; color: #6ee7b7; border: 1px solid #047857; }}
  main {{ max-width: 1160px; margin: 20px auto; padding: 0 18px 40px; }}
  .panel {{ background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 16px; margin-bottom: 18px; }}
  .vaka-bar {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 10px; }}
  .vaka-input {{ background: #0b1120; color: #e2e8f0; border: 1px solid var(--border); border-radius: 7px; padding: 7px 10px; font-size: 13px; min-width: 220px; }}
  textarea {{ width: 100%; min-height: 210px; background: #0b1120; color: #e2e8f0; border: 1px solid var(--border); border-radius: 8px; padding: 12px; font-family: Consolas, monospace; font-size: 13.5px; line-height: 1.5; resize: vertical; }}
  .kontroller {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-top: 12px; }}
  button {{ cursor: pointer; border: none; border-radius: 7px; padding: 8px 14px; font-weight: 600; font-size: 13px; }}
  .btn-ana {{ background: #2563eb; color: #fff; }}
  .btn-ana:hover {{ background: #1d4ed8; }}
  .btn-ikincil {{ background: #334155; color: #f1f5f9; }}
  .btn-ikincil:hover {{ background: #475569; }}
  .btn-rapor {{ background: #0d9488; color: #fff; margin-left: auto; }}
  .btn-rapor:hover {{ background: #0f766e; }}
  .btn-kucuk {{ padding: 4px 9px; font-size: 11.5px; border-radius: 5px; background: #1e293b; color: #cbd5e1; border: 1px solid #475569; }}
  .btn-kucuk:hover {{ background: #334155; }}
  .btn-kucuk.aktif-onemli {{ background: #7f1d1d; color: #fecaca; border-color: #ef4444; }}
  .btn-kucuk.aktif-incelendi {{ background: #14532d; color: #bbf7d0; border-color: #22c55e; }}
  .btn-kucuk.aktif-degil {{ background: #475569; color: #f8fafc; border-color: #94a3b8; }}
  label.secenek {{ display: inline-flex; align-items: center; gap: 6px; font-size: 13px; color: #cbd5e1; cursor: pointer; }}
  .dosya-btn {{ font-size: 12.5px; color: #93c5fd; cursor: pointer; padding: 6px 11px; border: 1px dashed #475569; border-radius: 7px; display: inline-flex; align-items: center; }}
  .dosya-btn:hover {{ border-color: #93c5fd; }}
  .ozet-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(125px, 1fr)); gap: 10px; margin-bottom: 14px; }}
  .ozet-kutu {{ background: #0b1120; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; }}
  .ozet-sayi {{ font-size: 22px; font-weight: 700; }}
  .ozet-etiket {{ font-size: 11.5px; color: var(--muted); }}
  .filtre-bar {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; padding: 10px 12px; background: #0b1120; border: 1px solid var(--border); border-radius: 8px; margin-bottom: 14px; font-size: 12.5px; }}
  .filtre-bar select {{ background: #1e293b; color: #f1f5f9; border: 1px solid #475569; border-radius: 6px; padding: 5px 8px; font-size: 12.5px; }}
  h2 {{ font-size: 15px; margin: 18px 0 8px; color: #e2e8f0; border-bottom: 1px solid var(--border); padding-bottom: 5px; }}
  .kart {{ background: #0b1120; border: 1px solid var(--border); border-left: 5px solid #64748b; border-radius: 8px; padding: 12px 14px; margin: 10px 0; }}
  .kart.soluk {{ opacity: 0.55; }}
  .kart-delil {{ border-left-color: #ef4444; }}
  .kart-tanik {{ border-left-color: #f97316; }}
  .kart-capraz {{ border-left-color: #a855f7; }}
  .kart-kendi {{ border-left-color: #3b82f6; }}
  .kart-risk {{ border-left-color: #eab308; }}
  .kart-ai {{ border-left-color: #14b8a6; }}
  .kart-ust {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 6px; font-size: 12px; }}
  .rozet {{ font-weight: 700; color: #f8fafc; }}
  .yeni-rozet {{ background: #059669; color: #ecfdf5; padding: 2px 7px; border-radius: 999px; font-weight: 700; font-size: 10.5px; }}
  .konusmaci {{ color: #93c5fd; font-weight: 600; }}
  .guc {{ margin-left: auto; padding: 2px 8px; border-radius: 999px; font-weight: 700; font-size: 11px; }}
  .guc-yuksek {{ background: #7f1d1d; color: #fecaca; }}
  .guc-orta {{ background: #78350f; color: #fde68a; }}
  .guc-dusuk {{ background: #334155; color: #cbd5e1; }}
  .satir {{ font-size: 13.5px; margin: 4px 0; color: #e2e8f0; }}
  .gerekce {{ font-size: 13px; color: #94a3b8; margin-top: 6px; }}
  .soru-kutu {{ font-size: 12.5px; color: #cbd5e1; margin-top: 8px; padding: 8px 10px; background: #131c31; border: 1px solid #26344d; border-radius: 6px; }}
  .soru-kutu ul {{ margin: 4px 0 0 18px; padding: 0; }}
  .kart-alt {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 10px; padding-top: 8px; border-top: 1px solid #1e293b; }}
  .not-input {{ flex: 1; min-width: 200px; background: #131c31; color: #f1f5f9; border: 1px solid #334155; border-radius: 6px; padding: 5px 8px; font-size: 12.5px; }}
  .kaynak-panel {{ max-height: 260px; overflow-y: auto; background: #0b1120; border: 1px solid var(--border); border-radius: 8px; padding: 10px; font-size: 13px; }}
  .kaynak-satir {{ padding: 4px 8px; border-radius: 5px; margin: 2px 0; transition: background 0.2s; }}
  .kaynak-satir.vurgulu {{ background: #1e3a8a; border-left: 4px solid #60a5fa; color: #fff; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }}
  th, td {{ border: 1px solid var(--border); padding: 7px 9px; text-align: left; }}
  th {{ background: #0b1120; color: #94a3b8; }}
  .bosluk-uyari {{ color: #fbbf24; font-weight: 600; }}
  .uyari {{ font-size: 12px; color: var(--muted); margin-top: 14px; padding: 10px; background: #0b1120; border-radius: 7px; border: 1px solid var(--border); }}
  .gizli {{ display: none; }}
</style>
</head>
<body>
<header>
  <h1>Soruşturma Çelişki ve Delil Analizi <span style="font-size:12px; color:#94a3b8; font-weight:400;">v1.3</span></h1>
  <div class="ust-sag">
    <span class="durum-pil">Çevrimdışı Yerel Mod (127.0.0.1)</span>
  </div>
</header>
<main>
  <div class="panel">
    <div class="vaka-bar">
      <input id="vakaAdi" class="vaka-input" type="text" placeholder="Vaka adı (isteğe bağlı, örn. 2026-142)">
      <label class="dosya-btn">
        + Tutanak / Delil Yükle (.txt, .docx, .udf)
        <input id="dosyaSec" type="file" accept=".txt,.docx,.udf" multiple style="display:none">
      </label>
      <button class="btn-ikincil" id="btnVakaKaydet" title="Metin, notlar ve mevcut bulguları yerel .json dosyasına kaydet">Vaka Kaydet (.json)</button>
      <label class="dosya-btn" title="Önceden kaydedilmiş vaka .json dosyasını yükle; sonradan yeni tutanak eklerseniz yeni bulgular YENİ etiketiyle ayrılır">
        Vaka Yükle (.json)
        <input id="vakaYukle" type="file" accept=".json" style="display:none">
      </label>
    </div>
    <textarea id="metin" placeholder="# Tarih: 2026-12-13&#10;Kamera Kaydı: ...&#10;Görgü Tanığı: ...&#10;Şüpheli: ..."></textarea>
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
let vakaNotlar = {{}};          // kart_id -> {{ durum: 'onemli'|'incelendi'|'degil'|'', not: '' }}
let oncekiBulguIdleri = [];     // yüklenen vaka dosyasından gelen önceki bulgular (YENİ etiketi için)
let aktifFiltre = {{ kisi: '', guc: '', durum: '' }};

function esc(s) {{
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}}

function tumBulguIdleri(s) {{
  if (!s) return [];
  const idler = [];
  for (const kat of ['delil_ifade', 'tanik_supheli', 'capraz', 'kendi_ici']) {{
    for (const c of (s[kat] || [])) {{
      if (c.kart_id) idler.push(c.kart_id);
    }}
  }}
  return idler;
}}

document.getElementById('btnOrnek').onclick = () => {{
  document.getElementById('metin').value = ORNEK;
}};

document.getElementById('btnTemizle').onclick = () => {{
  document.getElementById('metin').value = '';
  document.getElementById('vakaAdi').value = '';
  document.getElementById('sonucAlani').classList.add('gizli');
  document.getElementById('btnRapor').classList.add('gizli');
  sonSonuc = null;
  vakaNotlar = {{}};
  oncekiBulguIdleri = [];
  aktifFiltre = {{ kisi: '', guc: '', durum: '' }};
}};

document.getElementById('dosyaSec').onchange = async (e) => {{
  const dosyalar = Array.from(e.target.files || []);
  if (!dosyalar.length) return;
  const parcalar = [];
  for (const d of dosyalar) {{
    let icerik = '';
    const alt = d.name.toLowerCase();
    if (alt.endsWith('.docx') || alt.endsWith('.udf')) {{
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

document.getElementById('btnVakaKaydet').onclick = () => {{
  const vakaAdi = document.getElementById('vakaAdi').value.trim() || 'sorusturma_vakasi';
  const paket = {{
    surum: '1.3',
    vaka_adi: vakaAdi,
    kayit_tarihi: new Date().toISOString(),
    metin: document.getElementById('metin').value,
    maskele: document.getElementById('chkMaskele').checked,
    ai: document.getElementById('chkAi').checked,
    notlar: vakaNotlar,
    onceki_bulgu_idleri: sonSonuc ? tumBulguIdleri(sonSonuc) : oncekiBulguIdleri,
  }};
  const blob = new Blob([JSON.stringify(paket, null, 2)], {{type: 'application/json;charset=utf-8'}});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  const guvenliAd = vakaAdi.replace(/[^a-zA-Z0-9çğıöşüÇĞİÖŞÜ_-]/g, '_');
  a.href = url; a.download = guvenliAd + '.json';
  a.click();
  URL.revokeObjectURL(url);
}};

document.getElementById('vakaYukle').onchange = async (e) => {{
  const d = (e.target.files || [])[0];
  if (!d) return;
  try {{
    const paket = JSON.parse(await d.text());
    document.getElementById('vakaAdi').value = paket.vaka_adi || '';
    document.getElementById('metin').value = paket.metin || '';
    if (typeof paket.maskele === 'boolean') document.getElementById('chkMaskele').checked = paket.maskele;
    if (typeof paket.ai === 'boolean') document.getElementById('chkAi').checked = paket.ai;
    vakaNotlar = paket.notlar || {{}};
    oncekiBulguIdleri = Array.isArray(paket.onceki_bulgu_idleri) ? paket.onceki_bulgu_idleri : [];
    e.target.value = '';
    if (document.getElementById('metin').value.trim()) {{
      document.getElementById('btnAnaliz').click();
    }}
  }} catch (err) {{
    alert('Vaka dosyası okunamadı: ' + err.message);
  }}
}};

function metindeVurgula(siraA, siraB) {{
  const panel = document.getElementById('kaynakMetinPanel');
  if (!panel) return;
  panel.classList.remove('gizli');
  panel.querySelectorAll('.kaynak-satir').forEach(el => el.classList.remove('vurgulu'));
  const elA = document.getElementById('ks-' + siraA);
  const elB = document.getElementById('ks-' + siraB);
  if (elA) elA.classList.add('vurgulu');
  if (elB) elB.classList.add('vurgulu');
  if (elA) elA.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
}}

function durumSec(kartId, durum) {{
  const mevcut = vakaNotlar[kartId] || {{ durum: '', not: '' }};
  mevcut.durum = (mevcut.durum === durum) ? '' : durum;
  vakaNotlar[kartId] = mevcut;
  if (sonSonuc) renderSonuc(sonSonuc);
}}

function notGuncelle(kartId, deger) {{
  const mevcut = vakaNotlar[kartId] || {{ durum: '', not: '' }};
  mevcut.not = deger;
  vakaNotlar[kartId] = mevcut;
}}

function filtreUygunMu(c) {{
  if (aktifFiltre.guc && c.guc !== aktifFiltre.guc) return false;
  if (aktifFiltre.kisi) {{
    const k = (c.konusmaci || '').toLowerCase();
    if (!k.includes(aktifFiltre.kisi.toLowerCase())) return false;
  }}
  if (aktifFiltre.durum) {{
    const d = (vakaNotlar[c.kart_id] || {{}}).durum || '';
    if (aktifFiltre.durum === 'yeni' && !c.yeni_mi) return false;
    else if (aktifFiltre.durum === 'isaretsiz' && d !== '') return false;
    else if (aktifFiltre.durum !== 'yeni' && aktifFiltre.durum !== 'isaretsiz' && d !== aktifFiltre.durum) return false;
  }}
  return true;
}}

function kartHtml(baslik, c, sinif) {{
  const guc = c.guc;
  const gSinif = guc === 'düşük' ? 'guc-dusuk' : (guc === 'orta' ? 'guc-orta' : 'guc-yuksek');
  const a = c.ifade_a, b = c.ifade_b;
  const aEt = '#' + a.sira + (a.konusmaci ? ' (' + a.konusmaci + ')' : '');
  const bEt = '#' + b.sira + (b.konusmaci ? ' (' + b.konusmaci + ')' : '');
  const kid = c.kart_id || '';
  const nk = vakaNotlar[kid] || {{ durum: '', not: '' }};
  const soluk = nk.durum === 'degil' ? ' soluk' : '';
  const yeniHtml = c.yeni_mi ? '<span class="yeni-rozet">YENİ</span>' : '';

  let soruHtml = '';
  if (c.takip_sorulari && c.takip_sorulari.length) {{
    soruHtml = `<div class="soru-kutu"><b>Doğrulama / Takip Sorusu Önerisi:</b><ul>${{c.takip_sorulari.map(s => `<li>${{esc(s)}}</li>`).join('')}}</ul></div>`;
  }}

  const kontroller = kid ? `<div class="kart-alt">
    <button class="btn-kucuk" onclick="metindeVurgula(${{a.sira}}, ${{b.sira}})">Metinde Göster</button>
    <button class="btn-kucuk ${{nk.durum==='onemli'?'aktif-onemli':''}}" onclick="durumSec('${{kid}}','onemli')">Önemli</button>
    <button class="btn-kucuk ${{nk.durum==='incelendi'?'aktif-incelendi':''}}" onclick="durumSec('${{kid}}','incelendi')">İncelendi</button>
    <button class="btn-kucuk ${{nk.durum==='degil'?'aktif-degil':''}}" onclick="durumSec('${{kid}}','degil')">Çelişki Değil</button>
    <input class="not-input" type="text" placeholder="Soruşturmacı notu ekle (rapora yansır)..." value="${{esc(nk.not || '')}}" oninput="notGuncelle('${{kid}}', this.value)">
  </div>` : '';

  return `<div class="kart ${{sinif}}${{soluk}}">
    <div class="kart-ust"><span class="rozet">${{esc(baslik)}}</span>${{yeniHtml}}<span class="konusmaci">${{esc(c.konusmaci)}}</span><span class="guc ${{gSinif}}">${{esc(guc.toUpperCase())}}</span></div>
    <div class="satir"><b>${{esc(aEt)}}:</b> "${{esc(a.cumle)}}"</div>
    <div class="satir"><b>${{esc(bEt)}}:</b> "${{esc(b.cumle)}}"</div>
    <div class="gerekce"><b>Gerekçe:</b> ${{esc(c.gerekce)}}</div>
    ${{soruHtml}}
    ${{kontroller}}
  </div>`;
}}

function renderSonuc(s) {{
  const alan = document.getElementById('sonucAlani');
  const maskeMetin = Object.entries(s.maske_sayac || {{}}).map(([k,v]) => `${{k}}=${{v}}`).join(', ') || 'Yok';
  const yeniKutu = oncekiBulguIdleri.length
    ? `<div class="ozet-kutu"><div class="ozet-sayi" style="color:#34d399">${{s.yeni_bulgu_sayisi || 0}}</div><div class="ozet-etiket">Yeni Bulgu</div></div>`
    : '';

  // Konuşmacı filtresi seçenekleri
  const konusmacilar = [...new Set((s.cumleler || []).map(x => x.konusmaci))];
  const kisiOpt = `<option value="">Tüm Kaynaklar</option>` + konusmacilar.map(k =>
    `<option value="${{esc(k)}}" ${{aktifFiltre.kisi===k?'selected':''}}>${{esc(k)}}</option>`
  ).join('');

  let out = `<div class="ozet-grid">
    <div class="ozet-kutu"><div class="ozet-sayi">${{s.cumle_sayisi}}</div><div class="ozet-etiket">İncelenen Cümle</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#f87171">${{s.delil_ifade.length}}</div><div class="ozet-etiket">Delil ↔ İfade</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#fb923c">${{s.tanik_supheli.length}}</div><div class="ozet-etiket">Tanık ↔ Şüpheli</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#c084fc">${{s.capraz.length}}</div><div class="ozet-etiket">Çapraz (Tanıklar)</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#60a5fa">${{s.kendi_ici.length}}</div><div class="ozet-etiket">Kendi-İçi</div></div>
    <div class="ozet-kutu"><div class="ozet-sayi" style="color:#facc15">${{s.riskler.length}}</div><div class="ozet-etiket">Riskli Kalıp</div></div>
    ${{yeniKutu}}
  </div>
  <div style="font-size:12.5px; color:#94a3b8; margin-bottom:10px;">Maskelenen kişisel veri: <b>${{esc(maskeMetin)}}</b></div>
  <div class="filtre-bar">
    <b>Filtre:</b>
    <select id="fltKisi">${{kisiOpt}}</select>
    <select id="fltGuc">
      <option value="">Tüm Güçler</option>
      <option value="yüksek" ${{aktifFiltre.guc==='yüksek'?'selected':''}}>YÜKSEK</option>
      <option value="orta" ${{aktifFiltre.guc==='orta'?'selected':''}}>ORTA</option>
      <option value="düşük" ${{aktifFiltre.guc==='düşük'?'selected':''}}>DÜŞÜK</option>
    </select>
    <select id="fltDurum">
      <option value="">Tüm Durumlar</option>
      <option value="isaretsiz" ${{aktifFiltre.durum==='isaretsiz'?'selected':''}}>Henüz İşaretsiz</option>
      <option value="onemli" ${{aktifFiltre.durum==='onemli'?'selected':''}}>Önemli</option>
      <option value="incelendi" ${{aktifFiltre.durum==='incelendi'?'selected':''}}>İncelendi</option>
      <option value="degil" ${{aktifFiltre.durum==='degil'?'selected':''}}>Çelişki Değil</option>
      ${{oncekiBulguIdleri.length ? `<option value="yeni" ${{aktifFiltre.durum==='yeni'?'selected':''}}>Yalnız YENİ</option>` : ''}}
    </select>
    <button class="btn-kucuk" id="btnKaynakToggle" style="margin-left:auto;">Numaralı Kaynak Metni Göster / Gizle</button>
  </div>
  <div id="kaynakMetinPanel" class="kaynak-panel gizli">
    ${{(s.cumleler || []).map(x => `<div class="kaynak-satir" id="ks-${{x.sira}}"><b>#${{x.sira}} ${{esc(x.konusmaci)}}:</b> ${{esc(x.cumle)}}</div>`).join('')}}
  </div>`;

  const bolumler = [
    ['Delil ↔ İfade Çelişkileri', s.delil_ifade, 'DELİL-İFADE ÇELİŞKİSİ', 'kart-delil'],
    ['Tanık ↔ Şüpheli Çelişkileri', s.tanik_supheli, 'TANIK-ŞÜPHELİ ÇELİŞKİSİ', 'kart-tanik'],
    ['Çapraz İfade Farkları (Tanıklar Arası)', s.capraz, 'ÇAPRAZ BEYAN FARKI', 'kart-capraz'],
    ['Kendi-İçi Tutarsızlıklar', s.kendi_ici, 'OLASI TUTARSIZLIK', 'kart-kendi'],
  ];
  let toplam = 0;
  for (const [ad, liste, baslik, sinif] of bolumler) {{
    const suz = liste.filter(filtreUygunMu);
    if (!suz.length) continue;
    toplam += suz.length;
    out += `<h2>${{ad}} (${{suz.length}} / ${{liste.length}})</h2>` + suz.map(c => kartHtml((c.etiket || baslik).toUpperCase(), c, sinif)).join('');
  }}

  if (s.ifade_farklari && s.ifade_farklari.length) {{
    out += `<h2>Ön İfade ↔ Ek İfade Karşılaştırması (${{s.ifade_farklari.length}})</h2>` + s.ifade_farklari.map(f => {{
      const maddeler = [];
      for (const d of f.degisen) maddeler.push(`<li><b>Değişen (${{esc(d.alan)}}):</b> "${{esc(d.once)}}" → "${{esc(d.sonra)}}"</li>`);
      for (const e of f.eklenen) maddeler.push(`<li><b>Sonradan Eklenen (${{esc(e.alan)}}):</b> ${{esc(e.deger)}}</li>`);
      for (const c of f.cikarilan) maddeler.push(`<li><b>İlk İfadeden Çıkarılan (${{esc(c.alan)}}):</b> ${{esc(c.deger)}}</li>`);
      return `<div class="kart kart-capraz"><div class="kart-ust"><span class="rozet">İFADE FARKI</span><span class="konusmaci">${{esc(f.konusmaci)}}: ${{esc(f.ilk_surum)}} → ${{esc(f.sonraki_surum)}}</span></div><ul style="margin:6px 0 0 18px;font-size:13px;">${{maddeler.join('')}}</ul></div>`;
    }}).join('');
  }}

  if (s.zaman_cizelgesi.length) {{
    out += `<h2>Zaman Çizelgesi (${{s.zaman_cizelgesi.length}} kayıt)</h2><table><thead><tr><th>Zaman</th><th>Satır</th><th>Kaynak / Rol</th><th>İfade</th></tr></thead><tbody>`
      + s.zaman_cizelgesi.map(z => `<tr><td><b>${{esc(z.zaman_metni)}}</b></td><td>#${{z.sira}}</td><td>${{esc(z.konusmaci)}}</td><td>${{esc(z.cumle)}}</td></tr>`).join('')
      + `</tbody></table>`;
  }}

  if (s.zaman_bosluklari && s.zaman_bosluklari.length) {{
    out += `<h2>Zaman Boşlukları / Açıklanmamış Aralıklar (${{s.zaman_bosluklari.length}})</h2><table><thead><tr><th>Aralık</th><th>Süre</th><th>Komşu Kayıtlar</th></tr></thead><tbody>`
      + s.zaman_bosluklari.map(b => `<tr><td class="bosluk-uyari">${{esc(b.baslangic)}} – ${{esc(b.bitis)}}</td><td>${{esc(b.sure_metni)}}</td><td>${{esc(b.onceki_kayit)}} → ${{esc(b.sonraki_kayit)}}</td></tr>`).join('')
      + `</tbody></table>`;
  }}

  const vo = s.varlik_ozeti || {{}};
  if (vo.kaynaklar && vo.kaynaklar.length) {{
    out += `<h2>Kişi / Plaka / Mekân İlişki Özeti</h2><table><thead><tr><th>Kaynak</th><th>Mekânlar</th><th>Plakalar</th><th>Kişiler</th><th>Saatler</th></tr></thead><tbody>`
      + vo.kaynaklar.map(k => `<tr><td><b>${{esc(k.konusmaci)}}</b></td><td>${{esc(k.mekanlar.join(', ') || '—')}}</td><td>${{esc(k.plakalar.join(', ') || '—')}}</td><td>${{esc(k.kisiler.join(', ') || '—')}}</td><td>${{esc(k.saatler.join(', ') || '—')}}</td></tr>`).join('')
      + `</tbody></table>`;
    if (vo.ortak_baglar && vo.ortak_baglar.length) {{
      out += `<div class="soru-kutu" style="margin-top:8px;"><b>Birden Fazla Kaynakta Ortak Geçen Varlıklar:</b><ul>`
        + vo.ortak_baglar.map(o => `<li><b>${{esc(o.tur)}} (${{esc(o.deger)}}):</b> ${{esc(o.kaynaklar.join(', '))}}</li>`).join('')
        + `</ul></div>`;
    }}
  }}

  if (s.zamir_cozumleri && s.zamir_cozumleri.length) {{
    out += `<div class="soru-kutu" style="margin-top:12px;"><b>Otomatik Zamir Bağlantısı (${{s.zamir_cozumleri.length}} cümle):</b><ul>`
      + s.zamir_cozumleri.map(z => `<li>#${{z.sira}} (${{esc(z.konusmaci)}}): "${{esc(z.orijinal)}}" → <i>${{esc(z.onceki_ad)}}</i> ile eşleştirildi</li>`).join('')
      + `</ul></div>`;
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
      + (at.length ? at.map(c => kartHtml(c.etiket.toUpperCase(), c, 'kart-ai')).join('')
                   : '<div style="font-size:13px; color:#94a3b8;">Ek anlamsal tutarsızlık bulunamadı.</div>');
  }}

  if (!toplam && !s.riskler.length && !(s.ai && (s.ai.tutarsizliklar || []).length)) {{
    out += '<div style="margin:12px 0; color:#94a3b8;">Seçili filtrelere uyan çelişki bulunamadı.</div>';
  }}
  out += `<div class="uyari">${{esc(s.uyari)}}</div>`;
  alan.innerHTML = out;
  alan.classList.remove('gizli');
  document.getElementById('btnRapor').classList.remove('gizli');

  document.getElementById('fltKisi').onchange = (e) => {{ aktifFiltre.kisi = e.target.value; renderSonuc(sonSonuc); }};
  document.getElementById('fltGuc').onchange = (e) => {{ aktifFiltre.guc = e.target.value; renderSonuc(sonSonuc); }};
  document.getElementById('fltDurum').onchange = (e) => {{ aktifFiltre.durum = e.target.value; renderSonuc(sonSonuc); }};
  document.getElementById('btnKaynakToggle').onclick = () => {{
    document.getElementById('kaynakMetinPanel').classList.toggle('gizli');
  }};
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
        onceki_bulgu_idleri: oncekiBulguIdleri,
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
      notlar: vakaNotlar,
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
                ad = str(istek.get("ad", "")).lower()
                if ad.endswith(".udf"):
                    metin = udf_metin_oku(ham)
                else:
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
            notlar = istek.get("notlar") or {}
            sonuc = analiz_et(
                istek.get("metin", ""),
                maskele_acik=bool(istek.get("maskele", True)),
                ai_acik=bool(istek.get("ai", False)),
                kisi_adlari=istek.get("kisi_adlari"),
                onceki_bulgu_idleri=istek.get("onceki_bulgu_idleri"),
                notlar=notlar,
            )
        except Exception as e:
            self._gonder(400, "application/json; charset=utf-8", json.dumps({"hata": str(e)}, ensure_ascii=False).encode("utf-8"))
            return

        if self.path == "/api/analiz":
            self._gonder(200, "application/json; charset=utf-8", json.dumps(sonuc, ensure_ascii=False).encode("utf-8"))
        else:
            rapor = html_rapor_olustur(sonuc, notlar=notlar).encode("utf-8")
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
