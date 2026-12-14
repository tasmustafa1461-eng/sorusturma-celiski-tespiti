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
from on_isleme import coklu_dosya_oku, dosya_oku, tutanak_oku_ayrintili
from risk import konusmayi_tara
from sorusturma_ek import (
    bulgulari_zenginlestir,
    ifade_fark_analizi,
    varlik_iliski_ozeti,
    zamir_coz,
    zaman_bosluklari_bul,
)

SURUM = "2.0"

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


def konusma_analiz_et(
    konusma,
    ai_acik=False,
    onceki_bulgu_idleri=None,
    notlar=None,
    maske_sayac=None,
    uyarilar=None,
    atlanan=None,
):
    """Ayrıştırılmış konuşma listesini uçtan uca analiz edip yapılandırılmış sözlük döndürür."""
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


def metni_ayristir(metin, kaynak_dosya=None):
    """Hem Web hem CLI tek-dosya analizinde aynı ayrıştırma stratejisini uygular.
    Çok satırlı tutanak devam satırlarını aktif konuşmacıya bağlar; konuşmacı başlamadan
    önce gelen biçimsiz satırları `atlanan` listesinde döndürür."""
    return tutanak_oku_ayrintili(metin, kaynak_dosya=kaynak_dosya)


def analiz_et(
    metin,
    maskele_acik=True,
    ai_acik=False,
    kisi_adlari=None,
    onceki_bulgu_idleri=None,
    notlar=None,
):
    """Ham metni (tutanak / ifade) analiz edip yapılandırılmış sözlük döndürür."""
    ham_metin = metin or ""
    sayac = {}
    islenen = ham_metin
    temiz_adlar = kisi_adlari_coz(kisi_adlari)
    if maskele_acik:
        islenen, sayac = maskele(islenen, kisi_adlari=temiz_adlar)

    konusma, atlanan = metni_ayristir(islenen)

    return konusma_analiz_et(
        konusma,
        ai_acik=ai_acik,
        onceki_bulgu_idleri=onceki_bulgu_idleri,
        notlar=notlar,
        maske_sayac=sayac,
        atlanan=atlanan,
    )


def dosyalari_analiz_et(
    yollar,
    maskele_acik=True,
    ai_acik=False,
    kisi_adlari=None,
    onceki_bulgu_idleri=None,
    notlar=None,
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
            metin, sayac = maskele(metin, kisi_adlari=temiz_adlar)
        konusma, atlanan = metni_ayristir(metin)
    else:
        maske_harita = {}
        maske_fn = (lambda m: maskele(m, kisi_adlari=temiz_adlar, harita=maske_harita)) if maskele_acik else None
        konusma, uyarilar, sayac = coklu_dosya_oku(yollar, maskele_fn=maske_fn)

    return konusma_analiz_et(
        konusma,
        ai_acik=ai_acik,
        onceki_bulgu_idleri=onceki_bulgu_idleri,
        notlar=notlar,
        maske_sayac=sayac,
        uyarilar=uyarilar,
        atlanan=atlanan,
    )
