"""Çapraz ifade, Tanık↔Şüpheli, Delil↔İfade ve zaman çizelgesi analiz modülü.

`celiski.py` çekirdeğinden ayrıştırılmış soruşturma karşılaştırma katmanıdır.
Tüm kamusal fonksiyonlar geriye dönük uyumluluk için `celiski.py` üzerinden de
dışa aktarılır.
"""
from itertools import combinations
import re

import mantik
from on_isleme import kelimeler_ekli, konusmaci_anahtari, konusmaci_temel_adi, kucult
from zaman import (
    anahtar_metni,
    aralik_gun_uyumlu,
    goreliyi_sabitle,
    gun_esit,
    saat_24_norm,
    saat_aralikta_mi,
    zaman_anahtari,
    zaman_esit,
    zaman_kelimelerden,
    zaman_mirasi_uygula,
)


def _cekirdek():
    """`celiski` çekirdek modülünü döngüsel içe aktarma riski olmadan döndürür."""
    import celiski as _c
    return _c


def konusmaci_rolu(ad):
    """Konuşmacı etiketinden soruşturma rolünü döndürür: 'delil', 'şüpheli', 'tanık' veya 'genel'."""
    a = konusmaci_anahtari(ad)
    if any(k in a for k in ("delil", "bulgu", "kamera", "kgys", "hts", "pts", "baz", "rapor", "adli", "kriminal", "olay yeri", "kayıt", "kayit")):
        return "delil"
    if any(k in a for k in ("şüpheli", "supheli", "sanık", "sanik", "zanlı", "zanli", "fail")):
        return "şüpheli"
    if any(k in a for k in ("tanık", "tanik", "görgü", "gorgu", "mağdur", "magdur", "müşteki", "musteki", "şikayetçi", "sikayetci")):
        return "tanık"
    return "genel"


def _tanik_supheli_cifti_mi(ad_a, ad_b):
    return {konusmaci_rolu(ad_a), konusmaci_rolu(ad_b)} == {"tanık", "şüpheli"}


_PARANTEZ_AD = re.compile(r"\(([^)]+)\)")
_ROL_KELIMELERI = {
    "şüpheli", "supheli", "sanık", "sanik", "zanlı", "zanli", "fail",
    "tanık", "tanik", "görgü", "gorgu", "tanığı", "tanigi", "mağdur", "magdur",
    "müşteki", "musteki", "şikayetçi", "sikayetci",
}
_ROL_DISI_ETIKET = {
    "ifade", "ifadesi", "beyan", "beyanı", "beyani", "ek", "ön", "ilk", "ikinci", "son",
    "sahibi", "vekili", "avukatı", "avukati", "bir", "iki", "üç", "dört", "beş",
}


def konusmaci_adlari(ad):
    """'Şüpheli (Ahmet Yılmaz)' veya 'Şüpheli - Ahmet' etiketinden özel kişi adlarını çıkarır."""
    temiz_ad = konusmaci_temel_adi(ad or "")
    adlar = set()
    for m in _PARANTEZ_AD.finditer(temiz_ad):
        for k, _ in kelimeler_ekli(m.group(1)):
            if len(k) >= 3 and k not in _ROL_KELIMELERI and not k.isdigit():
                adlar.add(k)
    if not adlar and "-" in temiz_ad:
        sag = temiz_ad.split("-", 1)[1]
        for k, _ in kelimeler_ekli(sag):
            if len(k) >= 3 and k not in _ROL_KELIMELERI and not k.isdigit():
                adlar.add(k)
    if not adlar and "(" not in temiz_ad and "-" not in temiz_ad:
        # 'Şüpheli Ahmet' / 'Tanık Ayşe Kaya' / 'Görgü Tanığı Mehmet': rol kelimesiyle başlayan
        # boşluklu etiketlerde rol sözcüklerinden sonra kalan kelimeler kişi adıdır.
        kelimeler = [k for k, _ in kelimeler_ekli(temiz_ad)]
        if kelimeler and kelimeler[0] in _ROL_KELIMELERI:
            for k in kelimeler[1:]:
                if len(k) >= 3 and k not in _ROL_KELIMELERI and k not in _ROL_DISI_ETIKET and not k.isdigit():
                    adlar.add(k)
    return adlar


def _duyum_uygula(guc, gerekce, cumle_a, cumle_b):
    """İfadelerden biri duyumsa gücü 'düşük'e çeker ve gerekçeye not düşer."""
    c = _cekirdek()
    if c.duyum_ifadesi_mi(cumle_a) or c.duyum_ifadesi_mi(cumle_b):
        return "düşük", gerekce + " [not: duyum ifadesi]"
    return guc, gerekce


def capraz_celiskileri_bul(konusma):
    """Farklı konuşmacılar (tanık1 <-> tanık2 eşkal farkları ve şüpheli1 <-> şüpheli2 suç ortağı
    alibi/refakat çelişkileri) arasındaki tutarsızlıkları bulur.
    Tanık <-> Şüpheli ve Delil <-> İfade çiftleri kendi özel fonksiyonlarında işlenir."""
    c = _cekirdek()
    iddialar = []
    supheli_iddialar = []
    for s in konusma:
        rol = konusmaci_rolu(s["konusmaci"])
        if rol == "delil":
            continue
        anahtar = konusmaci_anahtari(s["konusmaci"])
        for iddia in c.iddialari_cikar(s["cumle"], ifade_tarihi=s.get("ifade_tarihi")):
            iddia.update(sira=s["sira"], kisi_anahtar=anahtar, kisi_adi=s["konusmaci"], cumle=s["cumle"])
            if iddia["tur"] == "eskal" or (iddia["tur"] == "durum" and iddia["anahtar"].startswith("silah:")):
                iddialar.append(iddia)
            if rol == "şüpheli":
                supheli_iddialar.append(iddia)

    sonuc, gorulen = [], set()
    for a, b in combinations(iddialar, 2):
        if a["kisi_anahtar"] == b["kisi_anahtar"]:
            continue
        if _tanik_supheli_cifti_mi(a["kisi_adi"], b["kisi_adi"]):
            continue
        if a["tur"] != b["tur"] or a["anahtar"] != b["anahtar"]:
            continue
        if not c.zaman_uyumlu(a["zaman"], b["zaman"]):
            continue
        if a["tur"] == "eskal":
            if a["deger"] == b["deger"]:
                continue
            if a["anahtar"] == "mesafe" and not c._mesafe_celisir_mi(a["deger"], b["deger"]):
                continue
            etiket = c._ESKAL_ETIKET.get(a["anahtar"], a["anahtar"])
            gerekce = f'çapraz beyan farkı ({etiket}): {a["kisi_adi"]} "{a["deger"]}", {b["kisi_adi"]} "{b["deger"]}" diyor'
            tur_ad = "capraz_eskal"
        else:
            if a["olumlu"] == b["olumlu"]:
                continue
            nesne = a["anahtar"].split(":", 1)[1]
            da = "var" if a["olumlu"] else "yok"
            db = "var" if b["olumlu"] else "yok"
            gerekce = f'çapraz beyan farkı ({nesne}): {a["kisi_adi"]} "{da}", {b["kisi_adi"]} "{db}" diyor'
            tur_ad = "capraz_durum"

        k = (a["sira"], b["sira"], a["anahtar"])
        if k in gorulen:
            continue
        gorulen.add(k)
        guc, gerekce = _duyum_uygula("yüksek", gerekce, a["cumle"], b["cumle"])
        sonuc.append({
            "konusmaci": f'{a["kisi_adi"]} ↔ {b["kisi_adi"]}',
            "tur": tur_ad,
            "guc": guc,
            "gerekce": gerekce,
            "ifade_a": {"sira": a["sira"], "konusmaci": a["kisi_adi"], "cumle": a["cumle"]},
            "ifade_b": {"sira": b["sira"], "konusmaci": b["kisi_adi"], "cumle": b["cumle"]},
        })

    # Suç ortağı (Şüpheli1 <-> Şüpheli2) birliktelik ve ortak alibi çelişkileri
    for a, b in combinations(supheli_iddialar, 2):
        if a["kisi_anahtar"] == b["kisi_anahtar"]:
            continue
        uyumlu_z = c.zaman_uyumlu(a["zaman"], b["zaman"]) or _zaman_cakismasi_var_mi(a, b)[0]
        if not uyumlu_z:
            continue
        # 1) Biri "birlikteydik / yanımdaydı", diğeri "yalnızdım / tek başımaydım"
        if a["tur"] == "refakat" and b["tur"] == "refakat" and a["olumlu"] != b["olumlu"]:
            k = (a["sira"], b["sira"], "suc_ortagi_refakat")
            if k not in gorulen:
                gorulen.add(k)
                ol, om = (a, b) if a["olumlu"] else (b, a)
                guc, gerekce = _duyum_uygula(
                    "yüksek",
                    f'suç ortağı birliktelik çelişkisi: {ol["kisi_adi"]} birlikte olduklarını söylerken {om["kisi_adi"]} yalnız olduğunu söylüyor',
                    a["cumle"], b["cumle"],
                )
                sonuc.append({
                    "konusmaci": f'{a["kisi_adi"]} ↔ {b["kisi_adi"]}',
                    "tur": "capraz_suc_ortagi",
                    "guc": guc,
                    "gerekce": gerekce,
                    "ifade_a": {"sira": a["sira"], "konusmaci": a["kisi_adi"], "cumle": a["cumle"]},
                    "ifade_b": {"sira": b["sira"], "konusmaci": b["kisi_adi"], "cumle": b["cumle"]},
                })
        # 2) Biri diğer şüphelinin adını anıp belirli bir yer belirtirken diğeri aynı saatte başka yerde/dışarı çıkmadı
        if a["tur"] == "yer" and b["tur"] == "yer":
            for iddia_1, iddia_2 in ((a, b), (b, a)):
                if not iddia_1["olumlu"]:
                    continue
                diger_adlar = konusmaci_adlari(iddia_2["kisi_adi"]) | {konusmaci_anahtari(iddia_2["kisi_adi"])}
                c1_kucuk = kucult(iddia_1["cumle"])
                if not any(ad in c1_kucuk for ad in diger_adlar if len(ad) >= 3):
                    continue
                celisti = False
                neden = ""
                if not iddia_2["olumlu"] and (iddia_2["anahtar"] == iddia_1["anahtar"] or (iddia_2.get("kaynak") == "cikmadi" and iddia_1["anahtar"] not in c.IC_MEKANLAR)):
                    celisti, neden = True, "orada olmadığını/çıkmadığını söylüyor"
                elif iddia_2["olumlu"] and iddia_2["anahtar"] != iddia_1["anahtar"]:
                    cak, zn = _zaman_cakismasi_var_mi(iddia_1, iddia_2)
                    if cak:
                        celisti, neden = True, f'{zn} "{iddia_2["anahtar"]}" konumunda olduğunu söylüyor'
                if celisti:
                    sa, sb = (a, b) if a["sira"] <= b["sira"] else (b, a)
                    k = (sa["sira"], sb["sira"], f"suc_ortagi_alibi:{iddia_1['anahtar']}")
                    if k not in gorulen:
                        gorulen.add(k)
                        guc, gerekce = _duyum_uygula(
                            "yüksek",
                            f'suç ortağı alibi çelişkisi: {iddia_1["kisi_adi"]} "{iddia_1["anahtar"]}" konumunu belirtirken {iddia_2["kisi_adi"]} {neden}',
                            sa["cumle"], sb["cumle"],
                        )
                        sonuc.append({
                            "konusmaci": f'{sa["kisi_adi"]} ↔ {sb["kisi_adi"]}',
                            "tur": "capraz_suc_ortagi_alibi",
                            "guc": guc,
                            "gerekce": gerekce,
                            "ifade_a": {"sira": sa["sira"], "konusmaci": sa["kisi_adi"], "cumle": sa["cumle"]},
                            "ifade_b": {"sira": sb["sira"], "konusmaci": sb["kisi_adi"], "cumle": sb["cumle"]},
                        })

    # Tanıklar arası ortak ortam/görüş mantık çelişkisi (ör. "yüzünü net gördüm" <-> "sokak zifiri karanlıktı")
    tanik_satirlar = [s for s in konusma if konusmaci_rolu(s["konusmaci"]) == "tanık"]
    if len(tanik_satirlar) >= 2:
        for mc in mantik.capraz_mantik_celiskileri_bul(
            tanik_satirlar,
            tanik_satirlar,
            izinli_kosullar={"gorus_net", "kar", "kamera_calisir"},
            tur_ad="capraz_mantik",
            gerekce_onek="çapraz ortam/görüş ön koşul çelişkisi",
        ):
            sa, sb = mc["ifade_a"]["sira"], mc["ifade_b"]["sira"]
            if (sa, sb, "capraz_mantik") not in gorulen:
                gorulen.add((sa, sb, "capraz_mantik"))
                sonuc.append(mc)

    sonuc.sort(key=lambda x: (x["ifade_a"]["sira"], x["ifade_b"]["sira"]))
    return sonuc


_UCUNCU_KISI_ISARET = ("onu", "şüpheli", "sanık", "zanlı", "fail", "adam", "şahs", "kişi", "onları")


def _tanik_yer_iddialari(iddia, cumle, hedef_adlar=None):
    """Tanığın cümlesinden şüpheli/olay konumunu ifade eden yer anahtarlarını çıkarır."""
    c = _cekirdek()
    if iddia["tur"] == "yer" and iddia["olumlu"] and iddia["kisi"].startswith("3"):
        return [iddia["anahtar"]]
    if iddia["tur"] == "eylem" and iddia["olumlu"] and iddia["anahtar"] in ("gör", "git", "gel", "gir", "çık", "kaç", "uğra"):
        if iddia["anahtar"] == "gör":
            c_kucuk = kucult(cumle)
            hedefler = set(_UCUNCU_KISI_ISARET) | set(hedef_adlar or ())
            if not any(i in c_kucuk for i in hedefler):
                return []
        elif not iddia["kisi"].startswith("3"):
            return []
        return sorted(b for b in iddia["baglam"] if b in c.BILINEN_MEKANLAR)
    return []


_CAPRAZ_IYELIK_RE = re.compile(r"(?:s[ıiuü]n[ıiuü]|m[ıiuü]z[ıiuü]|[ıiuü]n[ıiuü]|[ıiuü]m[ıiuü]|n[ıiuü]|m[ıiuü])$")
_CAPRAZ_YUMUSAMA = {"borc": "borç", "kitab": "kitap", "hesab": "hesap", "kağıd": "kağıt", "bıçağ": "bıçak", "sened": "senet"}
_CAPRAZ_MUSTEKI_SOZ = {"müşteki", "mağdur", "şikayetçi", "tanık", "davacı"}
_CAPRAZ_SUPHELI_OZNE = {"şüpheli", "sanık", "zanlı", "fail"}


def _capraz_baglam_norm(baglam, rol):
    """Tanık/müşteki (3. kişi) <-> şüpheli (1. kişi) eylem karşılaştırması için bağlamı normalize eder:
    iyelik farklarını ('borcunu' <-> 'borcumu') ve perspektif farklarını ('bana' <-> 'müştekiye') eşler."""
    c = _cekirdek()
    sonuc = set()
    for b in c._baglam_genislet(baglam):
        if rol == "tanık":
            if b == "alıcı:ben":
                sonuc.add("alıcı:müşteki")
                continue
            if b in _CAPRAZ_SUPHELI_OZNE:
                continue
        elif rol == "şüpheli":
            if b in _CAPRAZ_MUSTEKI_SOZ:
                sonuc.add("alıcı:müşteki")
                continue
        temiz = _CAPRAZ_IYELIK_RE.sub("", b)
        if len(temiz) >= 3:
            b = _CAPRAZ_YUMUSAMA.get(temiz, temiz)
        sonuc.add(b)
    return sonuc


def _zaman_cakismasi_var_mi(a, b, saat_tolerans_dk=0):
    """İki farklı yer iddiası aynı kesin zamanda, yakın saatte, saat aralığında veya bütün süre kapsamında çakışıyor mu?"""
    c = _cekirdek()
    za, zb = a["zaman"], b["zaman"]
    tol = (saat_tolerans_dk / 60.0) if saat_tolerans_dk > 0 else 0.0
    if za is not None and zb is not None:
        if zaman_esit(za, zb):
            return True, "aynı zaman diliminde"
    if a.get("aralik") and zb and zb[2] is not None:
        if (saat_aralikta_mi(zb[2], a["aralik"], tol=0.0)
                and aralik_gun_uyumlu(za[0] if za else None, a["aralik"], zb[0], zb[2], tol=0.0)):
            return True, "saat aralığı içinde"
    if b.get("aralik") and za and za[2] is not None:
        if (saat_aralikta_mi(za[2], b["aralik"], tol=0.0)
                and aralik_gun_uyumlu(zb[0] if zb else None, b["aralik"], za[0], za[2], tol=0.0)):
            return True, "saat aralığı içinde"
    if za is not None and zb is not None:
        if saat_tolerans_dk > 0 and za[2] is not None and zb[2] is not None:
            gun_uygun = (za[0] is None or zb[0] is None or gun_esit(za[0], zb[0]))
            if gun_uygun and abs(za[2] - zb[2]) <= tol + 1e-6:
                fark_dk = round(abs(za[2] - zb[2]) * 60)
                return True, f"yakın saatte (~{fark_dk} dk fark)"
    if (a.get("butun") or b.get("butun")) and not (a.get("cozulemeyen_gun") or b.get("cozulemeyen_gun")) and (
        c.zaman_iliskisi(zb, za, saat_tolerans_dk=saat_tolerans_dk) is not None if a.get("butun")
        else c.zaman_iliskisi(za, zb, saat_tolerans_dk=saat_tolerans_dk) is not None
    ):
        return True, "bütün süre boyunca başka yerde olma ile"
    return False, ""


def tanik_supheli_celiskileri_bul(konusma):
    """Görgü tanığı/mağdur ifadeleri ile şüpheli ifadeleri arasındaki alibi, eşkal, silah,
    refakat ve eylem çelişkilerini bulur."""
    c = _cekirdek()
    tanik_iddialar, supheli_iddialar = [], []
    supheli_ozel_adlar = set()
    for s in konusma:
        rol = konusmaci_rolu(s["konusmaci"])
        if rol not in ("tanık", "şüpheli"):
            continue
        if rol == "şüpheli":
            supheli_ozel_adlar |= konusmaci_adlari(s["konusmaci"])
        hedef = tanik_iddialar if rol == "tanık" else supheli_iddialar
        for iddia in c.iddialari_cikar(s["cumle"], ifade_tarihi=s.get("ifade_tarihi")):
            iddia.update(sira=s["sira"], kisi_adi=s["konusmaci"], cumle=s["cumle"])
            hedef.append(iddia)

    if not tanik_iddialar or not supheli_iddialar:
        return []

    sonuc, gorulen = [], set()

    def ekle(t, s, tur_ad, guc, gerekce, anahtar_id):
        a, b = (t, s) if t["sira"] <= s["sira"] else (s, t)
        k = (a["sira"], b["sira"], anahtar_id)
        if k in gorulen:
            return
        gorulen.add(k)
        guc, gerekce = _duyum_uygula(guc, gerekce, t["cumle"], s["cumle"])
        sonuc.append({
            "konusmaci": f'{t["kisi_adi"]} ↔ {s["kisi_adi"]}',
            "tur": tur_ad,
            "guc": guc,
            "gerekce": gerekce,
            "ifade_a": {"sira": a["sira"], "konusmaci": a["kisi_adi"], "cumle": a["cumle"]},
            "ifade_b": {"sira": b["sira"], "konusmaci": b["kisi_adi"], "cumle": b["cumle"]},
        })

    for t in tanik_iddialar:
        t_yerler = _tanik_yer_iddialari(t, t["cumle"], hedef_adlar=supheli_ozel_adlar)
        for s in supheli_iddialar:
            uyumlu_zaman = (
                c.zaman_uyumlu(t["zaman"], s["zaman"], saat_tolerans_dk=c.SAAT_TOLERANS_DK)
                or _zaman_cakismasi_var_mi(t, s, saat_tolerans_dk=c.SAAT_TOLERANS_DK)[0]
            )

            # 1) Eşkal farkı (maske, araç türü/rengi, kişi sayısı, para tutarı)
            eskal_eslesir = (
                t["tur"] == "eskal" and s["tur"] == "eskal"
                and (t["anahtar"] == s["anahtar"] or (t["anahtar"].startswith("tutar:") and s["anahtar"].startswith("tutar:")))
            )
            if eskal_eslesir:
                if t["deger"] != s["deger"] and uyumlu_zaman:
                    etiket = c._ESKAL_ETIKET.get(t["anahtar"], t["anahtar"])
                    anahtar_e = "tutar" if t["anahtar"].startswith("tutar:") else t["anahtar"]
                    ekle(t, s, "tanik_supheli_eskal", "yüksek",
                         f'tanık-şüpheli farkı ({etiket}): {t["kisi_adi"]} "{t["deger"]}", {s["kisi_adi"]} "{s["deger"]}" diyor',
                         f'eskal:{anahtar_e}')

            # 2) Silah / bıçak varlığı
            if (t["tur"] == "durum" and s["tur"] == "durum"
                    and t["anahtar"].startswith("silah:") and t["anahtar"] == s["anahtar"]):
                if t["olumlu"] != s["olumlu"] and uyumlu_zaman:
                    nesne = t["anahtar"].split(":", 1)[1]
                    dt = "var" if t["olumlu"] else "yok"
                    ds = "var" if s["olumlu"] else "yok"
                    ekle(t, s, "tanik_supheli_durum", "yüksek",
                         f'tanık-şüpheli farkı ({nesne}): {t["kisi_adi"]} "{dt}", {s["kisi_adi"]} "{ds}" diyor',
                         t["anahtar"])

            # 3) Yalnızlık / kişi sayısı çelişkisi (şüpheli "yalnızdım", tanık "2+ kişiydiler")
            if (t["tur"] == "eskal" and t["anahtar"] == "kisi_sayisi" and int(t["deger"]) >= 2
                    and s["tur"] == "refakat" and not s["olumlu"] and uyumlu_zaman):
                ekle(t, s, "tanik_supheli_refakat", "yüksek",
                     f'tanık-şüpheli farkı (refakat): {t["kisi_adi"]} "{t["deger"]} kişi" derken {s["kisi_adi"]} yalnız olduğunu söylüyor',
                     "refakat:kisi_sayisi")

            # 4) Alibi / Mekân çelişkisi (aynı cümle çifti + aynı konum için tek kart)
            if t_yerler and s["tur"] == "yer" and s["kisi"] in ("1t", "1ç"):
                for yer_t in t_yerler:
                    if not s["olumlu"]:
                        zk = c.zaman_iliskisi(
                            t["zaman"], s["zaman"],
                            saat_tolerans_dk=c.SAAT_TOLERANS_DK,
                            olumsuz_aralik=s.get("aralik"),
                        )
                        if zk is None:
                            continue
                        if s["anahtar"] == yer_t:
                            ekle(t, s, "tanik_supheli_alibi", "yüksek",
                                 f'alibi çelişkisi: {t["kisi_adi"]} "{yer_t}" konumunu belirtirken {s["kisi_adi"]} orada olmadığını/gitmediğini söylüyor',
                                 f"alibi:{yer_t}")
                        elif s.get("kaynak") == "cikmadi" and yer_t not in c.IC_MEKANLAR:
                            ekle(t, s, "tanik_supheli_alibi", "yüksek",
                                 f'alibi çelişkisi: {t["kisi_adi"]} "{yer_t}" konumunu belirtirken {s["kisi_adi"]} dışarı/evden çıkmadığını söylüyor',
                                 f"alibi:{yer_t}")
                    elif s["anahtar"] != yer_t:
                        cakisir, neden = _zaman_cakismasi_var_mi(t, s, saat_tolerans_dk=c.SAAT_TOLERANS_DK)
                        if cakisir:
                            ekle(t, s, "tanik_supheli_alibi", "yüksek",
                                 f'alibi çelişkisi ({neden}): {t["kisi_adi"]} "{yer_t}" konumunu belirtirken {s["kisi_adi"]} "{s["anahtar"]}" konumunda olduğunu söylüyor',
                                 f"alibi:{yer_t}")

            # 5) Eylem çelişkisi (tanık/müşteki 3. kişi <-> şüpheli 1. kişi, her iki yön)
            if (t["tur"] == "eylem" and s["tur"] == "eylem"
                    and t["olumlu"] != s["olumlu"]
                    and t["kisi"].startswith("3") and s["kisi"] in ("1t", "1ç")):
                olumlu_id, olumsuz_id = (t, s) if t["olumlu"] else (s, t)
                zk = c.zaman_iliskisi(
                    olumlu_id["zaman"], olumsuz_id["zaman"],
                    saat_tolerans_dk=c.SAAT_TOLERANS_DK,
                    olumsuz_aralik=olumsuz_id.get("aralik"),
                )
                if zk is not None and c.kip_uyumlu(olumlu_id, olumsuz_id):
                    bt = _capraz_baglam_norm(t["baglam"], "tanık")
                    bs = _capraz_baglam_norm(s["baglam"], "şüpheli")
                    bol, bom = (bt, bs) if t["olumlu"] else (bs, bt)
                    if c._eylem_eslesir(olumlu_id["anahtar"], olumsuz_id["anahtar"], bol, bom):
                        ortak = bol & bom
                        evrensel = olumsuz_id.get("evrensel", False)
                        if (ortak or evrensel) and not (bom - bol):
                            guc = "yüksek" if zk == "eşit" else "orta"
                            detay = f' ({", ".join(sorted(ortak))})' if ortak else ""
                            ekle(t, s, "tanik_supheli_eylem", guc,
                                 f'eylem çelişkisi: {t["kisi_adi"]} ve {s["kisi_adi"]} "{t["anahtar"]}"{detay} eyleminde çelişiyor',
                                 f'eylem:{t["anahtar"]}')

            # 6) Para alımı çelişkisi (Müşteki "4.500 TL aldı" <-> Şüpheli "para almadım")
            if (t["tur"] == "durum" and s["tur"] == "durum"
                    and t["anahtar"] == "para_alimi" and s["anahtar"] == "para_alimi"
                    and t["olumlu"] != s["olumlu"]):
                sa_p, sb_p = (t["sira"], s["sira"]) if t["sira"] <= s["sira"] else (s["sira"], t["sira"])
                if (sa_p, sb_p, "eylem:al") not in gorulen and uyumlu_zaman:
                    dt = "para alındığını" if t["olumlu"] else "para alınmadığını"
                    ds = "para aldığını" if s["olumlu"] else "para almadığını"
                    ekle(t, s, "tanik_supheli_durum", "yüksek",
                         f'tanık-şüpheli farkı (para): {t["kisi_adi"]} {dt} belirtirken {s["kisi_adi"]} {ds} söylüyor',
                         "eylem:al")

            # 7) Borç varlığı çelişkisi (Müşteki "100.000 TL borcu var" <-> Şüpheli "hiçbir borcum yok")
            if (t["tur"] == "varlik" and s["tur"] == "varlik"
                    and t["anahtar"] == "borç" and s["anahtar"] == "borç"
                    and t["olumlu"] != s["olumlu"] and uyumlu_zaman):
                dt = "borcu olduğunu" if t["olumlu"] else "borcu olmadığını"
                ds = "borcu olduğunu" if s["olumlu"] else "borcu olmadığını"
                ekle(t, s, "tanik_supheli_durum", "yüksek",
                     f'tanık-şüpheli farkı (borç): {t["kisi_adi"]} {dt} belirtirken {s["kisi_adi"]} {ds} söylüyor',
                     "durum:borç")

    sonuc.sort(key=lambda x: (x["ifade_a"]["sira"], x["ifade_b"]["sira"]))
    return sonuc


def _delil_yerleri_cikar(cumle):
    """Maddi delil/bulgu cümlesinden bilinen mekân veya şehir/yer adlarını çıkarır."""
    c = _cekirdek()
    yerler = set()
    for k, _ in kelimeler_ekli(c._tutanak_norm(cumle)):
        mk = c._mekan_koku(k)
        if not mk:
            m_ek = re.search(r"(da|de|ta|te)y(?:d[ıiuü]|m[ıiuü]ş)$", k)
            if m_ek:
                mk = c._mekan_koku(k[: m_ek.start() + 2])
        if mk:
            yerler.add(mk)
    return sorted(yerler)


def delil_celiskileri_bul(konusma):
    """Maddi delil/bulgu kayıtları (Kamera, PTS, HTS, Kriminal, Olay Yeri) ile
    şüpheli veya tanık ifadeleri arasındaki alibi, eşkal, silah ve refakat çelişkilerini bulur."""
    c = _cekirdek()
    delil_satirlar, ifade_iddialar = [], []
    for s in konusma:
        rol = konusmaci_rolu(s["konusmaci"])
        ifade_tarihi = s.get("ifade_tarihi")
        iddialar = c.iddialari_cikar(s["cumle"], ifade_tarihi=ifade_tarihi)
        if rol == "delil":
            c_kucuk = kucult(c._tutanak_norm(s["cumle"]))
            saat_noktali = c._saat_noktali_bul(c_kucuk)
            saat_aralik = c._saat_araligi_bul(c_kucuk)
            z = zaman_anahtari(zaman_kelimelerden([k for k, _ in kelimeler_ekli(c_kucuk)]))
            if saat_noktali is not None:
                dilim_k = z[1] if z else None
                saat_norm = saat_24_norm(saat_noktali, dilim_k)
                z = (z[0], dilim_k, saat_norm) if z else (None, None, saat_norm)
            if ifade_tarihi and z is not None:
                z = goreliyi_sabitle(z, ifade_tarihi)
            delil_satirlar.append({
                "sira": s["sira"],
                "kisi_adi": s["konusmaci"],
                "cumle": s["cumle"],
                "zaman": z,
                "aralik": saat_aralik,
                "butun": False,
                "yerler": _delil_yerleri_cikar(s["cumle"]),
                "iddialar": iddialar,
            })
        elif rol in ("şüpheli", "tanık"):
            for iddia in iddialar:
                iddia.update(sira=s["sira"], kisi_adi=s["konusmaci"], cumle=s["cumle"], rol=rol)
                ifade_iddialar.append(iddia)

    if not delil_satirlar or not ifade_iddialar:
        return []

    sonuc, gorulen = [], set()

    def ekle(d_satir, f_iddia, tur_ad, guc, gerekce, anahtar_id):
        a = {"sira": d_satir["sira"], "konusmaci": d_satir["kisi_adi"], "cumle": d_satir["cumle"]}
        b = {"sira": f_iddia["sira"], "konusmaci": f_iddia["kisi_adi"], "cumle": f_iddia["cumle"]}
        if a["sira"] > b["sira"]:
            a, b = b, a
        k = (a["sira"], b["sira"], anahtar_id)
        if k in gorulen:
            return
        gorulen.add(k)
        guc, gerekce = _duyum_uygula(guc, gerekce, d_satir["cumle"], f_iddia["cumle"])
        sonuc.append({
            "konusmaci": f'{d_satir["kisi_adi"]} ↔ {f_iddia["kisi_adi"]}',
            "tur": tur_ad,
            "guc": guc,
            "gerekce": gerekce,
            "ifade_a": a,
            "ifade_b": b,
        })

    for d in delil_satirlar:
        for f in ifade_iddialar:
            # 1) Delil <-> Şüpheli alibi / konum çelişkisi (saat toleranslı, aynı konum için tek kart)
            if d["yerler"] and f["rol"] == "şüpheli" and f["tur"] == "yer" and f["kisi"] in ("1t", "1ç"):
                for yer_d in d["yerler"]:
                    if not f["olumlu"]:
                        zk = c.zaman_iliskisi(
                            d["zaman"], f["zaman"],
                            saat_tolerans_dk=c.SAAT_TOLERANS_DK,
                            olumsuz_aralik=f.get("aralik"),
                        )
                        if zk is None:
                            continue
                        if f["anahtar"] == yer_d:
                            ekle(d, f, "delil_ifade_alibi", "yüksek",
                                 f'delil-alibi çelişkisi: {d["kisi_adi"]} "{yer_d}" konumunu kaydederken {f["kisi_adi"]} orada olmadığını söylüyor',
                                 f"delil_alibi:{yer_d}")
                        elif f.get("kaynak") == "cikmadi" and yer_d not in c.IC_MEKANLAR:
                            ekle(d, f, "delil_ifade_alibi", "yüksek",
                                 f'delil-alibi çelişkisi: {d["kisi_adi"]} "{yer_d}" konumunu kaydederken {f["kisi_adi"]} dışarı/evden çıkmadığını söylüyor',
                                 f"delil_alibi:{yer_d}")
                    elif f["anahtar"] != yer_d:
                        cakisir, neden = _zaman_cakismasi_var_mi(d, f, saat_tolerans_dk=c.SAAT_TOLERANS_DK)
                        if cakisir:
                            ekle(d, f, "delil_ifade_alibi", "yüksek",
                                 f'delil-alibi çelişkisi ({neden}): {d["kisi_adi"]} "{yer_d}" konumunu kaydederken {f["kisi_adi"]} "{f["anahtar"]}" konumunda olduğunu söylüyor',
                                 f"delil_alibi:{yer_d}")

            # 2) Delil <-> İfade eşkal, silah ve refakat çelişkisi
            for di in d["iddialar"]:
                uyumlu_zaman = (
                    c.zaman_uyumlu(di["zaman"], f["zaman"], saat_tolerans_dk=c.SAAT_TOLERANS_DK)
                    or _zaman_cakismasi_var_mi(di, f, saat_tolerans_dk=c.SAAT_TOLERANS_DK)[0]
                )
                if not uyumlu_zaman:
                    continue
                if di["tur"] == "eskal" and f["tur"] == "eskal" and di["anahtar"] == f["anahtar"] and di["deger"] != f["deger"]:
                    etiket = c._ESKAL_ETIKET.get(di["anahtar"], di["anahtar"])
                    ekle(d, f, "delil_ifade_eskal", "yüksek",
                         f'delil-ifade farkı ({etiket}): {d["kisi_adi"]} "{di["deger"]}", {f["kisi_adi"]} "{f["deger"]}" diyor',
                         f'delil_eskal:{di["anahtar"]}')
                if (di["tur"] == "durum" and f["tur"] == "durum"
                        and di["anahtar"].startswith("silah:") and f["anahtar"].startswith("silah:")
                        and c._silah_anahtar_eslesir(di["anahtar"], di["olumlu"], f["anahtar"], f["olumlu"])
                        and di["olumlu"] != f["olumlu"]):
                    nesne = di["anahtar"].split(":", 1)[1]
                    dd = "var" if di["olumlu"] else "yok"
                    df = "var" if f["olumlu"] else "yok"
                    ekle(d, f, "delil_ifade_durum", "yüksek",
                         f'delil-ifade farkı ({nesne}): {d["kisi_adi"]} "{dd}", {f["kisi_adi"]} "{df}" diyor',
                         f'delil_{di["anahtar"]}')
                if (di["tur"] == "eskal" and di["anahtar"] == "kisi_sayisi" and int(di["deger"]) >= 2
                        and f["tur"] == "refakat" and not f["olumlu"]):
                    ekle(d, f, "delil_ifade_refakat", "yüksek",
                         f'delil-ifade farkı (refakat): {d["kisi_adi"]} "{di["deger"]} kişi" tespit ederken {f["kisi_adi"]} yalnız olduğunu söylüyor',
                         "delil_refakat:kisi_sayisi")

    # 3) Delil <-> Şüpheli sembolik mantık ön-koşul çelişkisi (ör. HTS araması <-> telefon kapalıydı)
    supheli_satirlar = [s for s in konusma if konusmaci_rolu(s["konusmaci"]) == "şüpheli"]
    for mc in mantik.capraz_mantik_celiskileri_bul(delil_satirlar, supheli_satirlar):
        sa, sb = mc["ifade_a"]["sira"], mc["ifade_b"]["sira"]
        if (sa, sb, "delil_mantik") not in gorulen:
            gorulen.add((sa, sb, "delil_mantik"))
            sonuc.append(mc)

    # 4) Delil <-> İfade genel finansal transfer, tutar/para birimi ve telefon görüşmesi çelişkileri
    ifade_satirlar_tum = []
    for s in konusma:
        rol_s = konusmaci_rolu(s["konusmaci"])
        if rol_s in ("şüpheli", "tanık", "müşteki", "mağdur"):
            ifade_satirlar_tum.append({
                "sira": s["sira"],
                "kisi_adi": s["konusmaci"],
                "cumle": s["cumle"],
                "zaman": None,
                "aralik": None,
                "butun": False,
                "rol": rol_s,
            })
    _ek_delil_ifade_bul(c, delil_satirlar, ifade_satirlar_tum, ekle)

    sonuc.sort(key=lambda x: (x["ifade_a"]["sira"], x["ifade_b"]["sira"]))
    return sonuc


_DELIL_TRANSFER_VAR_RE = re.compile(
    r"\b(?:transfer\s+edildi\w*|havale\s+edildi\w*|eft\s+yapıldı\w*|para\s+transferi\s+yapıldı\w*|"
    r"havale\s+yapıldı\w*|ödeme\s+yapıldı\w*|aktarıldı\w*)\b"
)
_IFADE_TRANSFER_YOK_RE = re.compile(
    r"\b(?:(?:para\s+)?transferi?\s+yapmadım|havale\s+yapmadım|eft\s+yapmadım|"
    r"para\s+göndermedim|havale\s+göndermedim|eft\s+göndermedim|"
    r"(?:tl|lira|dolar|usd|euro|avro|eur|sterlin|gbp)\s+göndermedim)\b"
)
_DELIL_GORUSME_VAR_RE = re.compile(
    r"\b(?:telefon\s+görüşmesi|sesli\s+görüşme|görüşme\s+gerçekleşti\w*|arama\s+kaydı)\b"
)
_IFADE_GORUSME_YOK_RE = re.compile(
    r"\b(?:(?:hiç\s+)?görüşmedim|telefonla\s+görüşmedim|görüşmem\s+olmadı|hiç\s+aramadım)\b"
)
_ODEME_BAGLAM_RE = re.compile(
    r"\b(?:eft|havale|transfer|ödeme\w*|ödedi\w*|ödemedi\w*|gönderdi\w*|yaptım|yapıldı\w*)\b"
)
_PARA_BIRIM_RE = re.compile(r"\b(tl|lira|türk lirası|dolar|usd|euro|avro|eur|sterlin|gbp)\b")
_PARA_BIRIM_NORM = {
    "tl": "tl", "lira": "tl", "türk lirası": "tl",
    "dolar": "dolar", "usd": "dolar",
    "euro": "euro", "avro": "euro", "eur": "euro",
    "sterlin": "sterlin", "gbp": "sterlin",
}


def _ek_delil_ifade_bul(c, delil_veri, ifade_veri, ekle):
    """Delil kayıtları ile şüpheli/müşteki/tanık beyanları arasındaki yüksek kesinlikli
    finansal transfer, ödeme tutarı/para birimi ve telefon görüşmesi çelişkilerini bulur."""
    from odeme import odeme_bilgisi
    from on_isleme import kucult

    for d in delil_veri:
        cd = kucult(d["cumle"])
        d_transfer = bool(_DELIL_TRANSFER_VAR_RE.search(cd))
        d_gorusme = bool(_DELIL_GORUSME_VAR_RE.search(cd))
        d_odeme = odeme_bilgisi(cd) if _ODEME_BAGLAM_RE.search(cd) else None
        if not (d_transfer or d_gorusme or d_odeme):
            continue
        d_birimler = {_PARA_BIRIM_NORM[m.group(1)] for m in _PARA_BIRIM_RE.finditer(cd)}

        for f in ifade_veri:
            if not _zaman_cakismasi_var_mi(d, f, saat_tolerans_dk=c.SAAT_TOLERANS_DK)[0]:
                # Birinde tarih/saat varsa ve çakışmıyorsa atla; ikisinde de yoksa devam et
                if d.get("zaman") is not None and f.get("zaman") is not None:
                    if not c.zaman_uyumlu(d["zaman"], f["zaman"], saat_tolerans_dk=c.SAAT_TOLERANS_DK):
                        continue
            cf = kucult(f["cumle"])

            # 1) Delil transfer/EFT/havale <-> ifade inkârı (aynı para birimi veya genel inkâr)
            if d_transfer:
                m_ink = _IFADE_TRANSFER_YOK_RE.search(cf)
                if m_ink:
                    m_birim = _PARA_BIRIM_RE.search(m_ink.group(0))
                    ink_birim = _PARA_BIRIM_NORM[m_birim.group(1)] if m_birim else None
                    if not ink_birim or not d_birimler or ink_birim in d_birimler:
                        ekle(d, f, "delil_ifade_eylem", "yüksek",
                             f'delil-ifade çelişkisi (transfer): {d["kisi_adi"]} para transferi/EFT kaydederken {f["kisi_adi"]} göndermediğini söylüyor',
                             "delil_transfer")

            # 2) Delil telefon görüşmesi/HTS <-> ifade görüşmeme inkârı
            if d_gorusme and _IFADE_GORUSME_YOK_RE.search(cf):
                ekle(d, f, "delil_ifade_eylem", "yüksek",
                     f'delil-ifade çelişkisi (telefon görüşmesi): {d["kisi_adi"]} görüşme kaydı gösterirken {f["kisi_adi"]} görüşmediğini söylüyor',
                     "delil_gorusme")

            # 3) Delil ödeme tutarı / para birimi <-> ifade farklı tutar veya para birimi
            if d_odeme and _ODEME_BAGLAM_RE.search(cf):
                f_odeme = odeme_bilgisi(cf)
                if f_odeme and d_odeme["deger"] != f_odeme["deger"]:
                    if d_odeme["birim"] != f_odeme["birim"]:
                        ekle(d, f, "delil_ifade_eskal", "yüksek",
                             f'delil-ifade farkı (para birimi): {d["kisi_adi"]} "{d_odeme["deger"]}", {f["kisi_adi"]} "{f_odeme["deger"]}" diyor',
                             "delil_odeme_birim")
                    else:
                        ekle(d, f, "delil_ifade_eskal", "orta",
                             f'delil-ifade farkı (tutar): {d["kisi_adi"]} "{d_odeme["deger"]}", {f["kisi_adi"]} "{f_odeme["deger"]}" diyor',
                             "delil_odeme_tutar")


def _saat_bicimle(deger):
    """Ondalıklı saati kayan nokta kırpması olmadan HH:MM biçimine çevirir."""
    toplam_dk = int(round(deger * 60))
    return f"{toplam_dk // 60:02d}:{toplam_dk % 60:02d}"


def zaman_cizelgesi_olustur(konusma):
    """Konuşma ve delil kayıtlarından saat/zaman bilgisi taşıyan satırları kronolojik sıralar."""
    c = _cekirdek()
    konusma_mirasli, _ = zaman_mirasi_uygula(konusma)
    orijinal_harita = {s["sira"]: s["cumle"] for s in konusma}
    kayitlar = []
    for s in konusma_mirasli:
        c_kucuk = kucult(c._tutanak_norm(s["cumle"]))
        saat = c._saat_noktali_bul(c_kucuk)
        aralik = c._saat_araligi_bul(c_kucuk)
        z = zaman_anahtari(zaman_kelimelerden([k for k, _ in kelimeler_ekli(c_kucuk)]))
        if saat is None and aralik is None and z is None:
            continue
        if aralik is not None:
            saat_metin = f"{_saat_bicimle(aralik[0])}-{_saat_bicimle(aralik[1])}"
            sira_saat = aralik[0]
        elif saat is not None:
            saat_metin = _saat_bicimle(saat)
            sira_saat = saat
        else:
            saat_metin = anahtar_metni(z)
            sira_saat = 99.0
        kayitlar.append({
            "sira": s["sira"],
            "rol": konusmaci_rolu(s["konusmaci"]),
            "konusmaci": s["konusmaci"],
            "zaman_metni": saat_metin,
            "sira_saat": sira_saat,
            "cumle": orijinal_harita.get(s["sira"], s["cumle"]),
            "kaynak_dosya": s.get("kaynak_dosya"),
            "ifade_tarihi": s.get("ifade_tarihi"),
            **({"zaman_miras": s["zaman_miras"]} if s.get("zaman_miras") else {}),
        })
    kayitlar.sort(key=lambda x: (x.get("ifade_tarihi") or "", x["sira_saat"], x["sira"]))
    return kayitlar


_TARIH_SATIR_RE = re.compile(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b|\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
_SAAT_NOKTA_RE = re.compile(r"\bsaat\s*(\d{1,2})[:.](\d{2})\b|\b([01]?\d|2[0-3]):([0-5]\d)\b")
_ALINTI_RE = re.compile(r'["“”][^"“”]{2,160}["“”]')
_HIPOTETIK_RE = re.compile(r"\b(?:eğer|şayet)\b[^.,;!?]{0,80}\b\w*(?:saydı|seydi|saydım|seydim|sam|sem)\w*\b")


def _satir_tarihi(metin):
    """Cümledeki açık tarih(ler)i ISO YYYY-MM-DD kümesi olarak döndürür."""
    tarihler = set()
    for m in _TARIH_SATIR_RE.finditer(metin or ""):
        if m.group(1):
            g, a, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        else:
            y, a, g = int(m.group(4)), int(m.group(5)), int(m.group(6))
        if 1 <= a <= 12 and 1 <= g <= 31:
            tarihler.add(f"{y:04d}-{a:02d}-{g:02d}")
    return tarihler


def _satir_saatleri_dk(metin):
    """Cümledeki açık saatleri dakika cinsinden döndürür (ör. 23:45 -> 1425)."""
    sonuc = []
    for m in _SAAT_NOKTA_RE.finditer(metin or ""):
        s = int(m.group(1) if m.group(1) is not None else m.group(3))
        dk = int(m.group(2) if m.group(2) is not None else m.group(4))
        if 0 <= s <= 23 and 0 <= dk <= 59:
            sonuc.append(s * 60 + dk)
    return sonuc


def _farkli_acik_tarih_mi(cumle_a, cumle_b):
    """İki cümlede de açık tarih varsa ve hiç ortak tarih yoksa True döner."""
    ta = _satir_tarihi(cumle_a)
    tb = _satir_tarihi(cumle_b)
    return bool(ta and tb and not (ta & tb))


def _analiz_temiz_metin(cumle):
    """Tırnak içi aktarılan sözleri temizleyip küçük harfe çevirir (yanlış alarmı önler)."""
    temiz = _ALINTI_RE.sub(" ", cumle or "")
    return kucult(temiz)


# --- Yüksek kesinlikli genel soruşturma semantik desenleri (v2.4) ---
_ALKOL_YOK_RE = re.compile(r"\b(?:alkol\s+almadım|alkol\s+kullanmadım|içki\s+içmedim|alkollü\s+değildim)\b")
_ALKOL_VAR_RE = re.compile(r"\b\d+[.,]\d+\s*promil\b|\balkollü\s+olduğu\s+tespit\b|\bkan(?:ında)?\s+alkol\s+tespit\b")

_KAPI_SAGLAM_RE = re.compile(r"\b(?:içeriden\s+kilitliydi|kilitliydi|kilit\s+sağlamdı|kilidi\s+sağlamdı|kapı\s+kilitliydi)\b")
_KAPI_KIRIK_RE = re.compile(r"\b(?:kilit\s+göbeği\w*|kilidin\w*|kapı\w*)\s+[^.]{0,35}(?:kırıldığ\w*|kırık\w*|zorlanarak|zorlandığ\w*|açık\s+vaziyette)\b|\bkapının\s+açık\s+vaziyette\b")

_TEMAS_YOK_RE = re.compile(r"\b(?:el\s+kaldırmadım|fiziksel\s+temas\s+olmadı|vurmadım|darp\s+etmedim|dokunmadım)\b")
_TEMAS_VAR_IFADE_RE = re.compile(r"\b(?:ittim|vurdum|tokat\s+attım|yumruk\s+attım|darp\s+ettim|tekme\s+attım|saçını\s+çektim)\b")
_TEMAS_VAR_DELIL_RE = re.compile(r"\b(?:ekimoz|künt\s+travma\w*|morluk|sıyrık|darp\s+cebir|lasere|kırık\s+tespit|hematom)\b")

_SURUCU_DEGIL_RE = re.compile(r"\b(?:direksiyonda\s+ben\s+değildim|sürücü\s+ben\s+değildim|aracı\s+(?:ben\s+)?kullanmıyordum|arka\s+koltukta\s+(?:uyuyordum|oturuyordum)|yolcu\s+koltuğundaydım)\b")
_SURUCU_VAR_RE = re.compile(r"\b(?:sürücü\s+koltuğunda|sürücü\s+kapısından|direksiyon\s+başında|direksiyondaydı|aracı\s+kullanıyordu|şoför\s+koltuğunda)\b")

_TANIMA_YOK_RE = re.compile(r"\b(?:hayatımda\s+ilk\s+kez\s+(?:burada\s+)?gördüm|kesinlikle\s+tanımıyorum|hiç\s+tanımıyorum|tanımıyorum)\b")
_TANIMA_VAR_RE = re.compile(r"\b(?:simaen\s+tanırım|tanırım|tanıyorum|ticari\s+ilişkimiz\s+var|arkadaşım|iş\s+arkadaşım|komşum|akrabam)\b")

_YER_GITMEDIM_RE = re.compile(r"\b([a-zçğıöşü]{3,25})\s+(?:ilçesine|mahallesine|caddesine|semtine|bölgesine|şehrine|iline)\b[^.]{0,30}\bgitmedim\b")
_EV_GIRMEDIM_RE = re.compile(r"\b(?:evine|dairesine|iş\s*yerine|ofisine)\b[^.]{0,30}\b(?:hiç\s+)?(?:gitmedim|girmedim)\b")
_EV_GIRDIM_RE = re.compile(r"\b(?:evine|dairesine|iş\s*yerine|ofisine)\s+(?:girip|girdim|gittim)\b|\b(?:eve|daireye|içeri)\s+(?:girip|girdim)\b")

_ZARF_DOKUNMADIM_RE = re.compile(r"\b(zarf\w*|cüzdan\w*|kasa\w*|paket\w*|çanta\w*|telefon\w*)\s+(?:da\s+|de\s+)?(?:hiç\s+)?(?:dokunmadım|almadım|açmadım)\b")
_ZARF_ALDIM_RE = re.compile(r"\b(zarf\w*|cüzdan\w*|kasa\w*|paket\w*|çanta\w*|telefon\w*)\s+(?:emanet\s+(?:olarak\s+)?)?(?:aldım|açtım|cebe\s+attım)\b")

_DIJITAL_YOK_RE = re.compile(r"\b(?:kimseye\s+mesaj\s+atmadım|mesaj\s+atmadım|arama\s+yapmadım|uygulamaya\s+giriş\s+yapmadım|telefonumu\s+(?:[^.]{0,20}\s+)?kaybettim)\b")
_DIJITAL_VAR_RE = re.compile(r"\b(?:whatsapp\s+mesajı|mesaj\w*\s+gönderildiği|arama\s+kaydı|yönetim\s+panelinden\s+[^.]{0,40}onay\s+verildiği|giriş\s+yapıldığı|kendi\s+telefon\s+imei)\b")

_KRIPTO_YOK_RE = re.compile(r"\bkripto\s+cüzdanım\w*\s+(?:da\s+)?(?:hiç\s+)?(?:olmadı|yok|yoktu)\b")
_KRIPTO_VAR_RE = re.compile(r"\baktif\s+(?:bir\s+)?kripto\s+(?:borsası\s+)?hesab\w*\b|\bkripto\s+cüzdanı\s+(?:tespit|mevcut)\b")

_EVDE_UYU_RE = re.compile(r"\b(?:evimde|evde|yatağımda|ikametimde)\b[^.]{0,30}\b(?:uyuyordum|oturuyordum|birlikteydim|kaldım)\b|\bdışarı\s+hiç\s+çıkmadım\b")
_DISARI_YER_RE = re.compile(r"\b(?:akaryakıt\s+istasyonu\w*|istasyonu\w*|market(?:ine|te|e)|bulvarı\w*|caddesi\w*|kafe\w*|restoran\w*|park\w*|banka\w*)\b")

_GENEL_ARAC_KOK_RE = re.compile(r"^(zarf|cüzdan|kasa|paket|çanta|telefon)")

# --- Örtük anlamsal / dünya bilgisi çelişki desenleri (v2.4.1) ---
_UZUV_KISIT_RE = re.compile(
    r"\b(?:(sağ|sol)\s+)?(kolum|elim|bacağım|ayağım)\b[^.]{0,60}\b(?:alçıda|kırık|felçli|sargılı|oynatamıyorum|tutamıyorum|kullanamıyorum|yürüyemiyorum)\b"
)
_UZUV_EYLEM_RE = re.compile(
    r"\b(?:(sağ|sol)\s+)?(elimle|elimi|kolumla|bacağımla|ayağımla)\b[^.]{0,50}\b(?:imzaladım|imzalayıp|yazdım|taşıdım|kaldırdım|vurdum|tuttum|kullandım|koştum|yürüdüm)\b"
)
_KAP_ACMADIM_RE = re.compile(
    r"\b(zarf|kutu|paket|çanta|klasör|kasa|dosya|mektup)\w*\b[^.]{0,50}\b(?:açmadım|içine\s+bakmadım|bakmadım|dokunmadım|incelemedim)\b"
)
_KAP_ICERIK_RE = re.compile(
    r"\b(zarf|kutu|paket|çanta|klasör|kasa|dosya|mektup)\w*\s+(?:içindeki|içinden|içinde)\b[^.]{0,90}\b(?:mürekkep\w*|kâğıd\w*|kağıd\w*|kaşe\w*|yazıldığ\w*|yazı\w*|mavi|kırmızı|siyah|yeşil|sarı|imza\w*|not\w*|rakam\w*|fark\s+ettim|gördüm|okudum)\b"
)
_YABANCI_DIL_RE = r"(ingilizce|almanca|fransızca|arapça|rusça|ispanyolca|italyanca|farsça|yunanca|japonca|çince|korece)"
_DIL_BILMEM_RE = re.compile(
    rf"\b{_YABANCI_DIL_RE}\b[^.]{{0,40}}\b(?:bilmiyorum|okuyamam|anlamam|okuyup\s+anlayamam|konuşamam)\b"
)
_DIL_OKU_RE = re.compile(
    rf"\b{_YABANCI_DIL_RE}\b[^.]{{0,65}}\b(?:okudum|anladım|değerlendirdim|yorumladım|onaylamadım|inceledim|cevapladım)\b"
)
_CEVIRI_DESTEK_RE = re.compile(
    r"\b(?:çeviri\s+uygulaması\s+(?:kullandım|ile)|tercüman\s+(?:okudu|çevirdi)|biri\s+çevirdi|google\s+translate\s+ile)\b"
)
_HAVA_YAGIS_RE = re.compile(
    r"\b(?:sağanak\s+yağmur|şiddetli\s+yağmur|yağmur\s+yağıyordu|yağmur\s+vardı|sırılsıklam|şemsiye\s+altındaydı|her\s+yer\s+ıslaktı)\b"
)
_HAVA_KURU_RE = re.compile(
    r"\b(?:hava\s+(?:tamamen\s+)?açıktı|güneşliydi|yağmur\s+yoktu|yerler\s+kupkuruydu|kupkuruydu|kupkuru|güneş\s+gözlüğü\w*)\b"
)


def _genel_sorusturma_ekle(konusma, sonuc):
    """Yüksek kesinlikli genel soruşturma çelişki kalıplarını delil_ifade, tanik_supheli
    ve kendi_ici listelerine ekler. Aynı satır çifti daha önce yakalandıysa tekrar eklemez."""
    gorulen = set()
    for kat in ("delil_ifade", "tanik_supheli", "capraz", "kendi_ici"):
        for b in sonuc.get(kat, []):
            sa = b.get("ifade_a", {}).get("sira")
            sb = b.get("ifade_b", {}).get("sira")
            if sa is not None and sb is not None:
                gorulen.add((kat, min(sa, sb), max(sa, sb)))

    def ekle_yeni(kat, s_a, s_b, tur, guc, gerekce, etiket=None):
        a_s, b_s = (s_a, s_b) if s_a["sira"] <= s_b["sira"] else (s_b, s_a)
        anahtar_pair = (kat, a_s["sira"], b_s["sira"])
        anahtar_tur = (kat, a_s["sira"], b_s["sira"], tur)
        if anahtar_tur in gorulen or (kat != "kendi_ici" and anahtar_pair in gorulen):
            return
        gorulen.add(anahtar_tur)
        gorulen.add(anahtar_pair)
        if kat == "kendi_ici":
            kon = a_s["konusmaci"]
        else:
            kon = f'{a_s["konusmaci"]} ↔ {b_s["konusmaci"]}'
        kayit = {
            "konusmaci": kon,
            "tur": tur,
            "guc": guc,
            "gerekce": gerekce,
            "ifade_a": {"sira": a_s["sira"], "konusmaci": a_s["konusmaci"], "cumle": a_s["cumle"]},
            "ifade_b": {"sira": b_s["sira"], "konusmaci": b_s["konusmaci"], "cumle": b_s["cumle"]},
        }
        if etiket:
            kayit["etiket"] = etiket
        sonuc[kat].append(kayit)

    hazir = []
    for s in konusma:
        temiz = _analiz_temiz_metin(s["cumle"])
        if _HIPOTETIK_RE.search(temiz):
            continue
        rol = konusmaci_rolu(s["konusmaci"])
        kisi_k = konusmaci_anahtari(s["konusmaci"])
        hazir.append((s, temiz, rol, kisi_k))

    # 1) DELİL ↔ İFADE kontrolleri
    deliller = [x for x in hazir if x[2] == "delil"]
    ifadeler = [x for x in hazir if x[2] in ("şüpheli", "tanık", "müşteki", "mağdur")]
    for sd, td, _, _ in deliller:
        d_alkol = bool(_ALKOL_VAR_RE.search(td))
        d_kapi = bool(_KAPI_KIRIK_RE.search(td))
        d_darp = bool(_TEMAS_VAR_DELIL_RE.search(td))
        d_surucu = bool(_SURUCU_VAR_RE.search(td))
        d_dijital = bool(_DIJITAL_VAR_RE.search(td))
        d_kripto = bool(_KRIPTO_VAR_RE.search(td))
        d_disari = _DISARI_YER_RE.search(td)
        for sf, tf, f_rol, _ in ifadeler:
            farkli_tarih = _farkli_acik_tarih_mi(sd["cumle"], sf["cumle"])
            if d_alkol and _ALKOL_YOK_RE.search(tf) and not farkli_tarih:
                ekle_yeni("delil_ifade", sd, sf, "delil_ifade_durum", "yüksek",
                          f'delil-ifade çelişkisi (alkol): {sd["konusmaci"]} alkol/promil tespit ederken {sf["konusmaci"]} alkol almadığını söylüyor')
            if d_kapi and _KAPI_SAGLAM_RE.search(tf) and not farkli_tarih:
                ekle_yeni("delil_ifade", sd, sf, "delil_ifade_durum", "yüksek",
                          f'delil-ifade çelişkisi (kapı/kilit): {sd["konusmaci"]} kilidin zorlanarak kırıldığını/kapının açık olduğunu kaydederken {sf["konusmaci"]} kilitli/sağlam olduğunu söylüyor')
            if d_darp and _TEMAS_YOK_RE.search(tf) and not farkli_tarih and f_rol == "şüpheli":
                ekle_yeni("delil_ifade", sd, sf, "delil_ifade_eylem", "yüksek",
                          f'delil-ifade çelişkisi (fiziksel temas/darp): {sd["konusmaci"]} darp/travma bulgusu kaydederken {sf["konusmaci"]} fiziksel temas olmadığını söylüyor')
            if d_surucu and _SURUCU_DEGIL_RE.search(tf) and not farkli_tarih and f_rol == "şüpheli":
                ekle_yeni("delil_ifade", sd, sf, "delil_ifade_rol", "yüksek",
                          f'delil-ifade çelişkisi (sürücü rolü): {sd["konusmaci"]} sürücü koltuğunda olduğunu kaydederken {sf["konusmaci"]} aracı kendisinin kullanmadığını söylüyor')
            if f_rol == "şüpheli":
                m_ilce = _YER_GITMEDIM_RE.search(tf)
                if m_ilce and m_ilce.group(1) in td and not farkli_tarih:
                    ekle_yeni("delil_ifade", sd, sf, "delil_ifade_alibi", "yüksek",
                              f'delil-ifade çelişkisi (konum): {sd["konusmaci"]} "{m_ilce.group(1)}" bölgesini kaydederken {sf["konusmaci"]} oraya hiç gitmediğini söylüyor')
            if d_dijital and _DIJITAL_YOK_RE.search(tf) and not farkli_tarih and f_rol == "şüpheli":
                sa_d = _satir_saatleri_dk(td)
                sa_f = _satir_saatleri_dk(tf)
                if not (sa_d and sa_f) or any(hd >= hf for hd in sa_d for hf in sa_f):
                    ekle_yeni("delil_ifade", sd, sf, "delil_ifade_dijital", "yüksek",
                              f'delil-ifade çelişkisi (dijital iz): {sd["konusmaci"]} cihaz/mesaj/panel etkinliği kaydederken {sf["konusmaci"]} o saatten sonra işlem yapmadığını söylüyor')
            if d_kripto and _KRIPTO_YOK_RE.search(tf) and f_rol == "şüpheli":
                ekle_yeni("delil_ifade", sd, sf, "delil_ifade_varlik", "yüksek",
                          f'delil-ifade çelişkisi (kripto/hesap): {sd["konusmaci"]} aktif kripto hesabı kaydederken {sf["konusmaci"]} kripto cüzdanı olmadığını söylüyor')
            if d_disari and _EVDE_UYU_RE.search(tf) and f_rol == "şüpheli" and not farkli_tarih:
                sa_d = _satir_saatleri_dk(td)
                sa_f = _satir_saatleri_dk(tf)
                if sa_d and sa_f and any(abs(hd - hf) <= 30 for hd in sa_d for hf in sa_f):
                    ekle_yeni("delil_ifade", sd, sf, "delil_ifade_alibi", "yüksek",
                              f'delil-alibi çelişkisi: {sd["konusmaci"]} "{d_disari.group(0)}" konumunu kaydederken {sf["konusmaci"]} aynı zaman diliminde evde/uyuduğunu söylüyor')

    # 2) TANIK / MÜŞTEKİ ↔ ŞÜPHELİ kontrolleri
    taniklar = [x for x in hazir if x[2] in ("tanık", "müşteki", "mağdur")]
    supheliler = [x for x in hazir if x[2] == "şüpheli"]
    for st, tt, _, _ in taniklar:
        t_surucu = bool(_SURUCU_VAR_RE.search(tt))
        t_disari = _DISARI_YER_RE.search(tt)
        t_yagis = bool(_HAVA_YAGIS_RE.search(tt))
        t_kuru = bool(_HAVA_KURU_RE.search(tt))
        for ss, ts, _, _ in supheliler:
            if _farkli_acik_tarih_mi(st["cumle"], ss["cumle"]):
                continue
            if t_surucu and _SURUCU_DEGIL_RE.search(ts):
                ekle_yeni("tanik_supheli", st, ss, "tanik_supheli_rol", "yüksek",
                          f'tanık-şüpheli çelişkisi (sürücü rolü): {st["konusmaci"]} şüphelinin sürücü tarafında olduğunu söylerken {ss["konusmaci"]} aracı kendisinin kullanmadığını söylüyor')
            if t_disari and _EVDE_UYU_RE.search(ts):
                sa_t = _satir_saatleri_dk(tt)
                sa_s = _satir_saatleri_dk(ts)
                if sa_t and sa_s and any(abs(ht - hs) <= 30 for ht in sa_t for hs in sa_s):
                    ekle_yeni("tanik_supheli", st, ss, "tanik_supheli_alibi", "yüksek",
                              f'tanık-şüpheli alibi çelişkisi: {st["konusmaci"]} "{t_disari.group(0)}" konumunu bildirirken {ss["konusmaci"]} aynı saatlerde evde/uyuduğunu söylüyor')
            s_yagis = bool(_HAVA_YAGIS_RE.search(ts))
            s_kuru = bool(_HAVA_KURU_RE.search(ts))
            if (t_yagis and s_kuru) or (t_kuru and s_yagis):
                ekle_yeni("tanik_supheli", st, ss, "tanik_supheli_ortam", "yüksek",
                          f'tanık-şüpheli ortam/hava çelişkisi: {st["konusmaci"]} ve {ss["konusmaci"]} aynı olay anı için zıt hava/zemin durumu tarif ediyor (yağışlı/ıslak ↔ açık/kupkuru)')

    # 3) KENDİ-İÇİ (çoklu ifade / aşamalı ifade kayması ve örtük ön-koşul) kontrolleri
    # Her satırın regex sonuçlarını O(N) olarak bir kez hesapla (O(N²) döngüde tekrar arama yapma)
    ozellikler = []
    for sa, ta, rol_a, ka in hazir:
        if rol_a == "delil":
            ozellikler.append(None)
            continue
        m_zd = _ZARF_DOKUNMADIM_RE.search(ta)
        m_za = _ZARF_ALDIM_RE.search(ta)
        k_zd = _GENEL_ARAC_KOK_RE.match(m_zd.group(1)).group(1) if (m_zd and _GENEL_ARAC_KOK_RE.match(m_zd.group(1))) else None
        k_za = _GENEL_ARAC_KOK_RE.match(m_za.group(1)).group(1) if (m_za and _GENEL_ARAC_KOK_RE.match(m_za.group(1))) else None
        m_uk = _UZUV_KISIT_RE.search(ta)
        m_ue = _UZUV_EYLEM_RE.search(ta)
        m_ka = _KAP_ACMADIM_RE.search(ta)
        m_ki = _KAP_ICERIK_RE.search(ta)
        m_dy = _DIL_BILMEM_RE.search(ta)
        m_do = _DIL_OKU_RE.search(ta)
        cevirisiz_dil = m_do if (m_do and not _CEVIRI_DESTEK_RE.search(ta)) else None
        ozellikler.append({
            "tanima_yok": bool(_TANIMA_YOK_RE.search(ta)),
            "tanima_var": bool(_TANIMA_VAR_RE.search(ta)),
            "ev_girmedim": bool(_EV_GIRMEDIM_RE.search(ta)),
            "ev_girdim": bool(_EV_GIRDIM_RE.search(ta)),
            "temas_yok": bool(_TEMAS_YOK_RE.search(ta)),
            "temas_var": bool(_TEMAS_VAR_IFADE_RE.search(ta)),
            "k_zd": k_zd,
            "k_za": k_za,
            "m_uk": m_uk,
            "m_ue": m_ue,
            "m_ka": m_ka,
            "m_ki": m_ki,
            "m_dy": m_dy,
            "m_do": cevirisiz_dil,
            "aktif": any((
                _TANIMA_YOK_RE.search(ta), _TANIMA_VAR_RE.search(ta),
                _EV_GIRMEDIM_RE.search(ta), _EV_GIRDIM_RE.search(ta),
                _TEMAS_YOK_RE.search(ta), _TEMAS_VAR_IFADE_RE.search(ta),
                k_zd, k_za, m_uk, m_ue, m_ka, m_ki, m_dy, cevirisiz_dil,
            )),
        })

    for i in range(len(hazir)):
        oa = ozellikler[i]
        if not oa or not oa["aktif"]:
            continue
        sa, _, _, ka = hazir[i]
        for j in range(i + 1, len(hazir)):
            ob = ozellikler[j]
            if not ob or not ob["aktif"]:
                continue
            sb, _, _, kb = hazir[j]
            if ka != kb:
                continue
            if (oa["tanima_yok"] and ob["tanima_var"]) or (ob["tanima_yok"] and oa["tanima_var"]):
                ekle_yeni("kendi_ici", sa, sb, "tanima_kaymasi", "yüksek",
                          "aynı kişinin ifadelerinde tanıma düzeyi değişiyor (tanımıyorum/ilk kez gördüm ↔ tanırım/ticari ilişki)", "olası tutarsızlık")
            if (oa["ev_girmedim"] and ob["ev_girdim"]) or (ob["ev_girmedim"] and oa["ev_girdim"]):
                ekle_yeni("kendi_ici", sa, sb, "yer", "yüksek",
                          "aynı kişinin ifadelerinde eve/iş yerine gitme-girme çelişkisi var (hiç gitmedim/girmedim ↔ girip/girdim)", "olası tutarsızlık")
            if (oa["temas_yok"] and ob["temas_var"]) or (ob["temas_yok"] and oa["temas_var"]):
                ekle_yeni("kendi_ici", sa, sb, "eylem", "yüksek",
                          "aynı kişinin ifadelerinde fiziksel temas çelişkisi var (temas olmadı/el kaldırmadım ↔ ittim/vurdum)", "olası tutarsızlık")
            if oa["k_zd"] and ob["k_za"] and oa["k_zd"] == ob["k_za"]:
                ekle_yeni("kendi_ici", sa, sb, "eylem", "yüksek",
                          f'aynı kişinin ifadelerinde "{oa["k_zd"]}" nesnesine dair çelişki var (dokunmadım/almadım ↔ aldım/açtım)', "olası tutarsızlık")
            if ob["k_zd"] and oa["k_za"] and ob["k_zd"] == oa["k_za"]:
                ekle_yeni("kendi_ici", sa, sb, "eylem", "yüksek",
                          f'aynı kişinin ifadelerinde "{ob["k_zd"]}" nesnesine dair çelişki var (dokunmadım/almadım ↔ aldım/açtım)', "olası tutarsızlık")
            for mk, me in ((oa["m_uk"], ob["m_ue"]), (ob["m_uk"], oa["m_ue"])):
                if mk and me:
                    taraf_k, taraf_e = mk.group(1), me.group(1)
                    if not (taraf_k and taraf_e and taraf_k != taraf_e):
                        ekle_yeni("kendi_ici", sa, sb, "fiziksel_imkansizlik", "yüksek",
                                  f'fiziksel kısıt çelişkisi: aynı kişinin "{mk.group(0)}" beyanı ile "{me.group(0)}" eylemi çelişiyor', "olası tutarsızlık")
            for ma, mi in ((oa["m_ka"], ob["m_ki"]), (ob["m_ka"], oa["m_ki"])):
                if ma and mi and ma.group(1) == mi.group(1):
                    ekle_yeni("kendi_ici", sa, sb, "onkosul_ihlali", "yüksek",
                              f'ön-koşul çelişkisi: "{ma.group(1)}" açılmadığı/bakılmadığı hâlde içindeki ayrıntı tarif ediliyor', "olası tutarsızlık")
            for md_yok, md_var in ((oa["m_dy"], ob["m_do"]), (ob["m_dy"], oa["m_do"])):
                if md_yok and md_var and md_yok.group(1) == md_var.group(1):
                    ekle_yeni("kendi_ici", sa, sb, "dil_bilgisi_celiskisi", "yüksek",
                              f'örtük anlamsal çelişki ({md_yok.group(1)}): dili hiç bilmediğini/okuyamadığını söyleyip aynı dildeki içeriği okuyup değerlendiriyor', "olası tutarsızlık")


def tum_celiskileri_bul(konusma):
    """Kendi-içi, delil-ifade, tanık-şüpheli ve çapraz (tanıklar arası) çelişkileri döndürür."""
    c = _cekirdek()
    konusma_analiz, orijinal_harita = c._analiz_kopyasi_hazirla(konusma)
    kendi_ici_ham = c.celiskileri_bul(konusma_analiz)
    # Açık tarihli iki cümle farklı günlere aitse yanlış alarmı ele
    kendi_ici_temiz = [
        b for b in kendi_ici_ham
        if not _farkli_acik_tarih_mi(
            b.get("ifade_a", {}).get("cumle", ""),
            b.get("ifade_b", {}).get("cumle", ""),
        )
    ]
    sonuc = {
        "kendi_ici": kendi_ici_temiz,
        "delil_ifade": delil_celiskileri_bul(konusma_analiz),
        "tanik_supheli": tanik_supheli_celiskileri_bul(konusma_analiz),
        "capraz": capraz_celiskileri_bul(konusma_analiz),
    }
    _genel_sorusturma_ekle(konusma_analiz, sonuc)
    for kat in sonuc.values():
        for bulgu in kat:
            for alan in ("ifade_a", "ifade_b"):
                sira = bulgu.get(alan, {}).get("sira")
                if sira in orijinal_harita:
                    bulgu[alan]["cumle"] = orijinal_harita[sira]
            for z_ifade in bulgu.get("zincir_ifadeler") or []:
                sira = z_ifade.get("sira")
                if sira in orijinal_harita:
                    z_ifade["cumle"] = orijinal_harita[sira]
    return sonuc
