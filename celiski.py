"""Olası tutarsızlık tespiti (kural tabanlı), v0.1.4.

Aynı konuşmacının ifadeleri arasında şu türleri arar:
  1. Aynı eylem, aynı bağlam, aynı zaman: bir yerde olumlu, bir yerde olumsuz
     ("Ali'yi gördüm" / "Ali'yi görmedim")
  2. Aynı yer için olumlu ve olumsuz ("evdeydim" / "evde değildim")
  3. Aynı zaman diliminde iki farklı yer ("evdeydim" / "işteydim")

v0.1.1'de iddia ÇIKARILMAYAN cümleler: soru ("?" ya da mı/mi soru eki), tahmin
("sanırım, belki, galiba"), tırnak içindeki aktarılan söz.
Karşılaştırılmayan çiftler: farklı zaman ("dün" ile "dün akşam" de farklıdır), farklı
dilbilgisel zaman (geçmiş / gelecek), farklı kişi eki (gördüm / gördü), belirsiz özne ("O").

v0.1.2'de eklenenler:
  * Evrensel inkâr: "kimseyi görmedim", "hiçbir yere gitmedim" her olumlu bağlamı kapsar.
  * Geniş zaman zarfı ("yıllardır, uzun zamandır, hiçbir zaman") bağlam sayılmaz, zaman devralmaz.
  * Yönlü zaman: olumsuzun zamanı olumluyu kapsıyorsa ("dün aramadım" / "dün öğlen aradım")
    karşılaştırılır, güç en fazla 'orta'. Tersi karşılaştırılmaz.
  * Yeterlilik eki: "bulamadım" olumsuz, "bulabildim" olumlu.

v0.1.3'te eklenenler:
  * Hafta → gün kapsaması: "hafta sonu" ⊇ "cumartesi", "geçen hafta" ⊇ "geçen hafta salı".
  * Geniş zarflı şimdiki olumsuz ("aylardır görmüyorum") geçmiş olumluyu kapsar; kısa süre
    ("üç gündür") yalnız dün ve bugünü.
  * "henüz" bağlam sayılmaz, geniş zarf gibi okunur.
  * Alıcı: "size" ile "hesabınıza", "bana" ile "hesabıma" aynı bağlamdır.

v0.1.4'te eklenen:
  * Morfolojik çözümleme (morfoloji.py): kök listesinde olmayan fiiller ek zincirinden tanınır
    ("suladım / sulamadım", "dans ettim / dans etmedim", "bekliyorum / beklemiyorum").

ÖNEMLİ: 'eşleşme gücü' kalibre edilmiş bir olasılık DEĞİLDİR.
Gerçek etiketli veriyle ölçülene kadar yüzde verilmez.
"""
import re
from itertools import combinations

import morfoloji
from on_isleme import kelimeler_ekli, kucult
from zaman import HAFTA_KISMI, anahtar_metni, gun_kapsar, zaman_anahtari, zaman_kelimelerden

# Desteklenen eylem kökleri (yüzey biçimi -> kanonik kök). Örn. "gid" (gidiyorum) -> "git"
KOKLER = {
    "git": "git", "gid": "git", "gör": "gör", "ara": "ara", "bil": "bil", "tanı": "tanı",
    "al": "al", "söyle": "söyle", "yap": "yap", "bul": "bul", "ver": "ver", "gel": "gel",
    "konuş": "konuş", "buluş": "buluş", "gönder": "gönder", "aç": "aç", "kapat": "kapat",
    "kal": "kal", "çık": "çık", "gir": "gir", "dokun": "dokun", "duy": "duy", "tanış": "tanış",
}
SIRALI_KOKLER = sorted(KOKLER, key=len, reverse=True)
KOK_ANAHTARI = {morfoloji.anahtar(k): k for k in set(KOKLER.values())}   # v0.1.4
OLUMSUZ_EKLER = ("ma", "me", "mı", "mi", "mu", "mü")
# Yeterlilik: "bulamadım" (bul-a-ma-dı-m) olumsuz, "bulabildim" olumlu. v0.1.2
YETERLILIK_OLUMSUZ = ("yama", "yeme", "ama", "eme")
YETERLILIK_OLUMLU = ("yabil", "yebil", "abil", "ebil")

# Dilbilgisel zaman ekleri ve kişi ekleri. Kişi: 1t/2t/3t (tekil), 1ç/2ç/3ç (çoğul)
_GECMIS = re.compile(r"^[dt][ıiuü](m|n|k|nız|niz|nuz|nüz|lar|ler)?$")
_SIMDIKI = re.compile(r"^[ıiuü]?yor(um|sun|uz|sunuz|lar)?$")
_GELECEK = re.compile(r"^y?(?:acak|ecek|acağ|eceğ)(ım|im|sın|sin|ız|iz|sınız|siniz|lar|ler)?$")
_KISI = {
    None: "3t", "m": "1t", "um": "1t", "ım": "1t", "im": "1t",
    "n": "2t", "sun": "2t", "sın": "2t", "sin": "2t",
    "k": "1ç", "uz": "1ç", "ız": "1ç", "iz": "1ç",
    "nız": "2ç", "niz": "2ç", "nuz": "2ç", "nüz": "2ç", "sunuz": "2ç", "sınız": "2ç", "siniz": "2ç",
    "lar": "3ç", "ler": "3ç",
}

# Yer: "evdeydim", "evde değildim", "evde yoktum". Kesme işaretli özel adlar: "Ankara'daydım".
_KOPULA = r"y(?:dı|di|du|dü)(m|n|k|nız|niz|nuz|nüz|lar|ler)?"
YER_OLUMLU = re.compile(r"^(.+?)(?:da|de|ta|te)" + _KOPULA + r"$")
YER_EKI_OLUMLU = re.compile(r"^(?:da|de|ta|te)" + _KOPULA + r"$")
DEGIL = re.compile(r"^değil(di)?(m|n|k|im|sin|iz|siniz|niz|ler)?$")
YOK = re.compile(r"^yok(?:tu|tı)(m|n|k|nuz|lar)?$")
YER_KOKU = re.compile(r"^(.+?)(?:da|de|ta|te)$")
YER_EKI = re.compile(r"^(?:da|de|ta|te)$")

DURAK = {
    "ben", "sen", "o", "biz", "siz", "onlar", "bu", "şu", "ve", "ama", "fakat", "ki", "de", "da",
    "çok", "hiç", "hiçbir", "şey", "asla", "aslında", "kesinlikle", "zaten", "gerçekten", "yani",
    "sadece", "bile", "mi", "mı", "mu", "mü", "için", "gibi", "bir", "değil", "yok", "var", "saat",
    "hemen", "şimdi", "hayır", "evet", "peki", "tamam", "belki", "sanırım", "galiba", "ile",
}
# Zaman bildiren kelimeler bağlam sayılmaz (zaman ayrı tutulur)
ZAMAN_SOZLERI = {
    "dün", "bugün", "yarın", "sabah", "öğle", "öğlen", "öğleden", "sonra", "akşam", "akşamüstü",
    "gece", "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar", "geçen",
    "hafta", "ay", "yıl", "sene", "evvelsi", "gün", "günü", "buçuk", "önceki",
    "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz", "on",
}
BAGLAC = {"ama", "fakat", "ve", "ancak", "ki", "çünkü", "veya", "sonra", "lakin", "oysa"}
YAN_CUMLE_BAGLACI = {"ama", "fakat", "ancak", "lakin", "çünkü", "oysa", "oysaki"}
TAHMIN = {"sanırım", "sanıyorum", "belki", "galiba", "herhalde", "zannedersem", "zannediyorum",
          "muhtemelen", "tahminen", "sanki"}
SORU_EKI = re.compile(r"^m[ıiuü](?:sın|sin|sun|sün|yım|yim|yum|yüm|yız|yiz|yuz|yüz|sınız|siniz|"
                      r"sunuz|sünüz|y?d[ıiuü][mnk]?|y?d[ıiuü]nız|y?d[ıiuü]niz)?$")
ZAMIR_OZNE = {"o", "onlar", "bu", "şu"}
# v0.1.2. Evrensel inkâr sözleri: "kimseyi, hiç kimseye, hiçbir yere, hiçbir şey". Bağlam sayılmaz;
# olumsuz iddiada geçerse iddia her olumlu bağlamı kapsar (kılavuz, karar kuralı 2).
EVRENSEL = re.compile(r"^kimse(?:yi|ye|yle|den|nin|de)?$")
HICBIR_ARDI = re.compile(r"^(?:yer|şey|kimse|kişi)\w*$")
# Geniş zaman zarfı: "yıllardır, uzun zamandır, hiçbir zaman". Bağlam sayılmaz; yan cümle
# önceki yan cümlenin zamanını devralmaz.
GENIS_ZAMAN = re.compile(r"^(?:(?:yıl|ay|hafta|gün|sene|saat)(?:lar|ler)?|zaman|süre)[dt][ıiuü]r$")
# v0.1.3. Kısa süreli geniş zarf ("üç gündür", "saatlerdir") yalnız dün/bugünü kapsar.
KISA_SURE = re.compile(r"^(?:gün|saat)(?:ler)?[dt][ıiuü]r$")
# v0.1.3. "henüz göndermedim": bugüne kadarki her zamanı kapsar; bağlam sayılmaz.
HENUZ = {"henüz"}
# v0.1.3. Alıcı: "size" ile "hesabınıza" aynı kişidir (#72). Belirsiz olanlar ("hesabına") yok.
ALICI = {"bana": "alıcı:ben", "hesabıma": "alıcı:ben", "sana": "alıcı:sen", "size": "alıcı:siz",
         "hesabınıza": "alıcı:siz", "bize": "alıcı:biz", "hesabımıza": "alıcı:biz"}
GENITIF = {"in", "ın", "un", "ün", "nin", "nın", "nun", "nün"}
# Tek harfli ekler bilerek yok: "ankara" -> "ankar", "dışarı" -> "dışar" olmasın.
EKLER = sorted(
    ["nın", "nin", "nun", "nün", "dan", "den", "tan", "ten", "yı", "yi", "yu", "yü", "ya", "ye",
     "da", "de", "ta", "te"], key=len, reverse=True)
# Tırnak içi: açılış tırnağından önce boşluk/başlangıç olmalı (Ali'yi'deki kesme işareti tırnak değil)
TIRNAK = re.compile(r"(?:(?<=\s)|^)[\"“”‘'«](.+?)[\"“”’'»](?=[\s.,!?;:]|$)")


def eylem_ayrintili(token):
    """'gitmedim' -> {'kok': 'git', 'olumlu': False, 'zaman': 'geçmiş', 'kisi': '1t'}; eylem değilse None.
    v0.1.4: önce genel çözümleyici (morfoloji.cozumle) denenir; kök anahtarı bilinen bir köke
    denk geliyorsa o kökün adı kullanılır ("arıyorum" -> "ara"). Çözümleyici tanımazsa eski
    kök listesi denenir."""
    if token in DURAK or token in ZAMAN_SOZLERI:
        return None
    m = morfoloji.cozumle(token)
    if m:
        return {"kok": KOK_ANAHTARI.get(m["anahtar"], m["anahtar"]), "olumlu": m["olumlu"],
                "zaman": m["zaman"], "kisi": m["kisi"]}
    return _eylem_kok_listesi(token)


def _eylem_kok_listesi(token):
    """v0.1.3'e kadarki yöntem: yalnız KOKLER sözlüğündeki kökler."""
    for kok in SIRALI_KOKLER:
        if not token.startswith(kok):
            continue
        kalan = token[len(kok):]
        if not kalan:
            continue
        olumlu = True
        for ekler, deger in ((YETERLILIK_OLUMSUZ, False), (YETERLILIK_OLUMLU, True), (OLUMSUZ_EKLER, False)):
            ek = next((e for e in ekler if kalan.startswith(e) and len(kalan) > len(e)
                       and _zaman_eki(kalan[len(e):])), None)
            if ek:
                kalan, olumlu = kalan[len(ek):], deger
                break
        z = _zaman_eki(kalan)
        if z:
            return {"kok": KOKLER[kok], "olumlu": olumlu, "zaman": z[0], "kisi": z[1]}
    return None


def _zaman_eki(kalan):
    for ad, desen in (("geçmiş", _GECMIS), ("şimdiki", _SIMDIKI), ("gelecek", _GELECEK)):
        m = desen.match(kalan)
        if m:
            return ad, _KISI[m.group(1)]
    return None


def eylem_coz(token):
    """'gitmedim' -> ('git', False), 'gidiyorum' -> ('git', True), eylem değilse None."""
    e = eylem_ayrintili(token)
    return (e["kok"], e["olumlu"]) if e else None


def govde(t):
    """Basit hâl ekini soyar (kafede -> kafe). Her iki tarafa aynı uygulandığı için eşleşme tutarlı kalır."""
    degisti = True
    while degisti:
        degisti = False
        for ek in EKLER:
            if t.endswith(ek) and len(t) - len(ek) >= 3:
                t = t[:-len(ek)]
                degisti = True
                break
    return t


def yer_kok(t):
    m = YER_KOKU.match(t)
    return m.group(1) if m else None


def _yer_olumlu(kok, ek):
    """("evdeydim", "") ya da ("ankara", "daydım") -> (yer, kişi); değilse None."""
    if ek:
        m = YER_EKI_OLUMLU.match(ek)
        return (kok, _KISI[m.group(1)]) if m else None
    m = YER_OLUMLU.match(kok)
    return (m.group(1), _KISI[m.group(2)]) if m else None


def _yer_olumsuz(onceki, kok):
    """("evde", "değildim") -> ('ev', kişi, zaman); değilse None."""
    m = DEGIL.match(kok) or YOK.match(kok)
    if not m:
        return None
    ok, oek = onceki
    yer = ok if (oek and YER_EKI.match(oek)) else (yer_kok(ok) if not oek else None)
    if not yer:
        return None
    if DEGIL.match(kok):
        gecmis, kisi_eki = m.group(1), m.group(2)
        kisi = {"im": "1t", "m": "1t", "sin": "2t", "n": "2t", "iz": "1ç", "k": "1ç",
                "siniz": "2ç", "niz": "2ç", "ler": "3ç", None: "3t"}[kisi_eki]
        return yer, kisi, "geçmiş" if gecmis else "şimdiki"
    return yer, _KISI[m.group(1)], "geçmiş"


def iddia_cikarilmaz(cumle):
    """Soru ya da tahmin cümlesi mi? Bunlardan iddia çıkarılmaz. Neden ya da None döndürür."""
    if cumle.rstrip(" \"'”’»)").endswith("?"):
        return "soru"
    kel = [k for k, _ in kelimeler_ekli(cumle)]
    if any(SORU_EKI.match(k) for k in kel):
        return "soru"
    if any(k in TAHMIN for k in kel):
        return "tahmin"
    return None


def yan_cumleler(cumle):
    """Cümleyi virgül/noktalı virgül ve 'ama, fakat...' bağlaçlarında yan cümlelere böler.
    Dönüş: [[(kok, ek), ...], ...]. Tırnak içi aktarılan sözler önceden çıkarılır."""
    metin = TIRNAK.sub(" ", cumle)
    parcalar = []
    for p in re.split(r"[,;:]", metin):
        simdiki = []
        for k in kelimeler_ekli(p):
            if k[0] in YAN_CUMLE_BAGLACI and simdiki:
                parcalar.append(simdiki)
                simdiki = []
                continue
            simdiki.append(k)
        if simdiki:
            parcalar.append(simdiki)
    return parcalar


def kapsam_sozu(kel, j):
    """kel[j] geniş zaman zarfı ('genis') ya da evrensel inkâr sözü ('evrensel') mü? Değilse None."""
    k = kel[j][0]
    onceki = kel[j - 1][0] if j > 0 else ""
    sonraki = kel[j + 1][0] if j + 1 < len(kel) else ""
    if (GENIS_ZAMAN.match(k) or k in HENUZ or (k == "zaman" and onceki == "hiçbir")
            or (k == "uzun" and GENIS_ZAMAN.match(sonraki))):
        return "genis"
    if EVRENSEL.match(k) or (onceki == "hiçbir" and HICBIR_ARDI.match(k)):
        return "evrensel"
    return None


def baglam_cikar(kel, idx):
    """Eylemden önceki en fazla 4 kelimeye bakar (Türkçede nesne eylemden önce gelir).
    Bağlaçta veya başka bir eylemde durur. Tamlayan ("Ali'nin kardeşi") tamlananla birleşir:
    'ali:kardeşin'. Böylece "Ali'yi görmedim" ile "Ali'nin kardeşini gördüm" ortak bağlam vermez.
    Geniş zaman zarfları ve evrensel inkâr sözleri bağlam sayılmaz (v0.1.2)."""
    sonuc, son = [], None
    for j in range(idx - 1, max(idx - 5, -1), -1):
        k, ek = kel[j]
        if k in BAGLAC or eylem_ayrintili(k) or _yer_olumlu(k, ek):
            break
        if kapsam_sozu(kel, j):
            continue
        if k in HAFTA_KISMI and j > 0 and kel[j - 1][0] == "hafta":
            continue                      # "hafta sonu": zaman, bağlam değil (v0.1.3)
        if k in ALICI and not ek:
            sonuc.append(ALICI[k])
            son = None
            continue
        if ek in GENITIF and son is not None:
            sonuc[son] = f"{k}:{sonuc[son]}"
            continue
        if k in DURAK or k in ZAMAN_SOZLERI or k.isdigit() or len(k) < 3:
            continue
        sonuc.append(govde(k))
        son = len(sonuc) - 1
    return set(sonuc)


def iddialari_cikar(cumle):
    """Cümleden iddiaları çıkarır. Her iddia: tur, anahtar, olumlu, baglam, zaman, kip, kisi, yan."""
    if iddia_cikarilmaz(cumle):
        return []
    iddialar, onceki_zaman = [], None
    for yan_no, kel in enumerate(yan_cumleler(cumle)):
        kendi = zaman_anahtari(zaman_kelimelerden([k for k, _ in kel]))
        genis = any(kapsam_sozu(kel, j) == "genis" for j in range(len(kel)))
        kisa = genis and any(KISA_SURE.match(k) for k, _ in kel)
        if genis:
            zaman = kendi                 # "yıllardır" yan cümlesi önceki zamanı devralmaz
        else:
            zaman = kendi or onceki_zaman
            onceki_zaman = zaman
        for i, (k, ek) in enumerate(kel):
            ortak = {"zaman": zaman, "yan": yan_no, "genis": genis, "kisa": kisa}
            e = None if ek else eylem_ayrintili(k)
            if e:
                baglam = baglam_cikar(kel, i)
                ortak["evrensel"] = any(kapsam_sozu(kel, j) == "evrensel" for j in range(i))
                if e["kisi"].startswith("3"):
                    once = {x for x, _ in kel[:i]}
                    if once & ZAMIR_OZNE or not baglam:
                        continue          # özne belirsiz: "O dün geldi" iki ayrı kişi olabilir
                iddialar.append({"tur": "eylem", "anahtar": e["kok"], "olumlu": e["olumlu"],
                                 "baglam": baglam, "kip": e["zaman"], "kisi": e["kisi"], **ortak})
                continue
            yer = _yer_olumlu(k, ek)
            if yer:
                iddialar.append({"tur": "yer", "anahtar": yer[0], "olumlu": True, "kip": "geçmiş",
                                 "kisi": yer[1], "baglam": _yer_oznesi(kel, i, yer[1]), **ortak})
                continue
            if i > 0 and not ek:
                r = _yer_olumsuz(kel[i - 1], k)
                if r:
                    iddialar.append({"tur": "yer", "anahtar": r[0], "olumlu": False, "kip": r[2],
                                     "kisi": r[1], "baglam": _yer_oznesi(kel, i - 1, r[1]), **ortak})
    return [i for i in iddialar if not (i["tur"] == "yer" and i["kisi"].startswith("3") and not i["baglam"])]


def _yer_oznesi(kel, idx, kisi):
    """Üçüncü kişili yer iddiasında ("Ali evdeydi") özneyi bağlam olarak alır; diğerlerinde boş."""
    if not kisi.startswith("3"):
        return set()
    once = {x for x, _ in kel[:idx]}
    if once & ZAMIR_OZNE:
        return set()
    return {govde(k) for k, _ in kel[:idx] if k not in DURAK and k not in ZAMAN_SOZLERI
            and not k.isdigit() and len(k) >= 3}


def zaman_uyumlu(a, b):
    """İki zaman da belliyse yalnız EŞİTLERSE karşılaştırılabilir; biri boşsa karşılaştırılabilir
    (ama güç en fazla 'orta' olur). Olumlu/olumsuz çiftleri için zaman_iliskisi() kullanılır."""
    return a is None or b is None or a == b


def zaman_iliskisi(olumlu_z, olumsuz_z):
    """Olumlu ve olumsuz iddianın zamanları: 'eşit', 'belirsiz' (biri yok), 'kapsar' ya da None.
    'kapsar' (v0.1.2): olumsuzun zamanı olumluyu içine alıyor: "dün aramadım" ⊇ "dün öğlen aradım".
    Gün aynı olmalı; olumsuzda belirtilen dilim ve saat olumluyla aynı olmalı. Tersi (olumlu geniş,
    olumsuz dar: "dün gördüm" / "dün akşam görmedim") karşılaştırılmaz."""
    if olumlu_z is None or olumsuz_z is None:
        return "belirsiz"
    if olumlu_z == olumsuz_z:
        return "eşit"
    (g1, d1, s1), (g2, d2, s2) = olumlu_z, olumsuz_z
    if (g1 == g2 or gun_kapsar(g2, g1)) and (d2 is None or d2 == d1) and (s2 is None or s2 == s1):
        return "kapsar"
    return None


def kip_uyumlu(olumlu, olumsuz):
    """Aynı kip ya da (v0.1.3) geniş zarflı şimdiki olumsuz + geçmiş olumlu:
    "Ali'yi yıllardır görmüyorum" / "Ali'yi geçen ay gördüm". Kısa süre ("üç gündür") yalnız
    dün, bugün ya da zamanı belirsiz olumluyu kapsar."""
    if olumsuz.get("kisa"):
        g = olumlu["zaman"][0] if olumlu["zaman"] else None
        if g is not None and g not in (("göreli", -1), ("göreli", 0)):
            return False
    if olumlu["kip"] == olumsuz["kip"]:
        return True
    return olumsuz.get("genis", False) and olumsuz["kip"] == "şimdiki" and olumlu["kip"] == "geçmiş"


def karsilastir(a, b, ayni_cumle=False):
    """İki iddia çelişiyorsa (güç, gerekçe) döndürür, değilse None."""
    if a["tur"] != b["tur"] or a["kisi"] != b["kisi"]:
        return None
    if a["olumlu"] != b["olumlu"]:
        olumsuz, olumlu = (b, a) if a["olumlu"] else (a, b)
        zk = zaman_iliskisi(olumlu["zaman"], olumsuz["zaman"])
        if zk is None:
            return None
        if zk == "eşit":
            zaman_notu = "; zaman uyumlu"
        elif zk == "kapsar":
            zaman_notu = (f'; olumsuz ifadenin zamanı ({anahtar_metni(olumsuz["zaman"])}) olumlu '
                          f'ifadeninkini ({anahtar_metni(olumlu["zaman"])}) kapsıyor')
        else:
            zaman_notu = "; zaman belirtilmemiş olabilir"

    if a["tur"] == "eylem":
        if a["anahtar"] != b["anahtar"] or a["olumlu"] == b["olumlu"] or not kip_uyumlu(olumlu, olumsuz):
            return None
        ortak = a["baglam"] & b["baglam"]
        evrensel = olumsuz.get("evrensel", False)
        if not evrensel and not ortak and (a["baglam"] or b["baglam"]):
            return None   # farklı nesne/yer: çelişki değil ("Ali'yi gördüm" / "Veli'yi görmedim")
        if olumsuz["baglam"] - olumlu["baglam"]:
            return None   # olumsuz iddia daha dar: "gördüm" / "parkta görmedim" birlikte doğru olabilir
        dayanak = bool(ortak) or evrensel
        guc = "yüksek" if (dayanak and zk == "eşit") else "orta" if dayanak else "düşük"
        gerekce = f'"{a["anahtar"]}" eylemi bir ifadede olumlu, ötekinde olumsuz'
        if ortak:
            gerekce += f'; ortak bağlam: {", ".join(sorted(ortak))}'
        if evrensel:
            gerekce += '; olumsuz ifade genel ("kimse", "hiçbir yer/şey")'
        return guc, gerekce + zaman_notu

    # yer iddiaları
    if a["kisi"].startswith("3") and not (a["baglam"] & b["baglam"]):
        return None       # üçüncü kişi: özne ortak olmalı
    if a["anahtar"] == b["anahtar"] and a["olumlu"] != b["olumlu"] and a["kip"] == b["kip"]:
        guc = "yüksek" if zk == "eşit" else "orta"
        return guc, f'aynı yer ("{a["anahtar"]}") için hem olumlu hem olumsuz ifade' + zaman_notu
    zaman_belli = a["zaman"] is not None and b["zaman"] is not None
    if (not ayni_cumle and a["olumlu"] and b["olumlu"] and a["anahtar"] != b["anahtar"]
            and zaman_belli and a["zaman"] == b["zaman"]):
        return "orta", f'aynı zaman diliminde iki farklı yer: "{a["anahtar"]}" ve "{b["anahtar"]}"'
    return None


def konusmaci_anahtari(ad):
    """'Tanık', 'tanık', ' TANIK ' aynı kişidir."""
    return " ".join(kucult(ad).split())


def celiskileri_bul(konusma):
    """Her konuşmacının kendi ifadelerini karşılaştırır. Farklı konuşmacılar karşılaştırılmaz.
    Aynı cümlenin farklı yan cümleleri de karşılaştırılır (zaman yan cümle düzeyindedir)."""
    kisiler, adlar = {}, {}
    for s in konusma:
        anahtar = konusmaci_anahtari(s["konusmaci"])
        adlar.setdefault(anahtar, s["konusmaci"])
        for iddia in iddialari_cikar(s["cumle"]):
            iddia.update(sira=s["sira"], kisi_adi=s["konusmaci"], cumle=s["cumle"])
            kisiler.setdefault(anahtar, []).append(iddia)

    sonuc, gorulen = [], set()
    for anahtar, liste in kisiler.items():
        for a, b in combinations(liste, 2):
            ayni_cumle = a["sira"] == b["sira"]
            if ayni_cumle and a["yan"] == b["yan"]:
                continue
            r = karsilastir(a, b, ayni_cumle)
            if not r:
                continue
            k = (a["sira"], b["sira"], a["tur"])
            if k in gorulen:
                continue
            gorulen.add(k)
            sonuc.append({
                "konusmaci": adlar[anahtar], "tur": a["tur"], "guc": r[0], "gerekce": r[1],
                "ifade_a": {"sira": a["sira"], "cumle": a["cumle"]},
                "ifade_b": {"sira": b["sira"], "cumle": b["cumle"]},
            })
    sonuc.sort(key=lambda x: (x["ifade_a"]["sira"], x["ifade_b"]["sira"]))
    return sonuc
