"""Tek başına açılabilir ve yazdırılabilir HTML soruşturma çalışma raporu (v2.0)."""
import html

_DURUM_ETIKET = {
    "onemli": ("ÖNEMLİ", "durum-onemli"),
    "incelendi": ("İNCELENDİ", "durum-incelendi"),
    "degil": ("ÇELİŞKİ DEĞİL", "durum-degil"),
}


_SINIF_ETIKET = {
    "celiski": ("GÜÇLÜ ÇELİŞKİ", "sinif-rozet-celiski"),
    "belirsiz": ("İNCELEME GEREKLİ", "sinif-rozet-belirsiz"),
    "tutarli": ("TUTARLI", "sinif-rozet-tutarli"),
}


def _esc(deger):
    return html.escape(str(deger or ""), quote=True)


def _kart_html(baslik, guc, konusmaci, a, b, gerekce, renk_sinif, sorular=None, not_kayit=None, ai_teyitli=False, karar_sinifi=None, zincir_ifadeler=None):
    a_etiket = f"#{a['sira']}" + (f" ({a['konusmaci']})" if a.get("konusmaci") else "")
    b_etiket = f"#{b['sira']}" + (f" ({b['konusmaci']})" if b.get("konusmaci") else "")
    guc_sinif = "guc-dusuk" if guc == "düşük" else ("guc-orta" if guc == "orta" else "guc-yuksek")

    durum_html = ""
    not_html = ""
    elendi = False
    if not_kayit:
        d_kod = not_kayit.get("durum", "")
        if d_kod == "degil":
            elendi = True
        if d_kod in _DURUM_ETIKET:
            d_ad, d_sinif = _DURUM_ETIKET[d_kod]
            durum_html = f'<span class="durum-rozet {d_sinif}">{_esc(d_ad)}</span>'
        if not_kayit.get("not"):
            not_html = f'<div class="inceleme-not"><b>Soruşturmacı Notu:</b> {_esc(not_kayit["not"])}</div>'

    etkin_sinif = "tutarli" if elendi else (karar_sinifi or ("celiski" if guc == "yüksek" else "belirsiz"))
    s_ad, s_sinif = _SINIF_ETIKET.get(etkin_sinif, _SINIF_ETIKET["belirsiz"])
    sinif_html = f'<span class="sinif-rozet {s_sinif}">{_esc(s_ad)}</span>'

    teyit_html = '<span class="ai-teyit-rozet">AI TEYİTLİ</span>' if ai_teyitli else ""
    zincir_rozet = (
        f'<span class="zincir-rozet">ZİNCİR ({len(zincir_ifadeler)} İFADE)</span>'
        if zincir_ifadeler and len(zincir_ifadeler) >= 3
        else ""
    )

    if zincir_ifadeler and len(zincir_ifadeler) >= 3:
        adimlar = "".join(
            f'<li><b>#{z["sira"]}'
            + (f' ({_esc(z["konusmaci"])})' if z.get("konusmaci") else "")
            + f':</b> "{_esc(z["cumle"])}"</li>'
            for z in zincir_ifadeler
        )
        satirlar_html = f'<div class="zincir-kutu"><b>Zincirleme Çıkarım Adımları:</b><ol>{adimlar}</ol></div>'
    else:
        satirlar_html = (
            f'<div class="satir"><b>{_esc(a_etiket)}:</b> "{_esc(a["cumle"])}"</div>'
            f'<div class="satir"><b>{_esc(b_etiket)}:</b> "{_esc(b["cumle"])}"</div>'
        )

    soru_html = ""
    if sorular:
        maddeler = "".join(f"<li>{_esc(s)}</li>" for s in sorular)
        soru_html = f'<div class="soru-kutu"><b>Doğrulama / Takip Sorusu Önerisi:</b><ul>{maddeler}</ul></div>'

    return (
        f'<div class="kart {renk_sinif}">'
        f'<div class="kart-ust"><span class="rozet">{_esc(baslik)}</span>'
        f'{sinif_html}'
        f'<span class="konusmaci">{_esc(konusmaci)}</span>'
        f'{zincir_rozet}{teyit_html}{durum_html}'
        f'<span class="guc {guc_sinif}">{_esc(guc.upper())}</span></div>'
        f'{satirlar_html}'
        f'<div class="gerekce"><b>Gerekçe:</b> {_esc(gerekce)}</div>'
        f'{soru_html}{not_html}'
        f"</div>"
    )


def html_rapor_olustur(sonuc, notlar=None, vaka_adi=None):
    """Tek başına açılabilir ve yazdırılabilir (PDF/Print uyumlu) HTML çalışma raporu üretir."""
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
                    ai_teyitli=bool(c.get("ai_teyitli")),
                    karar_sinifi=c.get("karar_sinifi"),
                    zincir_ifadeler=c.get("zincir_ifadeler"),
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
        b_satir_liste = []
        for b in sonuc["zaman_bosluklari"]:
            tarih_on = f"[{_esc(b['tarih'])}] " if b.get("tarih") else ""
            b_satir_liste.append(
                f"<tr><td>{tarih_on}<b>{_esc(b['baslangic'])} – {_esc(b['bitis'])}</b></td>"
                f"<td>{_esc(b['sure_metni'])}</td><td>{_esc(b['onceki_kayit'])} → {_esc(b['sonraki_kayit'])}</td></tr>"
            )
        b_satir = "".join(b_satir_liste)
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
            ortak_html = f'<div class="soru-kutu"><b>Ortak Bağlantılar:</b><ul>{o_m}</ul></div>'
        bolumler.append(
            "<h2>Kişi / Plaka / Mekân İlişki Özeti</h2>"
            f"<table><thead><tr><th>Kaynak</th><th>Mekânlar</th><th>Plakalar</th><th>Kişiler</th><th>Saatler</th></tr></thead>"
            f"<tbody>{v_satir}</tbody></table>{ortak_html}"
        )

    if sonuc.get("zamir_cozumleri"):
        z_maddeler = "".join(
            f'<li><b>#{z["sira"]} [{_esc(z["konusmaci"])}]</b> ("{_esc(z["onceki_ad"])}" adına bağlandı): "{_esc(z["orijinal"])}"</li>'
            for z in sonuc["zamir_cozumleri"]
        )
        bolumler.append(
            f'<h2>Çözümlenen Zamir Bağlantıları ({len(sonuc["zamir_cozumleri"])})</h2>'
            f'<div class="soru-kutu"><ul>{z_maddeler}</ul></div>'
        )

    if sonuc.get("belirsiz_zamirler"):
        bz_maddeler = "".join(
            f'<li><b>#{b["sira"]} [{_esc(b["konusmaci"])}]</b> (adaylar: {_esc(", ".join(b["adaylar"]))}): "{_esc(b["cumle"])}"</li>'
            for b in sonuc["belirsiz_zamirler"]
        )
        bolumler.append(
            f'<h2>Belirsiz Zamir Uyarıları ({len(sonuc["belirsiz_zamirler"])})</h2>'
            f'<div class="bilgi-uyari">Birden fazla kişi adından sonra gelen tekil zamirler yanlış eşlemeyi önlemek için otomatik bağlanmadı; insan kontrolü önerilir:<ul>{bz_maddeler}</ul></div>'
        )

    if sonuc.get("ocr_duzeltmeleri"):
        o_satir = "".join(
            f'<tr><td>#{o["sira"]}</td><td>{_esc(o["konusmaci"])}</td>'
            f'<td>{_esc(o["orijinal"])}</td><td>{_esc(o["normalize"])}</td></tr>'
            for o in sonuc["ocr_duzeltmeleri"]
        )
        bolumler.append(
            f'<h2>OCR / ASCII Türkçe Normalizasyon Bilgisi ({len(sonuc["ocr_duzeltmeleri"])} satır)</h2>'
            f'<table><thead><tr><th>Satır</th><th>Konuşmacı</th><th>Ham Metin</th><th>Analiz İçin Normalize Edilen</th></tr></thead>'
            f'<tbody>{o_satir}</tbody></table>'
        )

    if sonuc["riskler"]:
        r_satir = "".join(
            f"<tr><td>#{r['sira']}</td><td>{_esc(r['seviye'])}</td><td>{_esc(r['konusmaci'])}</td>"
            f"<td>{_esc(r['cumle'])}</td></tr>"
            for r in sonuc["riskler"]
        )
        bolumler.append(
            f"<h2>Riskli Kalıplar ({len(sonuc['riskler'])})</h2>"
            f"<table><thead><tr><th>Satır</th><th>Seviye</th><th>Konuşmacı</th><th>Cümle</th></tr></thead>"
            f"<tbody>{r_satir}</tbody></table>"
        )

    if sonuc.get("berturk_hata"):
        bolumler.append(
            '<h2>BERTurk Risk Benzerlik Karşılaştırması</h2>'
            f'<div class="ai-hata"><b>Katman çalıştırılamadı:</b> {_esc(sonuc["berturk_hata"])}</div>'
        )
    elif sonuc.get("berturk") and sonuc["berturk"].get("sonuclar"):
        b_veri = sonuc["berturk"]
        b_satir = []
        for k in b_veri["sonuclar"]:
            if k["durum"] == "ok":
                fark_str = f'{k["fark"]:+.3f}'
                detay = f'<b>Riskli:</b> {_esc(k["riskli_ornek"])}<br><b>Masum:</b> {_esc(k["masum_ornek"])}'
            else:
                fark_str = "—"
                detay = _esc(k.get("aciklama", ""))
            b_satir.append(
                f'<tr><td>#{k["sira"]}</td><td>{_esc(k["konusmaci"])}</td>'
                f'<td>{_esc(k["cumle"])}</td><td><b>{fark_str}</b></td><td>{detay}</td></tr>'
            )
        bolumler.append(
            f'<h2>BERTurk Risk Karşılaştırması ({len(b_veri["sonuclar"])} cümle · {_esc(b_veri.get("model", ""))})</h2>'
            f'<div class="meta">{_esc(b_veri.get("not", ""))}</div>'
            f'<table><thead><tr><th>Satır</th><th>Konuşmacı</th><th>Cümle</th><th>Fark</th><th>En Yakın Referanslar</th></tr></thead>'
            f'<tbody>{"".join(b_satir)}</tbody></table>'
        )

    if sonuc.get("bilge_hata"):
        bolumler.append(
            '<h2>BİLGE Konu Benzerliği</h2>'
            f'<div class="ai-hata"><b>Katman çalıştırılamadı:</b> {_esc(sonuc["bilge_hata"])}</div>'
        )
    elif sonuc.get("bilge") and sonuc["bilge"].get("benzerler"):
        bg = sonuc["bilge"]
        hedef = bg["hedef"]
        bg_satir = "".join(
            f'<tr><td><b>{b["puan"]:.3f}</b></td><td>#{b["sira"]}</td>'
            f'<td>{_esc(b["konusmaci"])}</td><td>{_esc(b["cumle"])}</td></tr>'
            for b in bg["benzerler"]
        )
        bolumler.append(
            f'<h2>BİLGE · #{hedef["sira"]} İle Konu Bakımından Benzer İfadeler</h2>'
            f'<div class="meta">{_esc(bg.get("not", ""))}</div>'
            f'<table><thead><tr><th>Benzerlik</th><th>Satır</th><th>Konuşmacı</th><th>Cümle</th></tr></thead>'
            f'<tbody>{bg_satir}</tbody></table>'
        )

    if sonuc.get("ai_hata"):
        bolumler.append(
            '<h2>Yapay Zekâ Anlamsal Katmanı</h2>'
            f'<div class="ai-hata"><b>Katman çalıştırılamadı:</b> {_esc(sonuc["ai_hata"])}</div>'
        )

    ai_veri = sonuc.get("ai")
    if ai_veri:
        mod_etiket = "Çevrimdışı Yerel" if ai_veri.get("cevrimdisi") else "Bulut"
        model_etiket = f"{ai_veri.get('model', '')} · {mod_etiket}"
        if ai_veri.get("tutarsizliklar"):
            bolum_ekle(
                f"Yapay Zekâ Anlamsal Bulguları ({model_etiket})",
                ai_veri["tutarsizliklar"],
                "YAPAY ZEKÂ BULGUSU",
                "kart-ai",
            )
        if ai_veri.get("tekillestirilen_sayisi"):
            bolumler.append(
                f'<div class="meta">Not: Yerel/anlamsal modelin kural motoruyla aynı çiftte teyit ettiği '
                f'{ai_veri["tekillestirilen_sayisi"]} bulgu çift kart olmaması için yukarıdaki kural kartlarında '
                f'"AI TEYİTLİ" olarak işaretlendi.</div>'
            )
        if ai_veri.get("riskler"):
            ar_satir = "".join(
                f"<tr><td>#{r['sira']}</td><td><b>{_esc(r['seviye'])}</b></td>"
                f"<td>{_esc(r.get('kategori', 'Anlamsal risk'))}</td>"
                f"<td>{_esc(r['konusmaci'])}</td><td>{_esc(r['cumle'])}</td>"
                f"<td>{_esc(r.get('neden', ''))}</td></tr>"
                for r in ai_veri["riskler"]
            )
            bolumler.append(
                f"<h2>Yapay Zekâ Anlamsal Riskli Kalıplar ({len(ai_veri['riskler'])} · {_esc(model_etiket)})</h2>"
                f"<table><thead><tr><th>Satır</th><th>Seviye</th><th>Kategori</th>"
                f"<th>Konuşmacı</th><th>Cümle</th><th>Neden</th></tr></thead>"
                f"<tbody>{ar_satir}</tbody></table>"
            )

    maske_ozet = ", ".join(f"{k}={v}" for k, v in sonuc["maske_sayac"].items()) or "Yok"
    uyari_blok = ""
    if sonuc.get("uyarilar") or sonuc.get("atlanan"):
        parcalar = [f"<div>{_esc(u)}</div>" for u in (sonuc.get("uyarilar") or [])]
        if sonuc.get("atlanan"):
            atl = sonuc["atlanan"]
            maddeler = "".join(f"<li>Satır {_esc(no)}: {_esc(str(st)[:160])}</li>" for no, st in atl[:10])
            if len(atl) > 10:
                maddeler += f"<li>... ve {len(atl) - 10} satır daha</li>"
            parcalar.append(
                f"<div><b>{len(atl)} satır analize alınmadı</b> (ilk 'Konuşmacı:' etiketinden önce geliyor):</div><ul>{maddeler}</ul>"
            )
        uyari_blok = f'<div class="bilgi-uyari" style="margin-bottom:14px;">{"".join(parcalar)}</div>'
    govde = "".join(bolumler) or "<p>Desteklenen kalıplarda olası çelişki bulunamadı.</p>"
    toplam = (
        len(sonuc["delil_ifade"])
        + len(sonuc["tanik_supheli"])
        + len(sonuc["capraz"])
        + len(sonuc["kendi_ici"])
    )
    vaka_baslik = f" — {_esc(vaka_adi)}" if vaka_adi else ""
    so = sonuc.get("sinif_ozeti") or {}
    so_celiski = so.get("celiski", 0)
    so_belirsiz = so.get("belirsiz", 0)
    so_tutarli = so.get("tutarli_cumle", sonuc["cumle_sayisi"] if toplam == 0 else 0)

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Soruşturma Çelişki Raporu{vaka_baslik} ({_esc(sonuc['tarih'])})</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 28px auto; max-width: 960px; color: #1f2937; line-height: 1.5; }}
  h1 {{ margin-bottom: 4px; color: #0f172a; }}
  .meta {{ color: #475569; font-size: 13px; margin-bottom: 18px; }}
  .ozet {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 20px; }}
  .sinif-ozet {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 14px; }}
  .sinif-kutu {{ border-radius: 8px; padding: 10px 14px; font-size: 13px; border: 1px solid #e2e8f0; border-left: 5px solid #334155; }}
  .sinif-kutu b {{ display: block; font-size: 20px; }}
  .sinif-celiski {{ background: #fef2f2; border-color: #fca5a5; border-left-color: #dc2626; color: #991b1b; }}
  .sinif-belirsiz {{ background: #fffbeb; border-color: #fcd34d; border-left-color: #d97706; color: #92400e; }}
  .sinif-tutarli {{ background: #f0fdf4; border-color: #86efac; border-left-color: #16a34a; color: #166534; }}
  .sinif-rozet {{ font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 4px; }}
  .sinif-rozet-celiski {{ background: #dc2626; color: #fff; }}
  .sinif-rozet-belirsiz {{ background: #d97706; color: #fff; }}
  .sinif-rozet-tutarli {{ background: #16a34a; color: #fff; }}
  .kutu {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 14px; font-size: 13px; }}
  .kutu b {{ display: block; font-size: 18px; color: #0f172a; }}
  h2 {{ margin-top: 26px; border-bottom: 2px solid #e2e8f0; padding-bottom: 6px; color: #0f172a; }}
  .kart {{ border: 1px solid #cbd5e1; border-left: 5px solid #334155; border-radius: 8px; padding: 12px 14px; margin: 12px 0; background: #fff; break-inside: avoid; }}
  .kart-delil {{ border-left-color: #dc2626; background: #fef2f2; }}
  .kart-tanik {{ border-left-color: #d97706; background: #fffbeb; }}
  .kart-capraz {{ border-left-color: #2563eb; background: #eff6ff; }}
  .kart-kendi {{ border-left-color: #7c3aed; background: #f5f3ff; }}
  .kart-ai {{ border-left-color: #0d9488; background: #f0fdfa; }}
  .kart-ust {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }}
  .rozet {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 4px; background: #1e293b; color: #fff; }}
  .konusmaci {{ font-weight: 600; color: #0f172a; }}
  .guc {{ margin-left: auto; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px; }}
  .guc-yuksek {{ background: #fee2e2; color: #991b1b; }}
  .guc-orta {{ background: #fef3c7; color: #92400e; }}
  .guc-dusuk {{ background: #e2e8f0; color: #334155; }}
  .durum-rozet {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 4px; }}
  .durum-onemli {{ background: #dc2626; color: #fff; }}
  .durum-incelendi {{ background: #16a34a; color: #fff; }}
  .durum-degil {{ background: #64748b; color: #fff; }}
  .ai-teyit-rozet {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 4px; background: #0d9488; color: #fff; }}
  .zincir-rozet {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 4px; background: #4338ca; color: #fff; }}
  .zincir-kutu {{ margin: 6px 0; padding: 8px 10px; background: rgba(255,255,255,0.85); border: 1px solid #c7d2fe; border-radius: 6px; font-size: 13.5px; }}
  .zincir-kutu ol {{ margin: 4px 0 0 20px; padding: 0; }}
  .zincir-kutu li {{ margin: 3px 0; }}
  .bilgi-uyari {{ padding: 8px 12px; background: #fffbeb; border: 1px solid #fcd34d; border-radius: 6px; font-size: 13px; color: #92400e; }}
  .bilgi-uyari ul {{ margin: 6px 0 0 18px; padding: 0; }}
  .ai-hata {{ padding: 10px 12px; background: #fef2f2; border: 1px solid #fca5a5; border-radius: 8px; color: #991b1b; font-size: 13px; white-space: pre-wrap; }}
  .satir {{ margin: 4px 0; }}
  .gerekce {{ margin-top: 6px; font-size: 13px; color: #334155; }}
  .soru-kutu {{ margin-top: 8px; padding: 8px 10px; background: rgba(255,255,255,0.8); border: 1px dashed #94a3b8; border-radius: 6px; font-size: 13px; }}
  .soru-kutu ul {{ margin: 4px 0 0 18px; padding: 0; }}
  .inceleme-not {{ margin-top: 8px; padding: 6px 10px; background: #fef9c3; border-left: 3px solid #ca8a04; border-radius: 4px; font-size: 13px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 7px 9px; text-align: left; vertical-align: top; }}
  th {{ background: #f1f5f9; }}
  .uyari {{ margin-top: 28px; padding: 12px 14px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 12px; color: #475569; }}
  @media print {{
    body {{ margin: 0; max-width: none; font-size: 12px; }}
    .kart {{ box-shadow: none; }}
  }}
</style>
</head>
<body>
<h1>Soruşturma Çelişki ve Delil Analiz Raporu{vaka_baslik}</h1>
<div class="meta">Sürüm: v{_esc(sonuc.get('surum', '2.0'))} | Tarih: {_esc(sonuc['tarih'])} | İncelenen cümle: {sonuc['cumle_sayisi']} | Maskelenen kişisel veri: {_esc(maske_ozet)}</div>
<div class="sinif-ozet">
  <div class="sinif-kutu sinif-celiski"><b>{so_celiski}</b>Güçlü Çelişki</div>
  <div class="sinif-kutu sinif-belirsiz"><b>{so_belirsiz}</b>İnceleme Gerekli / Belirsiz</div>
  <div class="sinif-kutu sinif-tutarli"><b>{so_tutarli} / {sonuc['cumle_sayisi']}</b>Tutarlı / Temiz Cümle</div>
</div>
<div class="ozet">
  <div class="kutu"><b>{toplam}</b>Toplam Bulgu</div>
  <div class="kutu"><b>{len(sonuc['delil_ifade'])}</b>Delil ↔ İfade</div>
  <div class="kutu"><b>{len(sonuc['tanik_supheli'])}</b>Tanık ↔ Şüpheli</div>
  <div class="kutu"><b>{len(sonuc['capraz'])}</b>Çapraz İfade</div>
  <div class="kutu"><b>{len(sonuc['kendi_ici'])}</b>Kendi-İçi</div>
  <div class="kutu"><b>{len(sonuc['zaman_cizelgesi'])}</b>Zaman Kaydı</div>
</div>
{uyari_blok}
{govde}
<div class="uyari">{_esc(sonuc['uyari'])}</div>
</body>
</html>"""
