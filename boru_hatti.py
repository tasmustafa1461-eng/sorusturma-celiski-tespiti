"""Merkezî soruşturma analiz boru hattı (v2.0 — saf Python, çevrimdışı).

Hem yerel web arayüzü (`arayuz.py`) hem komut satırı aracı (`calistir.py`)
aynı analiz boru hattını kullanır; böylece zamir çözümleme, kart kimliği,
takip sorusu önerisi, ifade farkı, zaman boşluğu ve varlık özeti her iki
ortamda tutarlı biçimde üretilir.
"""
import datetime

from anlamsal import anlamsal_analiz
from celiski import tum_celiskileri_bul, zaman_cizelgesi_olustur
from duzeltme import etiketle
from maskeleme import maskele
from on_isleme import coklu_dosya_oku, dosya_oku, ocr_ve_ascii_norm, tutanak_oku_ayrintili
from risk import konusmayi_tara
from sorusturma_ek import (
    ai_bulgulari_zenginlestir,
    bulgulari_zenginlestir,
    ifade_fark_analizi,
    sinif_ozeti_hesapla,
    varlik_iliski_ozeti,
    zamir_coz,
    zaman_bosluklari_bul,
)

SURUM = "2.4.2"

UYARI_NOTU = (
    "Not: Bu çıktı delil değildir. Olası tutarsızlık, yalan anlamına gelmez; dürüst insanlar da "
    "çelişebilir ve kendi sözünü düzeltebilir. 'Eşleşme gücü' kalibre edilmiş bir olasılık değildir; "
    "yalnızca kuralın ne kadar çok koşulunun tuttuğunu gösterir. Nihai değerlendirme soruşturmacıya aittir."
)


def _orijinal_cumleleri_geri_koy(tum_bulgular, orijinal_harita):
    """Zamir çözümleme sonrası kartlarda her zaman kullanıcının orijinal cümlesi görünsün."""
    for kat in ("delil_ifade", "tanik_supheli", "capraz", "kendi_ici"):
        for c in tum_bulgular.get(kat, []):
            for alan in ("ifade_a", "ifade_b"):
                sira = c.get(alan, {}).get("sira")
                if sira in orijinal_harita:
                    c[alan]["cumle"] = orijinal_harita[sira]
            for z in c.get("zincir_ifadeler") or []:
                zsira = z.get("sira")
                if zsira in orijinal_harita:
                    z["cumle"] = orijinal_harita[zsira]


def kisi_adlari_coz(deger):
    """Virgül veya satır sonuyla ayrılmış metni ya da listeyi temiz kişi adı listesine çevirir."""
    if not deger:
        return None
    if isinstance(deger, str):
        parcalar = [p.strip() for p in deger.replace("\n", ",").split(",")]
    else:
        parcalar = [str(p).strip() for p in deger]
    temiz = [p for p in parcalar if len(p) >= 3]
    return temiz or None


def _ai_bulgulari_tekillestir(tum, riskler, ai_sonuc):
    """Kural motorunun zaten yakaladığı satır çiftlerini ve risk satırlarını AI çıktısında tekilleştirir.

    Aynı çift kural motorunda varsa çift kart oluşturulmaz; ilgili kural kartına `ai_teyitli=True`
    ve `ai_gerekce` bilgisi eklenir. Kalan yeni AI bulguları `ai_sonuc['tutarsizliklar']` içinde döner.
    """
    if not ai_sonuc:
        return

    kural_ciftleri = {}
    for kat in ("delil_ifade", "tanik_supheli", "capraz", "kendi_ici"):
        for c in tum.get(kat, []):
            sa = c.get("ifade_a", {}).get("sira")
            sb = c.get("ifade_b", {}).get("sira")
            if sa is not None and sb is not None:
                anahtar = (min(sa, sb), max(sa, sb))
                kural_ciftleri.setdefault(anahtar, []).append(c)

    yeni_tutarsizliklar = []
    tekillestirilen = 0
    for c in ai_sonuc.get("tutarsizliklar") or []:
        sa = c.get("ifade_a", {}).get("sira")
        sb = c.get("ifade_b", {}).get("sira")
        anahtar = (min(sa, sb), max(sa, sb)) if (sa is not None and sb is not None) else None
        if anahtar and anahtar in kural_ciftleri:
            tekillestirilen += 1
            for kural_kart in kural_ciftleri[anahtar]:
                kural_kart["ai_teyitli"] = True
                if c.get("gerekce") and not kural_kart.get("ai_gerekce"):
                    kural_kart["ai_gerekce"] = c["gerekce"]
        else:
            yeni_tutarsizliklar.append(c)

    ai_sonuc["tutarsizliklar"] = yeni_tutarsizliklar
    ai_sonuc["tekillestirilen_sayisi"] = tekillestirilen

    kural_risk_harita = {r["sira"]: r for r in (riskler or []) if "sira" in r}
    yeni_riskler = []
    tekillestirilen_risk = 0
    for r in ai_sonuc.get("riskler") or []:
        sira = r.get("sira")
        if sira in kural_risk_harita:
            tekillestirilen_risk += 1
            kural_risk_harita[sira]["ai_teyitli"] = True
        else:
            yeni_riskler.append(r)

    ai_sonuc["riskler"] = yeni_riskler
    ai_sonuc["tekillestirilen_risk_sayisi"] = tekillestirilen_risk


def konusma_analiz_et(
    konusma,
    ai_acik=False,
    onceki_bulgu_idleri=None,
    notlar=None,
    maske_sayac=None,
    uyarilar=None,
    atlanan=None,
    ai_saglayici=None,
    ai_model=None,
    ai_url=None,
    ai_min_guc="orta",
    ai_cagirici=None,
    ai_nli=False,
    nli_esik=None,
    nli_min_yon=None,
    nli_capraz=False,
    berturk_acik=False,
    berturk_model=None,
    bilge_acik=False,
    bilge_hedef_sira=None,
    bilge_fn=None,
):
    """Ayrıştırılmış konuşma listesini uçtan uca analiz edip yapılandırılmış sözlük döndürür."""
    if ai_nli:
        ai_acik = True
        ai_saglayici = "nli"
    orijinal_harita = {s["sira"]: s["cumle"] for s in konusma}
    konusma_analiz, zamir_cozumleri = zamir_coz(konusma)
    belirsiz_zamirler = [
        {
            "sira": s["sira"],
            "konusmaci": s["konusmaci"],
            "adaylar": list(s["belirsiz_zamir"]),
            "cumle": s.get("orijinal_cumle", s["cumle"]),
        }
        for s in konusma_analiz
        if s.get("belirsiz_zamir")
    ]
    ocr_duzeltmeleri = []
    for s in konusma:
        norm = ocr_ve_ascii_norm(s["cumle"])
        if norm != s["cumle"]:
            ocr_duzeltmeleri.append({
                "sira": s["sira"],
                "konusmaci": s["konusmaci"],
                "orijinal": s["cumle"],
                "normalize": norm,
            })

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
            ai_sonuc = anlamsal_analiz(
                konusma,
                model=ai_model,
                cagirici=ai_cagirici,
                min_guc=ai_min_guc,
                capraz_dahil=True if (ai_saglayici == "nli" and nli_capraz) else None,
                saglayici=ai_saglayici,
                yerel_url=ai_url,
                nli_esik=nli_esik,
                nli_min_yon=nli_min_yon,
            )
            _ai_bulgulari_tekillestir(tum, riskler, ai_sonuc)
            yeni_bulgu_sayisi += ai_bulgulari_zenginlestir(
                ai_sonuc.get("tutarsizliklar"),
                onceki_id_kumesi=onceki_bulgu_idleri,
            )
        except Exception as e:
            ai_hata = str(e)

    sinif_ozeti = sinif_ozeti_hesapla(konusma, tum, ai_sonuc=ai_sonuc)

    berturk_sonuc = None
    berturk_hata = None
    if berturk_acik and konusma:
        try:
            from berturk import berturk_analiz_et
            berturk_sonuc = berturk_analiz_et(konusma, model=berturk_model)
        except Exception as e:
            berturk_hata = str(e)

    bilge_sonuc = None
    bilge_hata = None
    if bilge_acik and len(konusma) >= 2:
        try:
            from yerel_nlp import bilge_benzer_ifadeler
            bilge_sonuc = bilge_benzer_ifadeler(
                konusma, hedef_sira=bilge_hedef_sira, benzerlik_fn=bilge_fn
            )
        except Exception as e:
            bilge_hata = str(e)

    return {
        "surum": SURUM,
        "tarih": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "cumle_sayisi": len(konusma),
        "cumleler": [
            {
                "sira": s["sira"],
                "konusmaci": s["konusmaci"],
                "cumle": s["cumle"],
                **({"kaynak_dosya": s["kaynak_dosya"]} if s.get("kaynak_dosya") else {}),
                **({"ifade_tarihi": s["ifade_tarihi"]} if s.get("ifade_tarihi") else {}),
            }
            for s in konusma
        ],
        "maske_sayac": maske_sayac or {},
        "uyarilar": list(uyarilar or []),
        "atlanan": list(atlanan or []),
        "delil_ifade": tum["delil_ifade"],
        "tanik_supheli": tum["tanik_supheli"],
        "capraz": tum["capraz"],
        "kendi_ici": tum["kendi_ici"],
        "sinif_ozeti": sinif_ozeti,
        "yeni_bulgu_sayisi": yeni_bulgu_sayisi,
        "riskler": riskler,
        "zaman_cizelgesi": cizelge,
        "zaman_bosluklari": bosluklar,
        "ifade_farklari": ifade_farklari,
        "varlik_ozeti": varlik_ozeti,
        "zamir_cozumleri": zamir_cozumleri,
        "belirsiz_zamirler": belirsiz_zamirler,
        "ocr_duzeltmeleri": ocr_duzeltmeleri,
        "notlar": notlar or {},
        "ai": ai_sonuc,
        "ai_hata": ai_hata,
        "berturk": berturk_sonuc,
        "berturk_hata": berturk_hata,
        "bilge": bilge_sonuc,
        "bilge_hata": bilge_hata,
        "uyari": UYARI_NOTU,
    }


VARSAYILAN_KONUSMACI = "İfade Sahibi"
TEK_KONUSMACI_UYARISI = (
    "Bilgi: Metinde 'Konuşmacı: ifade' biçiminde etiket bulunamadı; tüm metin tek kişinin "
    f"ifadesi ('{VARSAYILAN_KONUSMACI}') olarak analiz edildi. Tanık/şüpheli/delil karşılaştırması "
    "için satırları 'Tanık: ...', 'Şüpheli: ...', 'Kamera Kaydı: ...' biçiminde etiketleyin."
)


def metni_ayristir_uyarili(metin, kaynak_dosya=None):
    """metni_ayristir() + kullanıcıya gösterilecek uyarılar. Hiç konuşmacı etiketi yoksa
    (düz ifade metni yapıştırıldıysa) tüm metni tek konuşmacıya bağlar ve bunu açıkça bildirir."""
    konusma, atlanan = tutanak_oku_ayrintili(metin, kaynak_dosya=kaynak_dosya)
    uyarilar = []
    if not konusma and atlanan:
        konusma, atlanan = tutanak_oku_ayrintili(
            metin, varsayilan_konusmaci=VARSAYILAN_KONUSMACI, kaynak_dosya=kaynak_dosya
        )
        if konusma:
            uyarilar.append(TEK_KONUSMACI_UYARISI)
    return konusma, atlanan, uyarilar


def metni_ayristir(metin, kaynak_dosya=None):
    """Hem Web hem CLI tek-dosya analizinde aynı ayrıştırma stratejisini uygular.
    Çok satırlı tutanak devam satırlarını aktif konuşmacıya bağlar; konuşmacı başlamadan
    önce gelen biçimsiz satırları `atlanan` listesinde döndürür. Hiç etiket yoksa tüm metin
    tek konuşmacıya ('İfade Sahibi') bağlanır."""
    konusma, atlanan, _ = metni_ayristir_uyarili(metin, kaynak_dosya=kaynak_dosya)
    return konusma, atlanan


def _yorum_satirlarini_maskesiz_yap(metin):
    """'#' ile başlayan yorum satırlarını (Tarih başlıkları hariç) boş satırla değiştirir;
    böylece yorumlarda geçen örnek plaka/adres/TCKN değerleri maske sayacına karışmaz ve
    orijinal satır numaraları korunur."""
    satirlar = []
    for satir in (metin or "").splitlines(keepends=True):
        temiz = satir.lstrip()
        if temiz.startswith("#") and not temiz.lower().startswith(("# tarih:", "#tarih:")):
            son = "\r\n" if satir.endswith("\r\n") else ("\n" if satir.endswith("\n") else "")
            satirlar.append(son)
        else:
            satirlar.append(satir)
    return "".join(satirlar)


def analiz_et(
    metin,
    maskele_acik=True,
    ai_acik=False,
    kisi_adlari=None,
    onceki_bulgu_idleri=None,
    notlar=None,
    ai_saglayici=None,
    ai_model=None,
    ai_url=None,
    ai_min_guc="orta",
    ai_cagirici=None,
    ai_nli=False,
    nli_esik=None,
    nli_min_yon=None,
    nli_capraz=False,
    berturk_acik=False,
    berturk_model=None,
    bilge_acik=False,
    bilge_hedef_sira=None,
    bilge_fn=None,
):
    """Ham metni (tutanak / ifade) analiz edip yapılandırılmış sözlük döndürür."""
    ham_metin = metin or ""
    if not isinstance(ham_metin, str):
        raise ValueError("'metin' alanı yazı (string) olmalıdır.")
    sayac = {}
    islenen = ham_metin
    temiz_adlar = kisi_adlari_coz(kisi_adlari)
    if maskele_acik:
        islenen, sayac = maskele(_yorum_satirlarini_maskesiz_yap(islenen), kisi_adlari=temiz_adlar)

    konusma, atlanan, ayristirma_uyarilari = metni_ayristir_uyarili(islenen)

    return konusma_analiz_et(
        konusma,
        ai_acik=ai_acik,
        onceki_bulgu_idleri=onceki_bulgu_idleri,
        notlar=notlar,
        maske_sayac=sayac,
        uyarilar=ayristirma_uyarilari,
        atlanan=atlanan,
        ai_saglayici=ai_saglayici,
        ai_model=ai_model,
        ai_url=ai_url,
        ai_min_guc=ai_min_guc,
        ai_cagirici=ai_cagirici,
        ai_nli=ai_nli,
        nli_esik=nli_esik,
        nli_min_yon=nli_min_yon,
        nli_capraz=nli_capraz,
        berturk_acik=berturk_acik,
        berturk_model=berturk_model,
        bilge_acik=bilge_acik,
        bilge_hedef_sira=bilge_hedef_sira,
        bilge_fn=bilge_fn,
    )


def dosyalari_analiz_et(
    yollar,
    maskele_acik=True,
    ai_acik=False,
    kisi_adlari=None,
    onceki_bulgu_idleri=None,
    notlar=None,
    ai_saglayici=None,
    ai_model=None,
    ai_url=None,
    ai_min_guc="orta",
    ai_cagirici=None,
    ai_nli=False,
    nli_esik=None,
    nli_min_yon=None,
    nli_capraz=False,
    berturk_acik=False,
    berturk_model=None,
    bilge_acik=False,
    bilge_hedef_sira=None,
    bilge_fn=None,
):
    """Bir veya birden fazla .txt / .docx / .udf dosyasını ortak boru hattıyla analiz eder."""
    temiz_adlar = kisi_adlari_coz(kisi_adlari)
    sayac = {}
    atlanan = []
    uyarilar = []
    if len(yollar) == 1:
        metin, uyari = dosya_oku(yollar[0])
        if uyari:
            uyarilar.append(uyari)
        if maskele_acik:
            metin, sayac = maskele(_yorum_satirlarini_maskesiz_yap(metin), kisi_adlari=temiz_adlar)
        konusma, atlanan, ayristirma_uyarilari = metni_ayristir_uyarili(metin)
        uyarilar.extend(ayristirma_uyarilari)
    else:
        maske_harita = {}
        maske_fn = (
            lambda m: maskele(_yorum_satirlarini_maskesiz_yap(m), kisi_adlari=temiz_adlar, harita=maske_harita)
        ) if maskele_acik else None
        konusma, uyarilar, sayac = coklu_dosya_oku(yollar, maskele_fn=maske_fn)

    return konusma_analiz_et(
        konusma,
        ai_acik=ai_acik,
        onceki_bulgu_idleri=onceki_bulgu_idleri,
        notlar=notlar,
        maske_sayac=sayac,
        uyarilar=uyarilar,
        atlanan=atlanan,
        ai_saglayici=ai_saglayici,
        ai_model=ai_model,
        ai_url=ai_url,
        ai_min_guc=ai_min_guc,
        ai_cagirici=ai_cagirici,
        ai_nli=ai_nli,
        nli_esik=nli_esik,
        nli_min_yon=nli_min_yon,
        nli_capraz=nli_capraz,
        berturk_acik=berturk_acik,
        berturk_model=berturk_model,
        bilge_acik=bilge_acik,
        bilge_hedef_sira=bilge_hedef_sira,
        bilge_fn=bilge_fn,
    )
