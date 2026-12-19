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

import anlam_kurallari
import mantik
import morfoloji
from on_isleme import kelimeler_ekli, konusmaci_anahtari, konusmaci_temel_adi, kucult, ocr_ve_ascii_norm
from zaman import (
    HAFTA_KISMI,
    _SAAT_ARALIK_DILIM_BITIS,
    _SAAT_ARALIK_DILIM_RE,
    _gecerli_saat_araligi,
    anahtar_metni,
    aralik_gun_uyumlu,
    goreliyi_sabitle,
    gun_esit,
    gun_kapsar,
    gun_kaydir,
    saat_24_norm,
    saat_aralikta_mi,
    saat_dilimle_uyumlu,
    zaman_anahtari,
    zaman_esit,
    zaman_kelimelerden,
    zaman_mirasi_uygula,
)

# Desteklenen eylem kökleri (yüzey biçimi -> kanonik kök). Örn. "gid" (gidiyorum) -> "git"
KOKLER = {
    "git": "git", "gid": "git", "gör": "gör", "ara": "ara", "bil": "bil", "tanı": "tanı",
    "al": "al", "söyle": "söyle", "yap": "yap", "bul": "bul", "ver": "ver", "gel": "gel",
    "konuş": "konuş", "buluş": "buluş", "gönder": "gönder", "aç": "aç", "kapat": "kapat",
    "kal": "kal", "çık": "çık", "gir": "gir", "dokun": "dokun", "duy": "duy", "tanış": "tanış",
    "uğra": "uğra",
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
    None: "3t", "m": "1t", "um": "1t", "ım": "1t", "im": "1t", "üm": "1t",
    "yım": "1t", "yim": "1t", "yum": "1t", "yüm": "1t",
    "n": "2t", "sun": "2t", "sın": "2t", "sin": "2t", "sün": "2t",
    "k": "1ç", "uz": "1ç", "ız": "1ç", "iz": "1ç", "üz": "1ç",
    "yız": "1ç", "yiz": "1ç", "yuz": "1ç", "yüz": "1ç",
    "nız": "2ç", "niz": "2ç", "nuz": "2ç", "nüz": "2ç",
    "sunuz": "2ç", "sınız": "2ç", "siniz": "2ç", "sünüz": "2ç",
    "lar": "3ç", "ler": "3ç",
}

# Yer: "evdeydim", "evdeymişim", "evde değildim", "evde değilmişim", "evde yoktum", "evde yokmuşum".
_KOPULA = r"y(?:dı|di|du|dü|mış|miş|muş|müş)(m|n|k|ım|im|um|üm|sın|sin|sun|sün|ız|iz|uz|üz|nız|niz|nuz|nüz|sınız|siniz|sunuz|sünüz|lar|ler)?"
YER_OLUMLU = re.compile(r"^(.+?)(?:da|de|ta|te)" + _KOPULA + r"$")
YER_EKI_OLUMLU = re.compile(r"^(?:da|de|ta|te)" + _KOPULA + r"$")
DEGIL = re.compile(r"^değil(di|miş)?(m|n|k|im|sin|iz|siniz|niz|ler)?$")
YOK = re.compile(r"^yok(?:tu|tı|muş)(m|n|k|um|sun|uz|sunuz|nuz|lar)?$")
YER_KOKU = re.compile(r"^(.+?)(?:da|de|ta|te)$")
YER_EKI = re.compile(r"^(?:da|de|ta|te)$")

DURAK = {
    "ben", "sen", "o", "biz", "siz", "onlar", "bu", "şu", "ve", "ama", "fakat", "ki", "de", "da",
    "çok", "hiç", "hiçbir", "şey", "asla", "aslında", "kesinlikle", "zaten", "gerçekten", "yani",
    "sadece", "bile", "mi", "mı", "mu", "mü", "için", "gibi", "bir", "değil", "yok", "var", "saat",
    "hemen", "şimdi", "hayır", "evet", "peki", "tamam", "belki", "sanırım", "galiba", "ile",
    "daha", "önce", "hâlâ", "hala", "artık", "her", "tarafımdan", "tarafımızdan", "bizzat", "şahsen",
}
_INKAR_PEKISTIRICI_IKILI = {
    ("tek", "kuruş"), ("bir", "kuruş"), ("tek", "lira"), ("tek", "kelime"),
    ("tek", "harf"), ("tek", "damla"), ("tek", "bir"), ("tek", "kez"),
    ("tek", "defa"), ("tek", "sefer"), ("bir", "kez"), ("bir", "defa"),
    ("bir", "sefer"), ("baştan", "sona"),
}
_KOSUL_IPUCU = {"eğer", "şayet", "keşke"}
_EKFIIL_KOSUL_RE = re.compile(r"(?:da|de|ta|te)ys[ae](?:m|n|k|nız|niz|lar|ler)?$")
_YOKLUK_EYLEM_MAP = {
    "imza": "imzal", "onay": "onayl", "mühür": "mühürl", "kilit": "kilitl",
    "kaşe": "kaşel", "ambalaj": "ambalajl", "etiket": "etiketl", "paket": "paketl",
}
_YOKLUK_RE = re.compile(r"^([a-zçğıöşü]{3,})s[ıiuü]z$")
MUTLAK_INKAR = {"hiç", "asla", "hayatımda", "ömür", "ömrümde", "ömrüm"}
BUTUN_SURE = {"bütün", "tüm", "hep", "sürekli", "boyunca", "boyu"}
ESZAMANLI_IKILI = {("bu", "esnada"), ("o", "sırada"), ("bu", "sırada"), ("aynı", "anda"), ("tam", "o")}
IC_MEKANLAR = {"ev", "oda", "salon", "mutfak", "balkon", "yatak", "banyo"}
YER_DISLA = {
    "esna", "sıra", "an", "konu", "durum", "hal", "şekil", "tarz", "yüz", "el", "akıl",
    "zaman", "saat", "gün", "ay", "yıl", "hafta", "sabah", "akşam", "gece", "öğle", "öğlen",
    "ara", "baş", "son", "orta", "kenar", "yan", "iç", "üst", "alt", "ön", "arka",
    "hesap", "kart", "telefon", "mesaj", "mail", "ekran", "banka", "birlik",
}
BILINEN_MEKANLAR = {
    "ev", "iş", "okul", "kafe", "market", "park", "hastane", "sinema", "restoran", "lokanta",
    "banka", "ofis", "dükkan", "mağaza", "otogar", "havaalanı", "istasyon", "kütüphane",
    "spor", "salon", "eczane", "fırın", "berber", "otel", "plaj", "köy", "şehir", "dışarı",
    "meydan", "çarşı", "pazar", "avm", "stadyum", "cami", "üniversite", "fakülte", "dershane",
    "havuz", "deniz", "sahil", "dağ", "pist",
    "köprü", "gişe", "otoyol", "kavşak", "otopark", "tünel", "benzinlik", "terminal", "liman", "viyadük",
    "sokak", "cadde", "bulvar", "adliye", "karakol", "noter", "pastane", "kahvehane", "kıraathane",
    "poliklinik", "klinik", "atölye", "depo", "garaj", "iskele", "kuaför", "terzi", "kırtasiye", "nalbur", "sanayi",
    "kuyumcu", "büfe", "tekel", "döviz", "galeri", "fabrika", "şantiye", "antrepo", "pansiyon", "motel",
    "apartman", "site", "kasap", "manav", "bakkal", "tamirhane", "lokal", "kulüp", "bar", "durak", "metro", "havalimanı",
    "muayenehane", "yazıhane", "büro", "plaza", "rezidans", "lojman", "postane", "şube", "sergi",
    # Şehirler ve yaygın ilçe/semt adları
    "istanbul", "ankara", "izmir", "bursa", "antalya", "adana", "konya", "trabzon", "gaziantep",
    "kocaeli", "mersin", "eskişehir", "samsun", "kayseri", "diyarbakır", "sakarya", "denizli",
    "kadıköy", "beşiktaş", "şişli", "beyoğlu", "üsküdar", "fatih", "bakırköy", "maltepe",
    "kartal", "pendik", "ataşehir", "sarıyer", "bağcılar", "bahçelievler", "esenler",
    "çankaya", "keçiören", "yenimahalle", "mamak", "etimesgut", "sincan", "altındağ",
    "konak", "bornova", "karşıyaka", "buca", "alsancak", "nilüfer", "osmangazi", "yıldırım",
    "muratpaşa", "kepez", "seyhan", "çukurova", "ortahisar", "akçaabat", "yomra",
}
# Adım 3: Eş anlamlı fiiller, üst kavramlar ve kategori çakışmaları
EYLEM_ES_ANLAM = {
    "görüş": "buluş", "buluş": "buluş",
    "tüket": "iç",
}
UST_KAVRAM = {
    "bira": "alkol", "şarap": "alkol", "rakı": "alkol", "viski": "alkol", "votka": "alkol",
    "araba": "araç", "otomobil": "araç", "taksi": "araç",
    "lira": "para", "tl": "para", "dolar": "para", "euro": "para", "kuruş": "para",
    "çakı": "bıçak",
}
KATEGORI_CAKISMA = {
    "içecek": {"kola", "gazoz", "çay", "kahve", "ayran", "limonata", "meyve", "bira", "şarap", "rakı", "soda"},
    "ulaşım": {"araba", "otobüs", "metro", "taksi", "tren", "uçak", "bisiklet", "tramvay", "dolmuş", "vapur", "yürüyerek"},
}
_KATEGORI_EYLEM = {
    "içecek": {"iç"},
    "ulaşım": {"git", "gel", "dön", "çık", "var", "ulaş", "bin"},
}
_TUKETIM_BAGLAM = {"alkol", "sigara", "bira", "şarap", "rakı", "viski", "votka"}
_ARAC_BAGLAM = {"araba", "araç", "otomobil", "motosiklet", "kamyon", "otobüs"}
_BILGI_PAYLASIM_KOKLERI = ("şifre", "kod", "bilgi", "kart", "iban", "pin", "parola", "numara", "kimlik")
_VARLIK_IYELIK = (
    ("borcumuz", "borç"), ("borcum", "borç"), ("borcu", "borç"),
    ("alacağımız", "alacak"), ("alacağım", "alacak"), ("alacağı", "alacak"),
    ("ehliyetim", "ehliyet"), ("pasaportum", "pasaport"),
    ("sabıkam", "sabıka"), ("anahtarım", "anahtar"), ("ruhsatım", "ruhsat"),
)
_RENK_EK = re.compile(r"^(?:y?(?:d[ıiuü]|m[ıiuü]ş)|[dt][ıiuü]r)?$")


def _renk_koku(k):
    """'kırmızı' -> 'kırmızı', 'kırmızıydı' -> 'kırmızı', 'maviydi' -> 'mavi', 'siyahtı' -> 'siyah'."""
    if k in RENKLER:
        return k
    for r in RENKLER:
        if k.startswith(r) and _RENK_EK.match(k[len(r):]):
            return r
    return None


def _eskal_nesne_koku(k):
    hedef = govde(k)
    if hedef not in ESKAL_NESNELER and len(hedef) > 3 and hedef[-1] in ("a", "e", "ı", "i", "u", "ü"):
        if hedef[:-1] in ESKAL_NESNELER:
            hedef = hedef[:-1]
    return hedef if hedef in ESKAL_NESNELER else None

# Adım 4: Zıt durumlar, varlık, kimlik ve yakınlık/tanıma çelişkileri
KONU_KOKLERI = ("hesap", "hesab", "kart", "telefon", "araba", "para", "işlem", "kapı", "şifre", "kod", "silah", "bıçak")
KONU_KANONIK = {"hesab": "hesap"}
ZIT_DURUM_KELIME = {
    "güvende": ("güvenlik", True), "güvenli": ("güvenlik", True),
    "tehlikede": ("güvenlik", False), "tehlikeli": ("güvenlik", False), "riskli": ("güvenlik", False),
    "aktif": ("aktiflik", True), "açık": ("aktiflik", True), "açıktı": ("aktiflik", True), "çalışıyor": ("aktiflik", True),
    "kapalı": ("aktiflik", False), "kapalıydı": ("aktiflik", False), "iptal": ("aktiflik", False), "bloke": ("aktiflik", False),
    "ücretsiz": ("ucret", False), "bedava": ("ucret", False), "ücretli": ("ucret", True),
}
# Soruşturma: Yalnızlık / birliktelik, eşkal (renk, kişi sayısı, tutar, silah/bıçak) ve saat aralığı
SAAT_TOLERANS_DK = 15
YALNIZ_SOZLER = {"yalnızdım", "yalnızım", "yalnız", "tek", "kimse"}
BIRLIKTE_SOZLER = {"birlikteydik", "birlikte", "beraber", "beraberdik", "yanımda", "yanımdaydı", "oturduk", "buluştuk", "gittik", "geldik"}
_SOSYAL_ILE_FIIL = {"karşılaş", "buluş", "görüş", "tanış", "otur", "gez", "sohbet", "tartış", "kavga", "konuş", "kal"}
_ILE_ESYA_HARIC = {
    "araba", "araç", "otomobil", "otobüs", "taksi", "metro", "motor", "motosiklet", "bisiklet", "tren", "uçak", "vapur",
    "telefon", "cep", "kart", "bıçak", "silah", "tabanca", "tüfek", "sopa", "çakı", "para", "nakit", "iban", "şifre",
    "kod", "anahtar", "çanta", "el", "ayak", "göz", "zor", "şiddet", "tehdit", "hız", "dikkat", "saat", "dakika",
    "mesaj", "mail", "internet", "kamera", "kayıt", "ev", "iş", "park", "kafe", "okul", "market", "banka",
}
_PARA_ODEME_FIIL = {"ver", "öde", "öt", "gönder", "yatır", "aktar"}
_PARA_ALIM_FIIL = {"al", "gel", "çal", "çıkar"}
_PARA_ISARET_KELIME = {"para", "lira", "tl", "dolar", "euro", "kuruş", "nakit", "havale", "eft"}
RENKLER = {"kırmızı", "siyah", "beyaz", "mavi", "yeşil", "sarı", "gri", "lacivert", "kahverengi", "turuncu", "mor", "bordo", "gümüş"}
ARAC_TURLERI = {
    "araba", "araç", "otomobil", "kamyonet", "motosiklet", "motor", "minibüs", "panelvan",
    "taksi", "kamyon", "bisiklet", "suv", "cip", "jeep", "sedan", "hatchback", "pickup",
    "minivan", "tır", "scooter", "traktör",
}
ARAC_KANONIK = {
    "otomobil": "araba", "araç": "araba", "sedan": "araba", "hatchback": "araba",
    "motosiklet": "motor", "jeep": "cip",
}
ESKAL_NESNELER = ARAC_TURLERI | {"mont", "ceket", "tişört", "kazak", "pantolon", "şapka", "çanta", "ayakkabı", "gömlek", "elbise"}
SAYI_SOZLER = {
    "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10,
}
_SAAT_ARALIK = re.compile(r"(?<!\d\.)\b(\d{1,2})(?:[:.](\d{2}))?\s*(?:ile|-|–)\s*(\d{1,2})(?:[:.](\d{2}))?\s*(?:arası|arasında)\b(?!\.\d)")
_SAAT_ARALIK_KADAR = re.compile(
    r"(?<!\d\.)\b(\d{1,2})(?:[:.](\d{2}))?(?:['’]?(?:dan|den|tan|ten))\s+(\d{1,2})(?:[:.](\d{2}))?(?:['’]?(?:a|e|ya|ye))?\s+kadar\b(?!\.\d)"
)
_SAAT_ARALIK_TIRE = re.compile(r"(?<!\d\.)\b(\d{1,2})[:.](\d{2})\s*[-–]\s*(\d{1,2})[:.](\d{2})\b(?!\.\d)")
_SAAT_ARALIK_DESENLER = (_SAAT_ARALIK, _SAAT_ARALIK_KADAR, _SAAT_ARALIK_TIRE)
_SAAT_NOKTALI = re.compile(r"\b(\d{1,2}):(\d{2})\b")
_SAAT_TDK_NOKTA = re.compile(
    r"(?<!\d\.)\b(\d{1,2})\.(\d{2})(?:['’][a-zçğıöşü]+)?\b(?!\.\d)"
    r"(?!\s*(?:lira|tl|dolar|euro|derece|°|km|metre|kg|cm|gram|litre|bin|milyon)\b)"
)
_PARA_TUTAR = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*(bin|milyon)?\s*(lira|tl|dolar|euro)\b")
_MESAFE_RE = re.compile(
    r"\b(\d+(?:[.,]\d+)?)\s*(metre|m|km|kilometre)\s+(?:uzak\w*|mesafe\w*|öte\w*|yakın\w*|kadar\s+(?:uzak|mesafe)\w*)\b"
)


def _mesafe_metre_bul(cumle_kucuk):
    """'500 metre uzaktaydım' -> '500 m', '1.5 km uzaktaydım' -> '1500 m'; yoksa None."""
    if not cumle_kucuk:
        return None
    m = _MESAFE_RE.search(cumle_kucuk)
    if not m:
        return None
    try:
        deger = float(m.group(1).replace(",", "."))
    except ValueError:
        return None
    if deger <= 0:
        return None
    if m.group(2) in ("km", "kilometre"):
        deger *= 1000.0
    deger_str = str(int(deger)) if deger == int(deger) else f"{deger:g}"
    return f"{deger_str} m"


def _mesafe_celisir_mi(da, db):
    """İki mesafe değeri ('500 m' vs '1 m') belirgin biçimde çelişiyor mu (en az 2 kat ve >= 5 m fark)?"""
    try:
        va = float(da.split()[0])
        vb = float(db.split()[0])
    except (ValueError, IndexError):
        return False
    if va <= 0 or vb <= 0:
        return False
    return abs(va - vb) >= 5.0 and max(va, vb) >= 2.0 * min(va, vb)
_YAZI_BIRLER = {
    "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
}
_YAZI_ONLAR = {
    "on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50,
    "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90,
}
_YAZI_CARPAN = {"yüz": 100, "bin": 1000, "milyon": 1000000}
_YAZI_SAYI_SOZ = set(_YAZI_BIRLER) | set(_YAZI_ONLAR) | set(_YAZI_CARPAN)
_YAZI_PARA_RE = re.compile(
    r"\b((?:(?:" + "|".join(sorted(_YAZI_SAYI_SOZ, key=len, reverse=True)) + r")\s+)+)(lira|tl|dolar|euro)\b"
)


def _yaziyla_sayi_deger(parcalar):
    """['beş', 'bin'] -> 5000, ['iki', 'yüz', 'elli'] -> 250, ['yirmi', 'beş', 'bin'] -> 25000."""
    toplam = 0
    grup = 0
    for w in parcalar:
        if w in _YAZI_BIRLER:
            grup += _YAZI_BIRLER[w]
        elif w in _YAZI_ONLAR:
            grup += _YAZI_ONLAR[w]
        elif w == "yüz":
            grup = (grup or 1) * 100
        elif w in ("bin", "milyon"):
            carp = _YAZI_CARPAN[w]
            toplam += (grup or 1) * carp
            grup = 0
    return toplam + grup


def _para_tutari_bul(cumle_kucuk):
    """Rakamlı ('5000 lira', '5.000 TL', '5 bin TL') veya yazıyla ('beş bin lira') para tutarını
    kanonik '5000 TL' / '20000 dolar' biçiminde döndürür; yoksa None."""
    if not cumle_kucuk:
        return None
    m = _PARA_TUTAR.search(cumle_kucuk)
    if m:
        ham_sayi, carpan, birim = m.group(1), m.group(2), m.group(3)
        # Türkçe binlik ayraç: "20.000" -> 20000
        if "." in ham_sayi and len(ham_sayi.split(".")[-1]) == 3:
            sayi_str = ham_sayi.replace(".", "")
        else:
            sayi_str = ham_sayi.replace(",", ".")
        try:
            deger = float(sayi_str)
        except ValueError:
            deger = 0.0
        if carpan == "bin":
            deger *= 1000
        elif carpan == "milyon":
            deger *= 1000000
        birim_norm = "TL" if birim in ("lira", "tl") else birim
        if deger > 0:
            deger_str = str(int(deger)) if deger == int(deger) else f"{deger:g}"
            return f"{deger_str} {birim_norm}"
    m_y = _YAZI_PARA_RE.search(cumle_kucuk)
    if m_y:
        parcalar = m_y.group(1).strip().split()
        birim = m_y.group(2)
        deger = _yaziyla_sayi_deger(parcalar)
        if deger > 0:
            birim_norm = "TL" if birim in ("lira", "tl") else birim
            return f"{int(deger)} {birim_norm}"
    return None
_SILAH_NESNE = (
    "silah", "tabanca", "tüfek", "bıçak", "çakı", "sopa",
    "levye", "demirkesici", "tornavida", "balyoz", "çekiç", "satır", "pala",
    "balta", "keser", "pense", "kerpeten", "matkap", "testere", "maymuncuk",
    "muşta", "cop", "bibergazı", "elektroşok", "kelepçe", "kesicialet", "camkesici", "sprey",
)
_SILAH_KOK_HARITA = (
    ("silah", "silah"), ("tabanca", "tabanca"), ("tüfek", "tüfek"), ("tüfeğ", "tüfek"),
    ("bıçak", "bıçak"), ("bıçağ", "bıçak"), ("çakı", "çakı"), ("sopa", "sopa"),
    ("levye", "levye"), ("demirkesici", "demir kesici"), ("tornavida", "tornavida"),
    ("balyoz", "balyoz"), ("çekiç", "çekiç"), ("çekic", "çekiç"), ("satır", "satır"),
    ("pala", "pala"), ("balta", "balta"), ("keser", "keser"), ("pense", "pense"),
    ("kerpeten", "kerpeten"), ("matkap", "matkap"), ("matkab", "matkap"), ("testere", "testere"),
    ("maymuncuk", "maymuncuk"), ("maymuncuğ", "maymuncuk"), ("muşta", "muşta"),
    ("cop", "cop"), ("bibergaz", "biber gazı"), ("elektroşok", "elektroşok"),
    ("kelepçe", "kelepçe"), ("kesicialet", "kesici alet"),
    ("camkesici", "cam kesici"), ("sprey", "sprey"),
)
_KESICI_ALET_ANAHTARLAR = {"silah:bıçak", "silah:çakı", "silah:satır", "silah:pala", "silah:balta", "silah:keser"}
_PLAKA_HAM_RE = re.compile(r"\b(0[1-9]|[1-7]\d|8[01])\s+([a-zçğıöşü]{1,3})\s+(\d{2,4})\b")
_PLAKA_MASKE_RE = re.compile(r"\[plaka_\d+\]")


def _silah_anahtar_eslesir(a_anahtar, a_olumlu, b_anahtar, b_olumlu):
    """Aynı silah/alet türü veya üst kavram ('kesici alet' yok <-> 'çakı/bıçak' var)."""
    if a_anahtar == b_anahtar:
        return True
    if a_anahtar == "silah:kesici alet" and not a_olumlu and b_olumlu and b_anahtar in _KESICI_ALET_ANAHTARLAR:
        return True
    if b_anahtar == "silah:kesici alet" and not b_olumlu and a_olumlu and a_anahtar in _KESICI_ALET_ANAHTARLAR:
        return True
    return False
_AKSESUAR_ESKAL = (
    ("kapüşon", "kapüşonlu", "kapüşonsuz"),
    ("şapka", "şapkalı", "şapkasız"),
    ("bere", "bereli", "beresiz"),
    ("eldiven", "eldivenli", "eldivensiz"),
    ("kask", "kasklı", "kasksız"),
    ("gözlük", "gözlüklü", "gözlüksüz"),
    ("mont", "montlu", "montsuz"),
    ("ceket", "ceketli", "ceketsiz"),
)
_SILAH_YOKLUK_FIIL = {"gör", "taşı", "taş", "bulun", "bulundur", "bul", "al", "getir", "ol", "sahip"}
_SILAH_SAHIPLIK_IPUCU = {"ruhsatlı", "ruhsatım", "evde", "evimde", "evinde", "evimizde", "koleksiyon"}
_SILAH_TASIMA_IPUCU = {"yanıma", "yanımda", "yanına", "yanında", "üzerime", "üzerimde", "üzerinde", "belimde", "cebimde", "elinde", "elimde"}
_SILAH_TASIMA_FIIL = {"al", "taşı", "taş", "getir", "götür"}
_SILAH_1T_IYELIK = ("silahım", "tabancam", "tüfeğim", "bıçağım", "çakım", "sopam")
KIMLIK_DESEN = re.compile(
    r"^(polis|memur|görevli|savcı|hakim|doktor|öğretmen|mühendis|avukat|bankacı|asker|hemşire|pilot|şoför)"
    r"(?:u|ü|ı|i|su|sü|sı|si)?(?:yum|yüm|yım|yim|um|üm|ım|im)$"
)
YAKINLIK_AILE = ("kardeş", "abi", "ağabey", "abla", "anne", "baba", "eş", "amca", "dayı", "teyze", "hala", "kuzen", "akraba")
YAKINLIK_TANISIK = YAKINLIK_AILE + ("arkadaş", "komşu", "dost", "sevgili", "nişanlı", "müdür", "patron", "ortak")
_IYELIK_1T = re.compile(r"(?:ım|im|um|üm|m)(?:la|le|dan|den|da|de|ı|i|u|ü)?$")
_ESKI_ZAMAN_IPUCU = {"eskiden", "önceden", "önce", "artık", "şimdi", "sonra"}
# Zaman bildiren kelimeler bağlam sayılmaz (zaman ayrı tutulur)
ZAMAN_SOZLERI = {
    "dün", "bugün", "yarın", "sabah", "öğle", "öğlen", "öğleden", "sonra", "akşam", "akşamüstü",
    "gece", "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar", "geçen",
    "hafta", "ay", "yıl", "sene", "evvelsi", "gün", "günü", "buçuk", "önceki",
    "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz", "on",
}
BAGLAC = {"ama", "fakat", "ve", "ancak", "ki", "çünkü", "veya", "sonra", "lakin", "oysa"}
BAGLAC_DUR = BAGLAC - {"ve", "veya"}
YAN_CUMLE_BAGLACI = {"ama", "fakat", "ancak", "lakin", "çünkü", "oysa", "oysaki"}
TAHMIN = {"sanırım", "sanıyorum", "sanırsam", "belki", "galiba", "herhalde", "zannedersem", "zannediyorum",
          "muhtemelen", "tahminen", "tahminimce", "olasılıkla", "yanılmıyorsam", "sanki"}
_TAHMIN_IFADELERI = (
    "hatırladığım kadarıyla", "yanlış hatırlamıyorsam", "aklımda kaldığı kadarıyla",
    "emin değilim", "tam hatırlamıyorum", "net hatırlamıyorum", "tahmin ediyorum",
)
SORU_EKI = re.compile(r"^m[ıiuü](?:sın|sin|sun|sün|yım|yim|yum|yüm|yız|yiz|yuz|yüz|sınız|siniz|"
                      r"sunuz|sünüz|y?d[ıiuü][mnk]?|y?d[ıiuü]nız|y?d[ıiuü]niz)?$")
ZAMIR_OZNE = {"o", "onlar", "bu", "şu"}
# "o akşam", "bu sabah", "şu an": işaret sıfatı + zaman sözü özne zamiri değildir.
_ISARET_ZAMAN_SOZU = ZAMAN_SOZLERI | {"saat", "saatte", "saatlerde", "an", "anda", "sırada", "sırlarda", "esnada", "vakit", "gün", "tarih", "tarihte"}


def _ozne_zamiri_var(kel, idx):
    """kel[:idx] içinde gerçek özne zamiri ('O dün geldi') var mı? 'O akşam' gibi işaret sıfatları sayılmaz."""
    for j in range(min(idx, len(kel))):
        if kel[j][0] in ZAMIR_OZNE and not kel[j][1]:
            sonraki = kel[j + 1][0] if j + 1 < len(kel) else ""
            if sonraki in _ISARET_ZAMAN_SOZU:
                continue
            return True
    return False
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
    ["nın", "nin", "nun", "nün", "dan", "den", "tan", "ten", "yla", "yle", "la", "le",
     "yı", "yi", "yu", "yü", "ya", "ye", "da", "de", "ta", "te"], key=len, reverse=True)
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


_YER_UNVAN_HARIC = {
    "bey", "hanım", "abla", "abi", "ağabey", "amca", "dayı", "teyze", "hala",
    "müdür", "avukat", "savcı", "hakim", "doktor", "komiser", "memur", "usta",
    "hoca", "şüpheli", "tanık", "mağdur", "müşteki",
}


def _yer_olumlu(kok, ek):
    """("evdeydim", "") ya da ("ankara", "daydım") -> (yer, kişi); değilse None."""
    if ek:
        if kok in _YER_UNVAN_HARIC:
            return None
        m = YER_EKI_OLUMLU.match(ek)
        return (kok, _KISI[m.group(1)]) if m else None
    m = YER_OLUMLU.match(kok)
    if m and m.group(1) not in ("birlik", "beraber", "yanım", "yanın") and m.group(1) not in _YER_UNVAN_HARIC:
        return (m.group(1), _KISI[m.group(2)])
    return None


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


_AKTARMA_FIILI = re.compile(
    r"^(?:dedi|demiş|diyor|söyledi|söylemiş|söylüyor|anlattı|anlatmış|anlatıyor|"
    r"belirtti|belirtmiş|bildirdi|bildirmiş|iddia|ifade|"
    r"aktardı|aktarmış|yazdı|yazmış|ekledi|eklemiş|konuştu|konuşmuş|bağırdı|sordu)$"
)
_DOLAYLI_AKTARIM = re.compile(
    r"\bdiye\s+(?:\w+\s+)?(?:dedi|demiş|diyor|söyledi|söylemiş|söylüyor|"
    r"anlattı|anlatmış|anlatıyor|belirtti|belirtmiş|bildirdi|bildirmiş|"
    r"aktardı|aktarmış|yazdı|yazmış|ekledi|eklemiş|konuştu|konuşmuş|bağırdı|sordu|"
    r"iddia\s+etti|iddia\s+etmiş|ifade\s+etti|ifade\s+etmiş)\b"
)
_YALIN_SORU_EKI = {"mı", "mi", "mu", "mü"}


def iddia_cikarilmaz(cumle):
    """Soru, tahmin ya da tırnaklı/tırnaksız aktarma cümlesi mi? Bunlardan iddia çıkarılmaz.
    Neden ya da None döndürür."""
    if cumle.rstrip(" \"'”’»)").endswith("?"):
        return "soru"
    kel = [k for k, _ in kelimeler_ekli(cumle)]
    for i, k in enumerate(kel):
        if SORU_EKI.match(k):
            # Pekiştirme: "kırmızı mı kırmızı", "güzel mi güzel" soru değildir
            if k in _YALIN_SORU_EKI and 0 < i < len(kel) - 1 and kel[i - 1] == kel[i + 1]:
                continue
            return "soru"
    c_kucuk = kucult(cumle)
    if any(k in TAHMIN for k in kel) or any(ifade in c_kucuk for ifade in _TAHMIN_IFADELERI):
        return "tahmin"
    if _DOLAYLI_AKTARIM.search(c_kucuk):
        return "aktarma"
    if TIRNAK.search(cumle):
        dis_kel = [k for k, _ in kelimeler_ekli(TIRNAK.sub(" ", cumle))]
        if not dis_kel:
            return "aktarma"
        if any(_AKTARMA_FIILI.match(k) for k in dis_kel) and len(dis_kel) <= 5:
            return "aktarma"
    return None


def yan_cumleler(cumle):
    """Cümleyi virgül/noktalı virgül ve 'ama, fakat...' bağlaçlarında yan cümlelere böler.
    Dönüş: [[(kok, ek), ...], ...]. Tırnak içi aktarılan sözler önceden çıkarılır."""
    metin = TIRNAK.sub(" ", cumle)
    parcalar = []
    for p in re.split(r"[,;]|(?<!\d):|:(?!\d)", metin):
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


def _pekistirici_mi(kel, j):
    """kel[j] 'tek kuruş', 'bir kuruş', 'baştan sona' gibi pekiştirici ikilinin parçası mı?"""
    k = kel[j][0]
    onceki = kel[j - 1][0] if j > 0 else ""
    sonraki = kel[j + 1][0] if j + 1 < len(kel) else ""
    return (k, sonraki) in _INKAR_PEKISTIRICI_IKILI or (onceki, k) in _INKAR_PEKISTIRICI_IKILI


def baglam_cikar(kel, idx, baslangic=0):
    """Eylemden önceki en fazla 4 kelimeye bakar (Türkçede nesne eylemden önce gelir).
    Devrik cümlede fiilden önce bağlam yoksa fiilden sonrasına da bakar.
    've/veya' nesne zincirini koparmaz; yan cümle bağlacında veya başka bir eylemde durur.
    Tamlayan ("Ali'nin kardeşi") tamlananla birleşir: 'ali:kardeşin'.
    Geniş zaman zarfları, evrensel inkâr ve mutlak inkâr sözleri bağlam sayılmaz."""
    sonuc, son = [], None
    bakilan = 0
    for j in range(idx - 1, baslangic - 1, -1):
        k, ek = kel[j]
        if k in BAGLAC_DUR or eylem_ayrintili(k) or _yer_olumlu(k, ek):
            break
        if kapsam_sozu(kel, j) or k in MUTLAK_INKAR or govde(k) in MUTLAK_INKAR or _pekistirici_mi(kel, j):
            continue
        if k in HAFTA_KISMI and j > 0 and kel[j - 1][0] == "hafta":
            continue                      # "hafta sonu": zaman, bağlam değil (v0.1.3)
        if k in ALICI and not ek:
            sonuc.append(ALICI[k])
            son = None
            bakilan += 1
            if bakilan >= 4:
                break
            continue
        if ek in GENITIF and son is not None:
            sonuc[son] = f"{k}:{sonuc[son]}"
            continue
        if k in DURAK or k in ZAMAN_SOZLERI or k in _YAZI_SAYI_SOZ or k.isdigit() or len(k) < 3:
            continue
        if morfoloji.zarf_fiil_cozumle(k):
            continue
        sonuc.append(govde(k))
        son = len(sonuc) - 1
        bakilan += 1
        if bakilan >= 4:
            break
    # Devrik cümle: fiilden önce hiç bağlam yoksa (ve alt dilim taraması değilse) fiilden sonraki nesneleri tara
    if not sonuc and baslangic == 0:
        bakilan = 0
        bekleyen_genitif = None
        for j in range(idx + 1, len(kel)):
            k, ek = kel[j]
            if k in BAGLAC_DUR or eylem_ayrintili(k) or _yer_olumlu(k, ek):
                break
            if kapsam_sozu(kel, j) or k in MUTLAK_INKAR or govde(k) in MUTLAK_INKAR or _pekistirici_mi(kel, j):
                continue
            if k in HAFTA_KISMI and j > 0 and kel[j - 1][0] == "hafta":
                continue
            if k in ALICI and not ek:
                sonuc.append(ALICI[k])
                bekleyen_genitif = None
                bakilan += 1
                if bakilan >= 4:
                    break
                continue
            if ek in GENITIF:
                bekleyen_genitif = k
                continue
            if k in DURAK or k in ZAMAN_SOZLERI or k in _YAZI_SAYI_SOZ or k.isdigit() or len(k) < 3:
                continue
            if morfoloji.zarf_fiil_cozumle(k):
                continue
            g = govde(k)
            if bekleyen_genitif:
                g = f"{bekleyen_genitif}:{g}"
                bekleyen_genitif = None
            sonuc.append(g)
            bakilan += 1
            if bakilan >= 4:
                break
    return set(sonuc)


_ABLATIF_EKI = re.compile(r"^(?:dan|den|tan|ten)$")
_ABLATIF_KOK = re.compile(r"^(.+?)(?:dan|den|tan|ten)$")


_MEKAN_KONUM_YON = ("önünde", "çıkışında", "girişinde", "karşısında", "içinde", "yanında", "arkasında")
_MEKAN_IYELIK_GENITIF = re.compile(r"(?:nın|nin|nun|nün|ın|in|un|ün|sı|si|su|sü)$")


def _mekan_koku(k):
    """'galerisi', 'otoparkın', 'postanenin' -> BILINEN_MEKANLAR içindeki kök; yoksa None."""
    if k in BILINEN_MEKANLAR:
        return k
    g = govde(k)
    if g in BILINEN_MEKANLAR:
        return g
    for aday in (k, g):
        kirpik = _MEKAN_IYELIK_GENITIF.sub("", aday)
        if kirpik and kirpik in BILINEN_MEKANLAR:
            return kirpik
    return None


def _yer_kelimesi_bul(kel, idx_haric=None, ablatif_dahil=False):
    """Cümledeki '-de/-da/-te/-ta' (ve ablatif_dahil=True ise '-dan/-den/-tan/-ten') konum bildiren mekân adını bulur."""
    for j, (k, ek) in enumerate(kel):
        if j == idx_haric:
            continue
        if ek and YER_EKI.match(ek):
            aday = k
        elif not ek:
            aday = yer_kok(k)
        else:
            aday = None
        if aday and aday in BILINEN_MEKANLAR:
            return aday
    # Genitif tamlama: "otoparkın çıkışında", "postanenin önünde", "galerinin hemen karşısında"
    for j, (k, ek) in enumerate(kel):
        if j == idx_haric:
            continue
        mk = _mekan_koku(k)
        if mk and any(kel[t][0] in _MEKAN_KONUM_YON for t in range(j + 1, min(j + 3, len(kel)))):
            return mk
    if ablatif_dahil:
        for j, (k, ek) in enumerate(kel):
            if j == idx_haric:
                continue
            if ek and _ABLATIF_EKI.match(ek):
                aday = k
            elif not ek:
                m_ab = _ABLATIF_KOK.match(k)
                aday = m_ab.group(1) if m_ab else None
            else:
                aday = None
            if aday and aday in BILINEN_MEKANLAR:
                return aday
    return None


def _eszamanli_mi(kel):
    sozler = [k for k, _ in kel]
    return any((sozler[j], sozler[j + 1]) in ESZAMANLI_IKILI for j in range(len(sozler) - 1))


def _yon_mekani(kel, idx):
    """'markete gittim', 'okula gittim', 'kahve içmeye gideceğim' ve devrik 'gitmedim ben ofise' -> hedef mekân/plan adı."""
    def _tara(indeksler):
        for j in indeksler:
            k, ek = kel[j]
            if k in BAGLAC or eylem_ayrintili(k):
                break
            if k in DURAK or k in ZAMAN_SOZLERI or len(k) < 3:
                continue
            if ek in ("a", "e", "ya", "ye"):
                if k in BILINEN_MEKANLAR:
                    return k
            elif not ek:
                # "kahve içmeye", "kayak yapmaya" -> etkinlik planı
                for mastar in ("maya", "meye"):
                    if k.endswith(mastar) and len(k) > len(mastar) + 1:
                        onceki = kel[j - 1][0] if j > 0 and kel[j - 1][0] not in DURAK and kel[j - 1][0] not in ZAMAN_SOZLERI else ""
                        return f"{onceki} {k[:-2]}".strip()
                for yek in ("ya", "ye", "a", "e"):
                    if k.endswith(yek) and len(k) - len(yek) >= 2:
                        kok = k[:-len(yek)]
                        if kok in BILINEN_MEKANLAR:
                            return kok
        return None

    hedef = _tara(range(idx - 1, max(idx - 5, -1), -1))
    if hedef:
        return hedef
    return _tara(range(idx + 1, min(idx + 6, len(kel))))


def _konu_bul(kel):
    """Cümledeki ana konuyu bulur ('hesabım' -> 'hesap', 'kartınız' -> 'kart')."""
    for k, _ in kel:
        for kk in KONU_KOKLERI:
            if k.startswith(kk):
                return KONU_KANONIK.get(kk, kk)
    return None


_YAZI_SAAT_HARITA = {
    "bir": 1, "iki": 2, "üç": 3, "dört": 4, "dörd": 4, "beş": 5, "altı": 6,
    "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10, "on bir": 11, "onbir": 11, "on iki": 12, "oniki": 12,
}
_YAZI_SAAT_PAT = "|".join(sorted(_YAZI_SAAT_HARITA, key=len, reverse=True))
_YAZI_SAAT_ARALIK = re.compile(
    rf"\b(?:(sabah|öğlen|öğle|akşamüstü|akşam|gece)\s+)?({_YAZI_SAAT_PAT})(?:['’]?(?:da|de|ta|te|dan|den|tan|ten))"
    rf"[^.\n]{{0,45}}?\b(?:(sabah|öğlen|öğle|akşamüstü|akşam|gece)\s+)?({_YAZI_SAAT_PAT})(?:['’]?(?:a|e|ya|ye))\s+kadar\b"
)
_YAZI_SAAT_ARASI = re.compile(
    rf"\b(?:saat\s+)?({_YAZI_SAAT_PAT})(?:le|la|\s+ile)\s+({_YAZI_SAAT_PAT})\s+(?:arası|arasında)\b"
)


def _saat_araligi_bul(metin_kucuk):
    """'20:00 ile 23:00 arası', '23:30'dan 02:00'ye kadar', '21:00'den sabaha kadar', '19:00-22:00'
    veya 'sabah dokuzda ... öğlen bire kadar' -> (s1, s2); yoksa None.
    Gece yarısını geçen aralıkları (örn. 23:30-02:00, 21:00-06:00) destekler."""
    for desen in _SAAT_ARALIK_DESENLER:
        m = desen.search(metin_kucuk)
        if not m:
            continue
        dk1 = int(m.group(2)) if m.group(2) else 0
        dk2 = int(m.group(4)) if m.group(4) else 0
        if not (0 <= dk1 < 60 and 0 <= dk2 < 60):
            continue
        s1 = int(m.group(1)) + dk1 / 60.0
        s2 = int(m.group(3)) + dk2 / 60.0
        if _gecerli_saat_araligi(s1, s2):
            return (s1, s2)
    m_d = _SAAT_ARALIK_DILIM_RE.search(metin_kucuk)
    if m_d:
        dk1 = int(m_d.group(2)) if m_d.group(2) else 0
        if 0 <= dk1 < 60:
            s1 = int(m_d.group(1)) + dk1 / 60.0
            bitis_anahtar = re.sub(r"\s+", " ", m_d.group(3))
            s2 = _SAAT_ARALIK_DILIM_BITIS.get(bitis_anahtar)
            if s2 is not None and _gecerli_saat_araligi(s1, s2):
                return (s1, s2)
    m_y = _YAZI_SAAT_ARALIK.search(metin_kucuk)
    if m_y:
        d1, w1, d2, w2 = m_y.group(1), m_y.group(2), m_y.group(3), m_y.group(4)
        s1 = float(_YAZI_SAAT_HARITA[w1])
        s2 = float(_YAZI_SAAT_HARITA[w2])
        if d1:
            s1 = saat_24_norm(s1, d1)
        if d2:
            s2 = saat_24_norm(s2, d2)
        if d2 in ("öğlen", "öğle") and s2 < 12.0:
            s2 += 12.0
        if s2 <= s1 and s2 < 12.0 and not (s1 >= 18.0 and d2 == "sabah"):
            s2 += 12.0
        if _gecerli_saat_araligi(s1, s2):
            return (s1, s2)
    m_ya = _YAZI_SAAT_ARASI.search(metin_kucuk)
    if m_ya:
        s1 = float(_YAZI_SAAT_HARITA[m_ya.group(1)])
        s2 = float(_YAZI_SAAT_HARITA[m_ya.group(2)])
        if s1 <= 8.0 and s2 <= 11.0 and "sabah" not in metin_kucuk and "gece" not in metin_kucuk:
            s1 += 12.0
            s2 += 12.0
        if _gecerli_saat_araligi(s1, s2):
            return (s1, s2)
    m_it = re.search(
        r"(?:saat\s+)?(\d{1,2})(?:[:.](\d{2}))?(?:['’]?(?:dan|den|tan|ten))\s+(?:itibaren|beri)\b",
        metin_kucuk,
    )
    if m_it:
        dk1 = int(m_it.group(2)) if m_it.group(2) else 0
        h1 = int(m_it.group(1))
        if 0 <= h1 < 24 and 0 <= dk1 < 60:
            return (h1 + dk1 / 60.0, 24.0)
    return None


def _saat_noktali_bul(metin_kucuk):
    """'21:30' veya TDK biçimi '21.30' -> 21.5; aralık ifadesi değilse tek saat döndürür."""
    if _saat_araligi_bul(metin_kucuk) is not None:
        return None
    for desen in (_SAAT_NOKTALI, _SAAT_TDK_NOKTA):
        m = desen.search(metin_kucuk)
        if not m:
            continue
        h, dk = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 24 and 0 <= dk < 60 and not (h == 24 and dk > 0):
            return h + dk / 60.0
    return None


def _ek_iddialar_cikar(kel, ortak, cumle_kucuk=""):
    """Adım 4 + Soruşturma: Zıt durum, varlık, kimlik, yakınlık, refakat (yalnızlık), eşkal (renk/sayı/silah) çıkarır."""
    ekler = []
    sozler = [k for k, _ in kel]
    konu = _konu_bul(kel)

    # 1) Zıt durumlar: "Hesabım güvende" / "Hesabım tehlikede", "Kartınız aktif / iptal", "Ücretsiz / 500 lira"
    if konu:
        for j, k in enumerate(sozler):
            zd = ZIT_DURUM_KELIME.get(k)
            if zd is None and len(k) > 5 and k.endswith(("dir", "dır", "dur", "dür", "tir", "tır", "tur", "tür")):
                zd = ZIT_DURUM_KELIME.get(k[:-3])
            if zd is not None:
                eksen, deger = zd
                if j + 1 < len(sozler) and DEGIL.match(sozler[j + 1]):
                    deger = not deger
                ekler.append({"tur": "durum", "anahtar": f"{konu}:{eksen}", "olumlu": deger,
                              "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
        if "sorun" in sozler and any(x in ("yok", "yoktur", "yoktu") for x in sozler):
            ekler.append({"tur": "durum", "anahtar": f"{konu}:aktiflik", "olumlu": True,
                          "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
        if konu == "işlem" and (_para_tutari_bul(cumle_kucuk) or (
                any(x in ("lira", "tl", "dolar", "euro") for x in sozler) and any(x.isdigit() for x in sozler))):
            ekler.append({"tur": "durum", "anahtar": "işlem:ucret", "olumlu": True,
                          "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})

    # 2) Telefonumdan/telefonla aradım -> telefon aktif/açık
    if any(k.startswith(("telefonum", "telefonla", "telefondan")) for k in sozler) and any(
            (eylem_ayrintili(k) or {}).get("kok") in ("ara", "mesaj", "gönder", "konuş") and (eylem_ayrintili(k) or {}).get("olumlu")
            for k in sozler):
        ekler.append({"tur": "durum", "anahtar": "telefon:aktiflik", "olumlu": True,
                      "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})

    # 3) Varlık: "Arabam yoktu" <-> "Arabamla eve döndüm" / "Arabam var"
    for j, (k, ek) in enumerate(kel):
        if k.startswith("arabam") and not ek:
            sonraki = sozler[j + 1] if j + 1 < len(sozler) else ""
            if YOK.match(sonraki) or sonraki == "yok":
                ekler.append({"tur": "varlik", "anahtar": "araba", "olumlu": False,
                              "kip": "geçmiş" if YOK.match(sonraki) else "genel", "kisi": "1t", "baglam": set(), **ortak})
            elif k in ("arabamla", "arabamdan", "arabamda") or sonraki in ("var", "vardı"):
                ekler.append({"tur": "varlik", "anahtar": "araba", "olumlu": True,
                              "kip": "geçmiş" if k != "arabam" or sonraki == "vardı" else "genel",
                              "kisi": "1t", "baglam": set(), **ortak})
        # 3b) Genel iyelikli varlık/yokluk: "Ali'ye hiç borcum yok" <-> "Ali'ye 50 bin lira borcum var"
        elif not ek:
            var_tur = next((v for on_ek, v in _VARLIK_IYELIK if k == on_ek), None)
            if var_tur:
                pencere = sozler[j + 1:j + 3]
                yok_mu = any(x in ("yok", "yoktur") or YOK.match(x) for x in pencere)
                var_mi = any(x in ("var", "vardır", "vardı", "varmış") for x in pencere)
                if yok_mu or var_mi:
                    hedef_baglam = set()
                    evrensel_v = False
                    for pk, pek in kel[:j]:
                        if EVRENSEL.match(pk):
                            evrensel_v = True
                        elif pek in ("a", "e", "ya", "ye") and pk not in DURAK and pk not in ZAMAN_SOZLERI and len(pk) >= 3:
                            hedef_baglam.add(govde(pk))
                    ekler.append({
                        "tur": "varlik", "anahtar": var_tur, "olumlu": bool(var_mi and not yok_mu),
                        "kip": "genel", "kisi": "1t", "baglam": hedef_baglam,
                        "evrensel": evrensel_v, **ortak,
                    })

    # 4) Kimlik / meslek: "Ben polis memuruyum" <-> "Ben banka görevlisiyim"
    if not (set(sozler) & _ESKI_ZAMAN_IPUCU):
        for j, k in enumerate(sozler):
            m = KIMLIK_DESEN.match(k)
            if m:
                onceki = sozler[j - 1] if j > 0 and sozler[j - 1] not in DURAK else ""
                rol = f"{onceki} {m.group(1)}".strip()
                ekler.append({"tur": "kimlik", "anahtar": rol, "olumlu": True,
                              "kip": "şimdiki", "kisi": "1t", "baglam": set(), **ortak})

    # 5) Yakınlık / tanıma: "Ali benim eski iş arkadaşım" -> tanı(ali, True); "Ali benim kardeşim" -> akraba(ali, True)
    ozel_kisi = None
    for k, ek in kel:
        if k not in DURAK and k not in ZAMAN_SOZLERI and not eylem_ayrintili(k) and len(k) >= 3:
            if k not in ("benim", "eski", "yeni", "bir", "hiç") and not any(k.startswith(y) for y in YAKINLIK_TANISIK):
                ozel_kisi = govde(k)
                break
    if ozel_kisi:
        for j, k in enumerate(sozler):
            if k.startswith("akrabalı") and j + 1 < len(sozler) and (sozler[j + 1] in ("yok", "yoktur") or YOK.match(sozler[j + 1])):
                ekler.append({"tur": "durum", "anahtar": f"akraba:{ozel_kisi}", "olumlu": False,
                              "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
            elif any(k.startswith(y) and k.endswith(("ım", "im", "um", "üm", "m",
                                                     "ız", "iz", "uz", "üz", "yız", "yiz", "yuz", "yüz",
                                                     "tık", "tik", "tuk", "tük", "dık", "dik", "duk", "dük")) for y in YAKINLIK_TANISIK):
                if not (j + 1 < len(sozler) and DEGIL.match(sozler[j + 1])):
                    ekler.append({"tur": "eylem", "anahtar": "tanı", "olumlu": True,
                                  "baglam": {ozel_kisi}, "kip": "şimdiki", "kisi": "1t", "suruyor": False, **ortak})
                    if any(k.startswith(y) for y in YAKINLIK_AILE):
                        ekler.append({"tur": "durum", "anahtar": f"akraba:{ozel_kisi}", "olumlu": True,
                                      "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})

    # 6) Soruşturma — Şehir / yurt dışı alibisi ("şehir dışındaydım", "yurt dışındaydım")
    for j in range(len(sozler) - 1):
        if sozler[j] in ("şehir", "yurt", "il") and sozler[j + 1].startswith("dışınday"):
            dis_kel = sozler[j + 1]
            if dis_kel.endswith(("dım", "ım")):
                dis_kisi = "1t"
            elif dis_kel.endswith(("dık", "ız")):
                dis_kisi = "1ç"
            elif dis_kel.endswith(("dınız", "sınız")):
                dis_kisi = "2ç"
            elif dis_kel.endswith(("dın", "sın")):
                dis_kisi = "2t"
            else:
                dis_kisi = "3t"
            dis_baglam = baglam_cikar(kel, j) if dis_kisi.startswith("3") else set()
            ekler.append({"tur": "yer", "anahtar": f"{sozler[j]}_dışı", "olumlu": True,
                          "kip": "geçmiş", "kisi": dis_kisi, "baglam": dis_baglam,
                          **{**ortak, "butun": True}})

    # 7) Soruşturma — Yalnızlık / Birliktelik (Refakat)
    yalniz_1t = (
        any(k in ("yalnızdım", "yalnızım") for k in sozler)
        or any(sozler[j] == "tek" and j + 1 < len(sozler) and sozler[j + 1].startswith("başım") for j in range(len(sozler)))
    )
    yalniz_var = (
        yalniz_1t
        or any(sozler[j] == "kimse" and j + 1 < len(sozler) and (sozler[j + 1] in ("yok", "yoktu") or YOK.match(sozler[j + 1])) for j in range(len(sozler)))
    )
    birlikte_1t = (
        any(k in ("birlikteydik", "beraberdik", "birlikteydim", "beraberdim") for k in sozler)
        or ("yanımda" in sozler and any(x in ("vardı", "var", "oturuyordu", "duruyordu") for x in sozler))
        or (any(k in ("birlikte", "beraber") for k in sozler) and not any(x in ("değil", "değildim", "yoktu") for x in sozler))
        or (
            any(k in ("bizde", "evimizde", "bende", "evimde") for k in sozler)
            and any(k in ("misafir", "kaldı", "kaldılar", "geldi", "geldiler", "oturuyordu", "oturuyorlardı", "vardı") for k in sozler)
            and not any(x in ("değil", "değildi", "yok", "yoktu", "kalmadı", "gelmedi") for x in sozler)
        )
    )
    if not birlikte_1t and "ile" in sozler:
        ile_idx = sozler.index("ile")
        once_ile = sozler[ile_idx - 1] if ile_idx > 0 else ""
        once_govde = govde(once_ile) if once_ile else ""
        if (once_ile and not once_ile.isdigit() and len(once_ile) >= 3
                and once_ile not in DURAK and once_ile not in ZAMAN_SOZLERI
                and once_govde not in _ILE_ESYA_HARIC and once_govde not in BILINEN_MEKANLAR):
            for x in sozler[ile_idx + 1:]:
                ex = eylem_ayrintili(x)
                if ex and ex["olumlu"] and ex["kisi"] in ("1t", "1ç") and ex["kok"] in _SOSYAL_ILE_FIIL:
                    if ex["kok"] == "konuş" and any(w.startswith("telefon") for w in sozler):
                        continue
                    birlikte_1t = True
                    break
    if yalniz_var:
        ekler.append({"tur": "refakat", "anahtar": "birliktelik", "olumlu": False,
                      "kip": "geçmiş", "kisi": "1t", "baglam": set(), **ortak})
    elif birlikte_1t:
        ekler.append({"tur": "refakat", "anahtar": "birliktelik", "olumlu": True,
                      "kip": "geçmiş", "kisi": "1t", "baglam": set(), **ortak})
    # İsim cümlesinde konum + 1. kişi yalnızlık/birliktelik ("evde tek başımaydım", "evde yalnızdım")
    if yalniz_1t or birlikte_1t:
        konum_y = _yer_kelimesi_bul(kel)
        if konum_y:
            ekler.append({"tur": "yer", "anahtar": konum_y, "olumlu": True,
                          "kip": "geçmiş", "kisi": "1t", "baglam": set(),
                          "kaynak": "refakat_konum", **ortak})

    # 8) Soruşturma — Eşkal: Renk + Nesne ("kırmızı araba", "araba kırmızıydı", "araba kırmızı değil maviydi") ve Kaçış Aracı Türü
    # Olumsuz fiilli/yokluk cümlelerinden ("siyah arabayı görmedim") olumlu eşkal tarifi çıkarılmaz.
    # Ancak "X değil Y" sıfat/renk dışlama yapısında ("araba kırmızı değil maviydi") Y rengi olumlu olarak çıkarılır.
    eskal_yok_veya_fiil_olumsuz = (
        any(x in ("yok", "yoktu", "yoktur", "yokmuş") for x in sozler)
        or any((eylem_ayrintili(x) or {}).get("olumlu") is False for x in sozler)
    )
    degil_idx_eskal = next((j for j, x in enumerate(sozler) if DEGIL.match(x)), None)
    if not eskal_yok_veya_fiil_olumsuz and degil_idx_eskal is not None:
        # "Araba kırmızı değil maviydi" / "Kırmızı değil mavi arabaydı" -> değil sonrasındaki renk
        once_renk = any(_renk_koku(x) for x in sozler[:degil_idx_eskal])
        sonra_renk = next((_renk_koku(x) for x in sozler[degil_idx_eskal + 1:] if _renk_koku(x)), None)
        if once_renk and sonra_renk:
            nesne = next((_eskal_nesne_koku(x) for x in sozler if _eskal_nesne_koku(x)), None)
            if nesne:
                anahtar_nesne = "arac" if nesne in ARAC_TURLERI else nesne
                ekler.append({"tur": "eskal", "anahtar": f"renk:{anahtar_nesne}", "deger": sonra_renk,
                              "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
                if nesne in ARAC_TURLERI:
                    ekler.append({"tur": "eskal", "anahtar": "arac_turu", "deger": ARAC_KANONIK.get(nesne, nesne),
                                  "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
    elif not eskal_yok_veya_fiil_olumsuz:
        renk_bulundu = False
        for j, k in enumerate(sozler):
            hedef_k = _eskal_nesne_koku(k)
            if hedef_k and hedef_k in ARAC_TURLERI:
                arac_ad = ARAC_KANONIK.get(hedef_k, hedef_k)
                ekler.append({"tur": "eskal", "anahtar": "arac_turu", "deger": arac_ad,
                              "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
            rk = _renk_koku(k)
            if rk:
                # 1) Sıfat + isim: "kırmızı araba"
                for offset in (1, 2):
                    if j + offset < len(sozler):
                        hedef = _eskal_nesne_koku(sozler[j + offset])
                        if hedef:
                            anahtar_nesne = "arac" if hedef in ARAC_TURLERI else hedef
                            ekler.append({"tur": "eskal", "anahtar": f"renk:{anahtar_nesne}", "deger": rk,
                                          "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
                            renk_bulundu = True
                            break
                # 2) İsim + renk yüklemi: "Araba kırmızıydı"
                if not renk_bulundu:
                    for offset in (1, 2, 3):
                        if j - offset >= 0:
                            hedef = _eskal_nesne_koku(sozler[j - offset])
                            if hedef:
                                anahtar_nesne = "arac" if hedef in ARAC_TURLERI else hedef
                                ekler.append({"tur": "eskal", "anahtar": f"renk:{anahtar_nesne}", "deger": rk,
                                              "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
                                break

    # 8b) Soruşturma — Eşkal: Maske / yüz görünürlüğü ("maskeli" / "maske vardı" <-> "yüzü tamamen açıktı")
    maske_olumsuz = any(k.startswith("maske") for k in sozler) and (
        any(x in ("yok", "yoktu") for x in sozler)
        or any((eylem_ayrintili(x) or {}).get("olumlu") is False for x in sozler)
    )
    maske_olumlu = (
        any(k.startswith("maskeli") for k in sozler)
        or (
            any(k.startswith("maske") for k in sozler)
            and not maske_olumsuz
            and any(x.startswith(("var", "tak")) for x in sozler)
        )
        or any(
            sozler[j].startswith("yüz")
            and any(sozler[t].startswith("kapalı") for t in range(j + 1, min(j + 4, len(sozler))))
            for j in range(len(sozler))
        )
    )
    yuz_acik = (
        any(k.startswith("maskesiz") for k in sozler)
        or any(
            sozler[j].startswith("yüz")
            and any(sozler[t].startswith("açık") for t in range(j + 1, min(j + 4, len(sozler))))
            for j in range(len(sozler))
        )
        or maske_olumsuz
    )
    if maske_olumlu:
        ekler.append({"tur": "eskal", "anahtar": "maske", "deger": "maskeli",
                      "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
    elif yuz_acik:
        ekler.append({"tur": "eskal", "anahtar": "maske", "deger": "yüzü açık",
                      "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})

    # 8c) Soruşturma — Eşkal: Genel aksesuar / başlık ("kapüşonlu" <-> "kapüşon takmadım", "eldivenli" <-> "eldivensiz")
    for ak_kok, ak_li, ak_siz in _AKSESUAR_ESKAL:
        ak_olumsuz = any(k.startswith(ak_kok) and not k.startswith(ak_li) for k in sozler) and (
            any(x in ("yok", "yoktu", "değil", "değildi") for x in sozler)
            or any((eylem_ayrintili(x) or {}).get("olumlu") is False for x in sozler)
        )
        ak_olumlu = (
            any(k.startswith(ak_li) for k in sozler)
            or (
                any(k.startswith(ak_kok) for k in sozler)
                and not ak_olumsuz
                and any(x.startswith(("var", "tak", "giy")) for x in sozler)
            )
        )
        ak_yok = any(k.startswith(ak_siz) for k in sozler) or ak_olumsuz
        if ak_olumlu:
            ekler.append({"tur": "eskal", "anahtar": f"aksesuar:{ak_kok}", "deger": f"{ak_kok} var",
                          "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
        elif ak_yok:
            ekler.append({"tur": "eskal", "anahtar": f"aksesuar:{ak_kok}", "deger": f"{ak_kok} yok",
                          "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})

    # 9) Soruşturma — Eşkal: Kişi sayısı ("iki kişiydiler", "2 maskeli kişi" <-> "dört kişiydiler")
    for j in range(len(sozler) - 1):
        sonraki = sozler[j + 1]
        ucuncu = sozler[j + 2] if j + 2 < len(sozler) else ""
        kisi_sonra = sonraki.startswith(("kişi", "şahıs")) or (
            ucuncu.startswith(("kişi", "şahıs")) and not sonraki.isdigit() and sonraki not in SAYI_SOZLER
        )
        if kisi_sonra:
            sayi = int(sozler[j]) if sozler[j].isdigit() else SAYI_SOZLER.get(sozler[j])
            if sayi and 1 <= sayi <= 20:
                ekler.append({"tur": "eskal", "anahtar": "kisi_sayisi", "deger": str(sayi),
                              "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})

    # "yanında bir kişi daha bekliyordu" -> 2 kişi
    if any(
        sozler[j] == "yanında" and j + 2 < len(sozler)
        and sozler[j + 1] in ("bir", "1") and sozler[j + 2].startswith(("kişi", "şahıs", "biri"))
        and any(sozler[t] == "daha" for t in range(j + 2, min(j + 5, len(sozler))))
        for j in range(len(sozler))
    ):
        ekler.append({"tur": "eskal", "anahtar": "kisi_sayisi", "deger": "2",
                      "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})

    # 10) Soruşturma — Silah / bıçak varlığı ("silah yoktu" <-> "elinde silah vardı / bıçağı vardı")
    # Yalnız varlık/taşıma/görme inkârı silahı "yok" yapar; "silahı çıkarmadım" silahın varlığını kabul eder.
    # Sahip (Ali'nin silahı vs benim silahım) ve kapsam (evde ruhsatlı sahiplik vs olay günü yanında taşıma) ayrılır.
    eklenen_silah_turleri = set()
    for kok_on, s_tur in _SILAH_KOK_HARITA:
        if s_tur in eklenen_silah_turleri:
            continue
        silah_idx = next((j for j, k in enumerate(sozler) if k.startswith(kok_on)), None)
        if silah_idx is not None:
            # "Silah sesini duydum" -> ses duyumu, silah varlığı/görülmesi değil
            if silah_idx + 1 < len(sozler) and sozler[silah_idx + 1].startswith(("ses", "patlama")):
                continue
            olumsuz_silah = any(
                x in ("yok", "yoktu", "yoktur", "yokmuş", "değil", "değildi", "değildir", "değilmiş", "görmedim")
                for x in sozler
            ) or (sozler.count("ne") >= 2)
            tasima_fiili = False
            for x in sozler:
                ex = eylem_ayrintili(x)
                if ex:
                    if ex["kok"] in _SILAH_TASIMA_FIIL:
                        tasima_fiili = True
                    if not ex["olumlu"] and ex["kok"] in _SILAH_YOKLUK_FIIL:
                        olumsuz_silah = True
            sahip = None
            for j in range(silah_idx):
                kj, ekj = kel[j]
                if ekj in GENITIF and kj not in ("ben", "biz", "olay", "gün", "gece") and len(kj) >= 3:
                    sahip = govde(kj)
                    break
            if sahip is None and ("benim" in sozler or any(k.startswith(_SILAH_1T_IYELIK) for k in sozler)):
                sahip = "ben"
            if (set(sozler) & _SILAH_TASIMA_IPUCU) or tasima_fiili:
                silah_kapsam = "tasima"
            elif set(sozler) & _SILAH_SAHIPLIK_IPUCU:
                silah_kapsam = "sahiplik"
            else:
                silah_kapsam = "genel"
            ekler.append({"tur": "durum", "anahtar": f"silah:{s_tur}", "olumlu": not olumsuz_silah,
                          "kip": "genel", "kisi": "ortak", "baglam": set(),
                          "sahip": sahip, "silah_kapsam": silah_kapsam, **ortak})
            eklenen_silah_turleri.add(s_tur)

    # 11) Soruşturma — Para tutarı ve para alımı çelişkisi
    # ("5000 lira verdim" <-> "20000 lira verdim", "hesabıma 50.000 TL geldi" <-> "hiç para almadım")
    yan_metin = re.sub(r"\b(\d{1,3})\s(\d{3})\b", r"\1.\2", " ".join(sozler))
    tutar_metin = _para_tutari_bul(yan_metin) if yan_metin else None
    para_var = bool(tutar_metin) or any(govde(x) in _PARA_ISARET_KELIME or x in _PARA_ISARET_KELIME for x in sozler)
    hesaba_bana = any(x in ("hesabıma", "hesabımıza", "bana", "bize") for x in sozler)
    borc_iade = any(x in ("geri", "iade") for x in sozler)
    if para_var:
        for k in sozler:
            e = eylem_ayrintili(k)
            if not e:
                continue
            kok = e["kok"]
            if e["olumlu"] and tutar_metin and kok in (_PARA_ODEME_FIIL | _PARA_ALIM_FIIL):
                tutar_kisi = "1t" if (kok == "gel" and hesaba_bana) else e["kisi"]
                ekler.append({"tur": "eskal", "anahtar": f"tutar:{kok}", "deger": tutar_metin,
                              "olumlu": True, "kip": e["zaman"], "kisi": tutar_kisi, "baglam": set(),
                              "borc_iade": borc_iade, **ortak})
            if kok in _PARA_ALIM_FIIL:
                if kok == "gel" and not hesaba_bana:
                    continue
                if kok == "çıkar" and not tutar_metin and "para" not in sozler:
                    continue
                alim_kisi = "1t" if (kok == "gel" and hesaba_bana) else e["kisi"]
                ekler.append({"tur": "durum", "anahtar": "para_alimi", "olumlu": e["olumlu"],
                              "kip": "genel", "kisi": alim_kisi, "baglam": set(), **ortak})
                break

    # 12) Mesafe / uzaklık beyanı ("500 metre uzaktaydım" <-> "1 metre mesafedeydim")
    mesafe_metin = _mesafe_metre_bul(cumle_kucuk) if cumle_kucuk else None
    if mesafe_metin:
        ekler.append({"tur": "eskal", "anahtar": "mesafe", "deger": mesafe_metin,
                      "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})

    # 13) Araç plakası eşkali ("[PLAKA_1]" vs "[PLAKA_2]" veya "34 MNP 812" vs "34 MNP 821")
    yan_duz = " ".join(sozler)
    m_pm = _PLAKA_MASKE_RE.search(yan_duz)
    if m_pm:
        ekler.append({"tur": "eskal", "anahtar": "plaka", "deger": m_pm.group(0).upper(),
                      "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
    else:
        m_ph = _PLAKA_HAM_RE.search(yan_duz)
        if m_ph:
            ekler.append({"tur": "eskal", "anahtar": "plaka",
                          "deger": f"{m_ph.group(1)} {m_ph.group(2).upper()} {m_ph.group(3)}",
                          "olumlu": True, "kip": "genel", "kisi": "ortak", "baglam": set(), **ortak})
    return ekler


_DUYUM_KALIPLARI = (
    "duydum ki", "duyduğuma göre", "bana söylediler", "bana söyledi", "söylediğine göre",
    "anlattığına göre", "söylentilere göre", "rivayete göre", "başkasından duydum",
    "bildiğim kadarıyla", "aktardığına göre", "dediğine göre",
    "bana anlatıldığı kadarıyla", "anlatıldığı kadarıyla", "söylenene göre",
)

_TUTANAK_DEGISIM = (
    (re.compile(r"\bmüşah[ae]de\s+ettim\b", re.IGNORECASE), "gördüm"),
    (re.compile(r"\bmüşah[ae]de\s+edildi\b", re.IGNORECASE), "görüldü"),
    (re.compile(r"\btespit\s+ettim\b", re.IGNORECASE), "gördüm"),
    (re.compile(r"\bikametimdeydim\b", re.IGNORECASE), "evdeydim"),
    (re.compile(r"\bikametimden\s+çıkmadım\b", re.IGNORECASE), "evden çıkmadım"),
    (re.compile(r"\bherhangi\s+bir\s+suretle\b", re.IGNORECASE), "hiç"),
    (re.compile(r"\bhiçbir\s+(?:şekilde|biçimde|surette|türlü)\b", re.IGNORECASE), "hiç"),
    (re.compile(r"\bsilahlıydı\b", re.IGNORECASE), "silah vardı"),
    (re.compile(r"\bsilahsızdı\b", re.IGNORECASE), "silah yoktu"),
    (re.compile(r"\bbıçaklıydı\b", re.IGNORECASE), "bıçak vardı"),
    # Yaygın tutanak yazım/imla varyasyonları ve yaklaşık saat kalıpları
    (re.compile(r"\byanlız(dım|dim|ım|im)\b", re.IGNORECASE), "yalnızdım"),
    (re.compile(r"\bcıkmadım\b", re.IGNORECASE), "çıkmadım"),
    (re.compile(r"\bgormedim\b", re.IGNORECASE), "görmedim"),
    (re.compile(r"\bgord[uü]m\b", re.IGNORECASE), "gördüm"),
    (re.compile(r"\bb[iı]cak\b", re.IGNORECASE), "bıçak"),
    (re.compile(r"\bdemir\s+kesici\w*\b", re.IGNORECASE), "demirkesici"),
    (re.compile(r"\bbiber\s+gaz[ıi]\w*\b", re.IGNORECASE), "bibergazı"),
    (re.compile(r"\bcam\s+kes(?:me|ici)\s+(?:elmas\w*|alet\w*)\b", re.IGNORECASE), "camkesici"),
    (re.compile(r"\b(?:kesici|delici)\s+alet\w*\b", re.IGNORECASE), "kesicialet"),
    (re.compile(r"\bfark\s+ettim\b", re.IGNORECASE), "gördüm"),
    (re.compile(r"\bfark\s+etmedim\b", re.IGNORECASE), "görmedim"),
    (re.compile(r"\bgörme\s+şansım\s+yoktu\b", re.IGNORECASE), "görmedim"),
    (re.compile(r"\bgörmem\s+mümkün\s+değildi\b", re.IGNORECASE), "görmedim"),
    (re.compile(r"\bdışarı(?:ya)?\s+adım\s+atmadım\b", re.IGNORECASE), "dışarı çıkmadım"),
    (re.compile(r"\b(?:ayaküstü\s+)?sohbet\s+ettik\b", re.IGNORECASE), "konuştuk"),
    (re.compile(r"\bimza\s+attım\b", re.IGNORECASE), "imzaladım"),
    (re.compile(r"\bimza\s+atmadım\b", re.IGNORECASE), "imzalamadım"),
    (re.compile(r"\bimza\s+attı\b", re.IGNORECASE), "imzaladı"),
    (re.compile(r"\bimza\s+atmadı\b", re.IGNORECASE), "imzalamadı"),
    (re.compile(r"\b(?:havale|eft)\s+(?:yaptım|ettim)\b", re.IGNORECASE), "para gönderdim"),
    (re.compile(r"\b(?:havale|eft)\s+(?:yapmadım|etmedim)\b", re.IGNORECASE), "para göndermedim"),
    (re.compile(r"(?<!\d[:.])\b(?:takriben\s+|yaklaşık\s+)?(?:saat\s+)?(\d{1,2})\s+(?:sularında|sıralarında|civarında|gibi)\b", re.IGNORECASE), r"saat \1:00"),
)


def duyum_ifadesi_mi(cumle):
    """Cümle ikinci el duyum/aktarım içeriyor mu ('duyduğuma göre', 'bana söylediler')?"""
    c = kucult(cumle)
    return any(k in c for k in _DUYUM_KALIPLARI)


def _tutanak_norm(cumle):
    """Resmî tutanak ifadelerini motorun anladığı eşdeğer günlük biçime normalleştirir."""
    s = cumle
    for desen, yerine in _TUTANAK_DEGISIM:
        s = desen.sub(yerine, s)
    return s


def _kosul_yan_cumle_mi(kel):
    """Yan cümle şart/varsayım kipi ('olsaydım', 'gitseydim', 'eğer ...', 'ofisteysem') içeriyor mu?"""
    for k, ek in kel:
        if k in _KOSUL_IPUCU:
            return True
        if not ek and _EKFIIL_KOSUL_RE.search(k):
            return True
        if not ek:
            e = eylem_ayrintili(k)
            if e and e["zaman"] == "koşul":
                return True
    return False


def iddialari_cikar(cumle, ifade_tarihi=None):
    """Cümleden iddiaları çıkarır. Her iddia: tur, anahtar, olumlu, baglam, zaman, kip, kisi, yan.
    ifade_tarihi ('YYYY-AA-GG') verilirse 'dün/bugün' gibi göreli günler mutlak takvim gününe sabitlenir."""
    if iddia_cikarilmaz(cumle):
        return []
    cumle = _tutanak_norm(cumle)
    iddialar, onceki_zaman = [], None
    cumle_kucuk = kucult(cumle)
    saat_aralik = _saat_araligi_bul(cumle_kucuk)
    saat_noktali = _saat_noktali_bul(cumle_kucuk)
    onceki_kosul = False
    for yan_no, kel in enumerate(yan_cumleler(cumle)):
        if _kosul_yan_cumle_mi(kel):
            onceki_kosul = True
            continue
        if onceki_kosul:
            # Koşul şart yan cümlesini izleyen sonuç yan cümlesi ("... olsaydım, kameraya yakalanırdım")
            onceki_kosul = False
            continue
        kendi = zaman_anahtari(zaman_kelimelerden([k for k, _ in kel]))
        if saat_noktali is not None:
            dilim_k = kendi[1] if kendi else None
            saat_norm = saat_24_norm(saat_noktali, dilim_k)
            kendi = (kendi[0], dilim_k, saat_norm) if kendi else (None, None, saat_norm)
        if ifade_tarihi and kendi is not None:
            kendi = goreliyi_sabitle(kendi, ifade_tarihi)
        genis = any(kapsam_sozu(kel, j) == "genis" for j in range(len(kel)))
        kisa = genis and any(KISA_SURE.match(k) for k, _ in kel)
        butun = any(k in BUTUN_SURE for k, _ in kel)
        eszamanli = _eszamanli_mi(kel)
        yan_soz_list = [k for k, _ in kel]
        gece_yarisi_sonra = any(
            yan_soz_list[j] == "gece" and j + 2 < len(yan_soz_list)
            and yan_soz_list[j + 1].startswith("yarısın") and yan_soz_list[j + 2] == "sonra"
            for j in range(len(yan_soz_list))
        )
        if gece_yarisi_sonra:
            ertesi_g = gun_kaydir(onceki_zaman[0], 1) if (onceki_zaman and onceki_zaman[0]) else None
            zaman = (ertesi_g, "gece", None)
            yan_aralik = (0.0, 6.0)
        elif genis:
            zaman = kendi                 # "yıllardır" yan cümlesi önceki zamanı devralmaz
            yan_aralik = saat_aralik
        else:
            zaman = kendi or onceki_zaman
            onceki_zaman = zaman
            yan_aralik = saat_aralik
        cozulemeyen_gun = (zaman is None) and any(k in ("önce", "sonra", "ertesi") for k, _ in kel)
        ortak_yan = {"zaman": zaman, "yan": yan_no, "genis": genis, "kisa": kisa,
                     "butun": butun, "eszamanli": eszamanli, "aralik": yan_aralik,
                     "cozulemeyen_gun": cozulemeyen_gun}
        iddialar.extend(_ek_iddialar_cikar(kel, ortak_yan, cumle_kucuk))
        # Türkçede "ne ... ne (de) ..." çifte olumsuzluk yapısı: olumlu çekimli fiilleri olumsuzlar
        ne_indeksler = [j for j, (kw, kek) in enumerate(kel) if kw == "ne" and not kek]
        cifte_olumsuz_bas = ne_indeksler[0] if len(ne_indeksler) >= 2 else None
        yan_sozler = {k for k, _ in kel}
        ana_fiil = None
        for i, (k, ek) in enumerate(kel):
            ortak = {"zaman": zaman, "yan": yan_no, "genis": genis, "kisa": kisa,
                     "butun": butun, "eszamanli": eszamanli, "aralik": yan_aralik,
                     "cozulemeyen_gun": cozulemeyen_gun}
            e = None if ek else eylem_ayrintili(k)
            if e:
                baglam = baglam_cikar(kel, i)
                eylem_olumlu = False if (cifte_olumsuz_bas is not None and i > cifte_olumsuz_bas) else e["olumlu"]
                eylem_kisi = e["kisi"]
                # Edilgen çatı + açık fail: "Sözleşme tarafımdan imzalandı" -> 1t
                if eylem_kisi == "3t":
                    if "tarafımdan" in yan_sozler:
                        eylem_kisi = "1t"
                    elif "tarafımızdan" in yan_sozler:
                        eylem_kisi = "1ç"
                # Birleşik olumsuz: "görmüş değilim", "gitmiş değildim", "yapmış değil"
                if i + 1 < len(kel) and not kel[i + 1][1]:
                    m_deg = DEGIL.match(kel[i + 1][0])
                    if m_deg:
                        eylem_olumlu = not eylem_olumlu
                        eylem_kisi = {"im": "1t", "m": "1t", "sin": "2t", "n": "2t", "iz": "1ç", "k": "1ç",
                                      "siniz": "2ç", "niz": "2ç", "ler": "3ç", None: "3t"}[m_deg.group(2)]
                ana_fiil = {"zaman": e["zaman"], "kisi": eylem_kisi, "olumlu": eylem_olumlu}
                kapsam_aralik = range(len(kel)) if i == 0 else range(i)
                ortak["evrensel"] = any(kapsam_sozu(kel, j) == "evrensel" for j in kapsam_aralik)
                ortak["mutlak"] = genis or any(kel[j][0] in MUTLAK_INKAR for j in kapsam_aralik)
                if eylem_kisi.startswith("3"):
                    if _ozne_zamiri_var(kel, i) or not baglam:
                        continue          # özne belirsiz: "O dün geldi" iki ayrı kişi olabilir
                # Nesne dışlama: "Ali'yi değil Veli'yi gördüm" -> Veli için olumlu, Ali için olumsuz
                degil_idx = next((j for j in range(i - 1, -1, -1) if kel[j] == ("değil", "")), None)
                if degil_idx is not None and cifte_olumsuz_bas is None:
                    baglam_sonra = baglam_cikar(kel, i, baslangic=degil_idx + 1)
                    baglam_once = baglam_cikar(kel, degil_idx)
                else:
                    baglam_sonra, baglam_once = set(), set()
                if baglam_once and baglam_sonra:
                    iddialar.append({"tur": "eylem", "anahtar": e["kok"], "olumlu": eylem_olumlu,
                                     "baglam": baglam_sonra, "kip": e["zaman"], "kisi": eylem_kisi,
                                     "suruyor": "yor" in k, **ortak})
                    iddialar.append({"tur": "eylem", "anahtar": e["kok"], "olumlu": not eylem_olumlu,
                                     "baglam": baglam_once, "kip": e["zaman"], "kisi": eylem_kisi,
                                     "suruyor": "yor" in k, **ortak})
                elif cifte_olumsuz_bas is not None and i > cifte_olumsuz_bas and len(baglam) > 1:
                    for b_oge in sorted(baglam):
                        iddialar.append({"tur": "eylem", "anahtar": e["kok"], "olumlu": False,
                                         "baglam": {b_oge}, "kip": e["zaman"], "kisi": eylem_kisi,
                                         "suruyor": "yor" in k, **ortak})
                else:
                    iddialar.append({"tur": "eylem", "anahtar": e["kok"], "olumlu": eylem_olumlu,
                                     "baglam": baglam, "kip": e["zaman"], "kisi": eylem_kisi,
                                     "suruyor": "yor" in k, **ortak})
                # "araba kullanmayı bilmem" -> olumsuz 'kullan' (araba) iddiası
                if e["kok"] == "bil" and not eylem_olumlu and i > 0:
                    onceki_k = kel[i - 1][0]
                    for mastar in ("mayı", "meyi"):
                        if onceki_k.endswith(mastar) and len(onceki_k) > len(mastar) + 2:
                            m_kok = morfoloji.anahtar(onceki_k[:-len(mastar)])
                            m_kok = KOK_ANAHTARI.get(m_kok, m_kok)
                            iddialar.append({"tur": "eylem", "anahtar": m_kok, "olumlu": False,
                                             "baglam": baglam - {govde(onceki_k)}, "kip": e["zaman"],
                                             "kisi": eylem_kisi, "suruyor": False, **ortak})
                            break
                # Eylem üzerinden mekân çıkarımı (Adım 2):
                # 1) "hiç dışarı çıkmadım" / "evden çıkmadım" -> dışarıda değil (yer, olumlu=False)
                #    "evden çıkmadım" ayrıca evde olduğunu da ifade eder (yer: ev, olumlu=True).
                evden_cikmadi = any(
                    kw in ("evden", "evimden", "evimizden") or (kw == "ev" and kek in ("den", "imden", "imizden"))
                    for kw, kek in kel
                )
                if e["kok"] in ("çık", "ayrıl") and not eylem_olumlu and (
                        "dışarı" in baglam or "ev" in baglam or evden_cikmadi or ortak["mutlak"] or ortak["evrensel"]):
                    if e["kok"] == "çık" or evden_cikmadi or "dışarı" in baglam:
                        iddialar.append({"tur": "yer", "anahtar": "dışarı", "olumlu": False,
                                         "kip": e["zaman"], "kisi": eylem_kisi, "baglam": set(),
                                         "kaynak": "cikmadi", **ortak})
                    if evden_cikmadi:
                        iddialar.append({"tur": "yer", "anahtar": "ev", "olumlu": True,
                                         "kip": e["zaman"], "kisi": eylem_kisi,
                                         "baglam": _yer_oznesi(kel, i, eylem_kisi),
                                         "kaynak": "evden_cikmadi", **ortak})
                    elif e["kok"] == "ayrıl":
                        ayril_yer = _yer_kelimesi_bul(kel, idx_haric=i, ablatif_dahil=True)
                        if ayril_yer:
                            iddialar.append({"tur": "yer", "anahtar": ayril_yer, "olumlu": True,
                                             "kip": e["zaman"], "kisi": eylem_kisi,
                                             "baglam": _yer_oznesi(kel, i, eylem_kisi),
                                             "kaynak": "ayrilmadi", **{**ortak, "butun": True}})
                # 1b) "evde bulunmadım" / "evde kalmadım" / "evde olmadım" -> olumsuz yer iddiası
                elif e["kok"] in ("bulun", "kal", "ol") and not eylem_olumlu and e["zaman"] in ("geçmiş", "gelecek"):
                    konum = _yer_kelimesi_bul(kel, idx_haric=i)
                    if konum:
                        iddialar.append({"tur": "yer", "anahtar": konum, "olumlu": False,
                                         "kip": e["zaman"], "kisi": eylem_kisi,
                                         "baglam": _yer_oznesi(kel, i, eylem_kisi),
                                         "kaynak": "bulunmadi", **ortak})
                # 1c) "kafeye gitmedim" / "kafeye uğramadım" -> olumsuz hedef mekân iddiası
                elif e["kok"] in ("git", "uğra") and not eylem_olumlu and e["zaman"] in ("geçmiş", "gelecek"):
                    hedef = _yon_mekani(kel, i)
                    if hedef and hedef in BILINEN_MEKANLAR:
                        iddialar.append({"tur": "yer", "anahtar": hedef, "olumlu": False,
                                         "kip": e["zaman"], "kisi": eylem_kisi,
                                         "baglam": _yer_oznesi(kel, i, eylem_kisi),
                                         "kaynak": "gitmedi", "fiil": e["kok"], **ortak})
                # 2) "markete gittim" / "kahve içmeye gideceğim" / "yıkatmaya götürdüm" -> hedef mekân/plan
                elif e["kok"] in ("git", "götür", "uğra", "kaç") and eylem_olumlu and e["zaman"] in ("geçmiş", "gelecek"):
                    hedef = _yon_mekani(kel, i)
                    if hedef:
                        iddialar.append({"tur": "yer", "anahtar": hedef, "olumlu": True,
                                         "kip": e["zaman"], "kisi": eylem_kisi, "baglam": set(),
                                         "kaynak": "git", "fiil": e["kok"], **ortak})
                # 3) "internet kafede kola içiyordum" / "gün boyu havuzda olacağım" / "benzinlikten yakıt aldım" -> konum mekânı
                elif eylem_olumlu and e["zaman"] in ("geçmiş", "gelecek"):
                    konum = _yer_kelimesi_bul(kel, idx_haric=i)
                    if not konum and e["kok"] in ("al", "çek", "doldur", "yatır", "öde", "yap"):
                        ab_konum = _yer_kelimesi_bul(kel, idx_haric=i, ablatif_dahil=True)
                        if ab_konum and ab_konum not in IC_MEKANLAR:
                            konum = ab_konum
                    if konum:
                        iddialar.append({"tur": "yer", "anahtar": konum, "olumlu": True,
                                         "kip": e["zaman"], "kisi": eylem_kisi, "baglam": set(),
                                         "kaynak": "konum", **ortak})
                continue
            yer = _yer_olumlu(k, ek)
            if yer:
                yer_ad = _yer_ad_duzelt(yer[0], kel, i)
                yer_olumlu_deger = False if (cifte_olumsuz_bas is not None and i > cifte_olumsuz_bas) else True
                iddialar.append({"tur": "yer", "anahtar": yer_ad, "olumlu": yer_olumlu_deger, "kip": "geçmiş",
                                 "kisi": yer[1], "baglam": _yer_oznesi(kel, i, yer[1]), **ortak})
                continue
            if i > 0 and not ek:
                r = _yer_olumsuz(kel[i - 1], k)
                if r:
                    yer_ad = _yer_ad_duzelt(r[0], kel, i - 1)
                    iddialar.append({"tur": "yer", "anahtar": yer_ad, "olumlu": False, "kip": r[2],
                                     "kisi": r[1], "baglam": _yer_oznesi(kel, i - 1, r[1]), **ortak})
        # Zarf-fiiller (-madan/-meden, -ıp/-ip) ve yokluk eki (-sız/-siz): ana fiilin kip ve kişisini devralır
        if ana_fiil:
            for j, (k, ek) in enumerate(kel):
                if ek or eylem_ayrintili(k):
                    continue
                zf = morfoloji.zarf_fiil_cozumle(k)
                if zf:
                    if zf["tur"] == "madan" or (zf["tur"] == "ip" and ana_fiil["olumlu"]):
                        zf_kok = KOK_ANAHTARI.get(zf["anahtar"], zf["anahtar"])
                        zf_baglam = baglam_cikar(kel, j)
                        iddialar.append({
                            "tur": "eylem", "anahtar": zf_kok, "olumlu": zf["olumlu"],
                            "baglam": zf_baglam, "kip": ana_fiil["zaman"], "kisi": ana_fiil["kisi"],
                            "suruyor": False, "evrensel": False, "mutlak": False, **ortak_yan,
                        })
                        if zf["tur"] == "ip" and ana_fiil["olumlu"] and zf_kok in ("git", "uğra", "götür", "kaç"):
                            hedef_zf = _yon_mekani(kel, j)
                            if hedef_zf:
                                iddialar.append({
                                    "tur": "yer", "anahtar": hedef_zf, "olumlu": True,
                                    "kip": ana_fiil["zaman"], "kisi": ana_fiil["kisi"], "baglam": set(),
                                    "kaynak": "git", "fiil": zf_kok, **ortak_yan,
                                })
                    continue
                m_yok = _YOKLUK_RE.match(k)
                if m_yok and m_yok.group(1) in _YOKLUK_EYLEM_MAP:
                    y_kok = _YOKLUK_EYLEM_MAP[m_yok.group(1)]
                    y_baglam = baglam_cikar(kel, j)
                    iddialar.append({
                        "tur": "eylem", "anahtar": y_kok, "olumlu": False,
                        "baglam": y_baglam, "kip": ana_fiil["zaman"], "kisi": ana_fiil["kisi"],
                        "suruyor": False, "evrensel": False, "mutlak": False, **ortak_yan,
                    })
    # "Kahvehanedeydi, saat 22'de oradaydı": 'ora' aynı cümledeki önceki somut konuma bağlanır.
    son_yer = None
    for i in iddialar:
        if i["tur"] != "yer" or not i["olumlu"]:
            continue
        if i["anahtar"] == "ora":
            if son_yer is not None and son_yer["kisi"] == i["kisi"]:
                i["anahtar"] = son_yer["anahtar"]
                if not i["baglam"]:
                    i["baglam"] = set(son_yer["baglam"])
        elif i["anahtar"] not in ("dışarı",):
            son_yer = i
    return [i for i in iddialar if not (i["tur"] == "yer" and i["kisi"].startswith("3") and not i["baglam"])]


def _yer_ad_duzelt(yer_ad, kel, yer_idx):
    """'olay yerindeydim' / 'iş yerindeydim' -> 'yerin' yerine 'olay yeri' / 'iş yeri' döndürür."""
    if yer_ad in ("yerin", "yerim", "yeri"):
        if yer_idx > 0:
            once_k = kel[yer_idx - 1][0]
            if once_k not in DURAK and once_k not in ZAMAN_SOZLERI and not once_k.isdigit() and len(once_k) >= 2:
                return f"{once_k} yeri"
        return "yer"
    return yer_ad


def _yer_oznesi(kel, idx, kisi):
    """Üçüncü kişili yer iddiasında ("Ali evdeydi") özneyi bağlam olarak alır; diğerlerinde boş."""
    if not kisi.startswith("3"):
        return set()
    if _ozne_zamiri_var(kel, idx):
        return set()
    return {govde(k) for k, _ in kel[:idx] if k not in DURAK and k not in ZAMAN_SOZLERI
            and k not in ZAMIR_OZNE and not k.isdigit() and len(k) >= 3}


def zaman_uyumlu(a, b, saat_tolerans_dk=0):
    """İki zaman da belliyse yalnız EŞİTLERSE (veya saat toleransı içindeyse) karşılaştırılabilir;
    biri boşsa karşılaştırılabilir (ama güç en fazla 'orta' olur)."""
    return a is None or b is None or zaman_esit(a, b, saat_tolerans_dk=saat_tolerans_dk)


def zaman_iliskisi(olumlu_z, olumsuz_z, saat_tolerans_dk=0, olumsuz_aralik=None):
    """Olumlu ve olumsuz iddianın zamanları: 'eşit', 'belirsiz' (biri yok), 'kapsar' ya da None.
    'kapsar' (v0.1.2): olumsuzun zamanı olumluyu içine alıyor: "dün aramadım" ⊇ "dün öğlen aradım",
    veya olumsuzun saat aralığı ("21:00-23:00 arası çıkmadım") olumlunun saatini ("22:15") kapsıyor.
    Gün aynı olmalı (veya biri belirsiz); olumsuzda belirtilen dilim ve saat olumluyla uyumlu olmalı."""
    if olumlu_z is None or olumsuz_z is None:
        return "belirsiz"
    if zaman_esit(olumlu_z, olumsuz_z, saat_tolerans_dk=saat_tolerans_dk):
        return "eşit"
    (g1, d1, s1), (g2, d2, s2) = olumlu_z, olumsuz_z
    tol = (saat_tolerans_dk / 60.0) if saat_tolerans_dk > 0 else 0.0
    # Saat aralığı kapsaması: olumsuz ifade bir saat aralığı veriyor ("21:00 ile 23:00 arası" veya "21:00'den sabaha kadar")
    if olumsuz_aralik and s1 is not None:
        if aralik_gun_uyumlu(g2, olumsuz_aralik, g1, s1, tol=tol) and saat_aralikta_mi(s1, olumsuz_aralik, tol=tol):
            return "kapsar"
    # Saat toleransı + birinde gün yok / diğerinde gün var durumu (yalnız tolerans > 0 iken, delil/tanık)
    if saat_tolerans_dk > 0 and s1 is not None and s2 is not None and (g1 is None or g2 is None):
        if abs(s1 - s2) <= tol + 1e-6:
            return "eşit"
    dilim_ok = (d2 is None or d2 == d1 or (d1 is None and s1 is not None and saat_dilimle_uyumlu(s1, d2)))
    saat_ok = (s2 is None or (s1 is not None and abs(s1 - s2) <= tol + 1e-6))
    if (gun_esit(g1, g2) or gun_kapsar(g2, g1)) and dilim_ok and saat_ok:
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
    if olumsuz["kip"] == "geniş" and olumsuz.get("mutlak", False) and olumlu["kip"] in ("geçmiş", "şimdiki"):
        return True
    if olumlu["kip"] == "şimdiki" and olumsuz["kip"] == "geçmiş" and (
        olumsuz.get("mutlak", False) or olumsuz.get("evrensel", False)
    ) and olumsuz["zaman"] is None:
        return True
    if olumsuz["kip"] == "şimdiki" and olumlu["kip"] == "geçmiş" and (
        olumsuz.get("genis", False)
        or (olumsuz.get("mutlak", False) and olumsuz["anahtar"] in ("tanı", "bil") and olumsuz["zaman"] is None)
    ):
        return True
    return False


def _baglam_genislet(baglam):
    """Üst kavramları ekler ('bira' -> {'bira', 'alkol'})."""
    genis = set(baglam)
    for b in baglam:
        if b in UST_KAVRAM:
            genis.add(UST_KAVRAM[b])
    return genis


def _eylem_eslesir(olumlu_kok, olumsuz_kok, olumlu_baglam, olumsuz_baglam):
    """Olumlu ve olumsuz iki eylem anahtarı aynı veya bağlamda eş anlamlı/içerici mi?"""
    ka = EYLEM_ES_ANLAM.get(olumlu_kok, olumlu_kok)
    kb = EYLEM_ES_ANLAM.get(olumsuz_kok, olumsuz_kok)
    if ka == kb or morfoloji.edilgen_etken_eslesir(ka, kb):
        return True
    birlesik = olumlu_baglam | olumsuz_baglam
    if {ka, kb} == {"kullan", "iç"} and (birlesik & _TUKETIM_BAGLAM):
        return True
    if {ka, kb} == {"kullan", "sür"} and (birlesik & _ARAC_BAGLAM):
        return True
    if {ka, kb} == {"ver", "paylaş"} and any(x.startswith(_BILGI_PAYLASIM_KOKLERI) for x in birlesik):
        return True
    if {ka, kb} == {"çek", "çıkar"} and (birlesik & {"bıçak", "çakı", "silah", "tabanca"}):
        return True
    # Yönlü içerme: karşılaşmak/buluşmak/görüşmek görmeyi gerektirir (tersi gerekmez)
    if kb == "gör" and ka in ("karşılaş", "buluş", "görüş"):
        return True
    # Yönlü içerme: buluşmak/görüşmek/tanışmak hiç tanımamakla çelişir
    if kb == "tanı" and ka in ("buluş", "görüş", "tanış"):
        return True
    # Yönlü zayıf içerme: telefonda konuşmak vs hiç aramamak (karşı taraf aramış olabilir -> en fazla orta güç)
    if kb == "ara" and ka == "konuş" and any(x.startswith("telefon") for x in olumlu_baglam):
        return True
    return False


def _kategori_cakismasi(a, b):
    """Aynı eylem ve aynı zaman/an için aynı kategoriden iki farklı nesne ('kola' vs 'gazoz', 'araba' vs 'otobüs')."""
    if not (a["olumlu"] and b["olumlu"]) or a["kip"] != b["kip"]:
        return None
    ka = EYLEM_ES_ANLAM.get(a["anahtar"], a["anahtar"])
    kb = EYLEM_ES_ANLAM.get(b["anahtar"], b["anahtar"])
    if ka != kb:
        return None
    for kat, uyeler in KATEGORI_CAKISMA.items():
        if ka not in _KATEGORI_EYLEM[kat]:
            continue
        oa = a["baglam"] & uyeler
        ob = b["baglam"] & uyeler
        if oa and ob and oa != ob and not (oa & ob):
            # Aynı zaman, eşzamanlılık veya ortak bağlam (örn. aynı mekân/hedef) şartı
            zaman_esit = a["zaman"] is not None and a["zaman"] == b["zaman"]
            zaman_celismiyor = a["zaman"] is None or b["zaman"] is None or a["zaman"] == b["zaman"]
            eszamanli = (a.get("eszamanli") or b.get("eszamanli")) and zaman_celismiyor
            ortak_diger = (a["baglam"] - uyeler) & (b["baglam"] - uyeler)
            yakin_an = zaman_celismiyor and abs(a.get("sira", 0) - b.get("sira", 0)) <= 2 and (
                bool(ortak_diger) or (kat == "içecek" and a.get("suruyor") and b.get("suruyor"))
            )
            if zaman_esit or eszamanli or yakin_an:
                return "orta", f'aynı "{ka}" eyleminde çakışan {kat} bilgisi: "{", ".join(sorted(oa))}" ve "{", ".join(sorted(ob))}"'
    return None


def _kisi_uyumlu(ka, kb):
    """Konuşmacı 'biz' (1ç) dediğinde kendisini (1t) de kapsar."""
    return ka == kb or {ka, kb} == {"1t", "1ç"}


def karsilastir(a, b, ayni_cumle=False):
    """İki iddia çelişiyorsa (güç, gerekçe) döndürür, değilse None."""
    if a["tur"] != b["tur"] or not _kisi_uyumlu(a["kisi"], b["kisi"]):
        return None
    if a["olumlu"] != b["olumlu"]:
        olumsuz, olumlu = (b, a) if a["olumlu"] else (a, b)
        zk = zaman_iliskisi(olumlu["zaman"], olumsuz["zaman"], olumsuz_aralik=olumsuz.get("aralik"))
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
        if a["olumlu"] and b["olumlu"] and not ayni_cumle:
            return _kategori_cakismasi(a, b)
        if a["olumlu"] == b["olumlu"]:
            return None
        ol_gen = _baglam_genislet(olumlu["baglam"])
        om_gen = _baglam_genislet(olumsuz["baglam"])
        if not _eylem_eslesir(olumlu["anahtar"], olumsuz["anahtar"], ol_gen, om_gen) or not kip_uyumlu(olumlu, olumsuz):
            return None
        ortak = ol_gen & om_gen
        evrensel = olumsuz.get("evrensel", False)
        if not evrensel and not ortak and (a["baglam"] or b["baglam"]):
            return None   # farklı nesne/yer: çelişki değil ("Ali'yi gördüm" / "Veli'yi görmedim")
        if om_gen - ol_gen:
            # Üst kavram kapsıyorsa izin ver (örn. olumsuz: {'alkol'}, olumlu: {'bira', 'alkol'})
            return None   # olumsuz iddia daha dar: "gördüm" / "parkta görmedim" birlikte doğru olabilir
        dayanak = bool(ortak) or evrensel
        guc = "yüksek" if (dayanak and zk == "eşit") else "orta" if dayanak else "düşük"
        ek_not = ""
        if olumsuz["anahtar"] == "ara" and olumlu["anahtar"] == "konuş":
            if guc == "yüksek":
                guc = "orta"
            ek_not = " (karşı tarafın aramış olma ihtimali göz önünde bulundurulmalıdır)"
        eylem_ad = a["anahtar"] if a["anahtar"] == b["anahtar"] else f'{a["anahtar"]}/{b["anahtar"]}'
        gerekce = f'"{eylem_ad}" eylemi bir ifadede olumlu, ötekinde olumsuz'
        if ortak:
            gerekce += f'; ortak bağlam: {", ".join(sorted(ortak))}'
        if evrensel:
            gerekce += '; olumsuz ifade genel ("kimse", "hiçbir yer/şey")'
        return guc, gerekce + zaman_notu + ek_not

    if a["tur"] in ("durum", "varlik", "refakat"):
        silah_esl = (
            a["anahtar"].startswith("silah:") and b["anahtar"].startswith("silah:")
            and _silah_anahtar_eslesir(a["anahtar"], a["olumlu"], b["anahtar"], b["olumlu"])
        )
        if (a["anahtar"] == b["anahtar"] or silah_esl) and a["olumlu"] != b["olumlu"]:
            if a["tur"] == "varlik":
                ba, bb = a.get("baglam", set()), b.get("baglam", set())
                evr = a.get("evrensel", False) or b.get("evrensel", False)
                if not evr and ba and bb and not (ba & bb):
                    return None
            if a["anahtar"].startswith("silah:"):
                sa_s, sb_s = a.get("sahip"), b.get("sahip")
                if sa_s and sb_s and sa_s != sb_s:
                    return None
                if {a.get("silah_kapsam", "genel"), b.get("silah_kapsam", "genel")} == {"sahiplik", "tasima"}:
                    return None
            guc = "yüksek" if zk == "eşit" else "orta"
            etiket = "yalnızlık/birliktelik" if a["tur"] == "refakat" else f'"{a["anahtar"]}"'
            return guc, f'{etiket} için birbiriyle çelişen ifadeler' + zaman_notu
        return None

    if a["tur"] == "eskal":
        tutar_eslesir = (
            a["anahtar"].startswith("tutar:") and b["anahtar"].startswith("tutar:")
            and (
                (a["anahtar"].split(":", 1)[1] in _PARA_ODEME_FIIL and b["anahtar"].split(":", 1)[1] in _PARA_ODEME_FIIL)
                or (a["anahtar"].split(":", 1)[1] in _PARA_ALIM_FIIL and b["anahtar"].split(":", 1)[1] in _PARA_ALIM_FIIL)
            )
        )
        if (not ayni_cumle and (a["anahtar"] == b["anahtar"] or tutar_eslesir) and a["deger"] != b["deger"]
                and zaman_uyumlu(a["zaman"], b["zaman"])):
            if a["anahtar"].startswith("tutar:") and bool(a.get("borc_iade")) != bool(b.get("borc_iade")):
                return None
            if a["anahtar"] == "mesafe" and not _mesafe_celisir_mi(a["deger"], b["deger"]):
                return None
            return "yüksek", f'aynı detay ({a["anahtar"]}) için çelişen bilgi: "{a["deger"]}" ve "{b["deger"]}"'
        return None

    if a["tur"] == "kimlik":
        if not ayni_cumle and a["olumlu"] and b["olumlu"] and a["kip"] == b["kip"] and a["anahtar"] != b["anahtar"]:
            return "yüksek", f'aynı konuşmacı için farklı kimlik/rol beyanı: "{a["anahtar"]}" ve "{b["anahtar"]}"'
        return None

    # yer iddiaları
    if a["kisi"].startswith("3") and not (a["baglam"] & b["baglam"]):
        return None       # üçüncü kişi: özne ortak olmalı
    if a["anahtar"] == b["anahtar"] and a["olumlu"] != b["olumlu"] and a["kip"] == b["kip"]:
        if {a.get("kaynak"), b.get("kaynak")} == {"git", "gitmedi"} and a.get("fiil") == b.get("fiil"):
            return None   # aynı fiilin olumlu/olumsuz çifti zaten 'eylem' olarak raporlanır
        guc = "yüksek" if zk == "eşit" else "orta"
        return guc, f'aynı yer ("{a["anahtar"]}") için hem olumlu hem olumsuz ifade' + zaman_notu
    # "dışarı çıkmadım" / "evden çıkmadım" <-> dışarıda bir yerde olma veya başka yere gitme
    if not ayni_cumle and a["olumlu"] != b["olumlu"] and a["kip"] == b["kip"]:
        olumsuz, olumlu = (b, a) if a["olumlu"] else (a, b)
        if olumsuz.get("kaynak") == "cikmadi" and olumlu["anahtar"] not in IC_MEKANLAR:
            guc = "yüksek" if zk == "eşit" else "orta"
            return guc, f'"{olumlu["anahtar"]}" konumunda bulunma/gitme ile dışarı çıkmama ifadesi çelişiyor' + zaman_notu
    zaman_belli = a["zaman"] is not None and b["zaman"] is not None
    if not ayni_cumle and a["olumlu"] and b["olumlu"] and a["kip"] == b["kip"] and a["anahtar"] != b["anahtar"]:
        # İki farklı yer: 1) Aynı kesin zaman, 2) Saat aralığı kapsıyorsa (20-23 arası <-> 21:30),
        # 3) Birinde "bütün gün/tüm akşam" varsa, 4) "bu esnada / o sırada" varsa
        ayni_zaman = zaman_belli and zaman_esit(a["zaman"], b["zaman"])
        aralik_kapsar = False
        if a.get("aralik") and b["zaman"] and b["zaman"][2] is not None:
            aralik_kapsar = saat_aralikta_mi(b["zaman"][2], a["aralik"]) and aralik_gun_uyumlu(
                a["zaman"][0] if a["zaman"] else None, a["aralik"], b["zaman"][0], b["zaman"][2]
            )
        elif b.get("aralik") and a["zaman"] and a["zaman"][2] is not None:
            aralik_kapsar = saat_aralikta_mi(a["zaman"][2], b["aralik"]) and aralik_gun_uyumlu(
                b["zaman"][0] if b["zaman"] else None, b["aralik"], a["zaman"][0], a["zaman"][2]
            )
        butun_kapsar = (a.get("butun") or b.get("butun")) and not (
            a.get("cozulemeyen_gun") or b.get("cozulemeyen_gun")
        ) and (
            zaman_iliskisi(b["zaman"], a["zaman"]) is not None if a.get("butun")
            else zaman_iliskisi(a["zaman"], b["zaman"]) is not None
        )
        eszamanli_bag = (a.get("eszamanli") or b.get("eszamanli")) and abs(a.get("sira", 0) - b.get("sira", 0)) <= 2
        if ayni_zaman or aralik_kapsar or butun_kapsar or eszamanli_bag:
            neden = (
                "saat aralığı içinde" if aralik_kapsar
                else "eşzamanlı ifadede" if eszamanli_bag
                else "bütün süre boyunca tek yerde olma ile" if butun_kapsar
                else "aynı zaman diliminde"
            )
            return "yüksek" if aralik_kapsar else "orta", f'{neden} iki farklı yer: "{a["anahtar"]}" ve "{b["anahtar"]}"'
    return None


def _analiz_kopyasi_hazirla(konusma):
    """Analiz öncesi OCR/ASCII Türkçe normalizasyonu + satırlar arası zaman mirası uygular.
    Dönüş: (konusma_analiz, orijinal_harita). Orijinal konuşma listesini değiştirmez."""
    orijinal_harita = {s["sira"]: s["cumle"] for s in konusma}
    norm_konusma = []
    for s in konusma:
        kopya = dict(s)
        kopya["cumle"] = ocr_ve_ascii_norm(s.get("cumle", ""))
        norm_konusma.append(kopya)
    konusma_analiz, _ = zaman_mirasi_uygula(norm_konusma)
    return konusma_analiz, orijinal_harita


def celiskileri_bul(konusma):
    """Her konuşmacının kendi ifadelerini karşılaştırır. Farklı konuşmacılar karşılaştırılmaz.
    Aynı cümlenin farklı yan cümleleri de karşılaştırılır (zaman yan cümle düzeyindedir).
    OCR/ASCII Türkçe normalizasyonu ve satırlar arası göreli zaman mirası uygulanır."""
    konusma_analiz, orijinal_harita = _analiz_kopyasi_hazirla(konusma)
    kisiler, adlar = {}, {}
    for s in konusma_analiz:
        anahtar = konusmaci_anahtari(s["konusmaci"])
        adlar.setdefault(anahtar, konusmaci_temel_adi(s["konusmaci"]))
        for iddia in iddialari_cikar(s["cumle"], ifade_tarihi=s.get("ifade_tarihi")):
            iddia.update(sira=s["sira"], kisi_adi=s["konusmaci"], cumle=s["cumle"])
            kisiler.setdefault(anahtar, []).append(iddia)

    sonuc, gorulen = [], set()
    _kat_eylemler = set().union(*_KATEGORI_EYLEM.values()) if _KATEGORI_EYLEM else set()

    def _cift_degerlendir(anahtar, a, b):
        if a["sira"] > b["sira"]:
            a, b = b, a
        ayni_cumle = a["sira"] == b["sira"]
        if ayni_cumle and a["yan"] == b["yan"]:
            return
        r = karsilastir(a, b, ayni_cumle)
        if not r:
            return
        k = (a["sira"], b["sira"], a["tur"])
        if k in gorulen:
            return
        gorulen.add(k)
        sonuc.append({
            "konusmaci": adlar[anahtar], "tur": a["tur"], "guc": r[0], "gerekce": r[1],
            "ifade_a": {"sira": a["sira"], "cumle": a["cumle"]},
            "ifade_b": {"sira": b["sira"], "cumle": b["cumle"]},
        })

    for anahtar, liste in kisiler.items():
        turlere = {}
        for idd in liste:
            turlere.setdefault(idd["tur"], []).append(idd)
        for tur, alt_liste in turlere.items():
            if tur == "eylem":
                olumlular = [x for x in alt_liste if x["olumlu"]]
                olumsuzlar = [x for x in alt_liste if not x["olumlu"]]
                for a in olumlular:
                    for b in olumsuzlar:
                        _cift_degerlendir(anahtar, a, b)
                kat_olumlular = [x for x in olumlular if EYLEM_ES_ANLAM.get(x["anahtar"], x["anahtar"]) in _kat_eylemler]
                for a, b in combinations(kat_olumlular, 2):
                    _cift_degerlendir(anahtar, a, b)
            elif tur in ("durum", "varlik", "refakat"):
                anahtarlara = {}
                for x in alt_liste:
                    anahtarlara.setdefault(x["anahtar"], [[], []])[0 if x["olumlu"] else 1].append(x)
                for ol_l, om_l in anahtarlara.values():
                    for a in ol_l:
                        for b in om_l:
                            _cift_degerlendir(anahtar, a, b)
            else:
                for a, b in combinations(alt_liste, 2):
                    _cift_degerlendir(anahtar, a, b)
    mevcut_ciftler = {(c["ifade_a"]["sira"], c["ifade_b"]["sira"]) for c in sonuc}
    # Sembolik mantık / ön koşul çelişkileri (bilgi_tabani.json)
    for m in mantik.mantik_celiskileri_bul(konusma_analiz, iddia_cikarilmaz):
        cift = (m["ifade_a"]["sira"], m["ifade_b"]["sira"])
        k = (cift[0], cift[1], "mantik")
        if k not in gorulen and cift not in mevcut_ciftler:
            gorulen.add(k)
            mevcut_ciftler.add(cift)
            sonuc.append(m)
    # Çoklu öncüllü (multi-hop / 3+ cümle) zincirleme mantık çelişkileri
    for zc in mantik.zincir_celiskileri_bul(konusma_analiz, iddia_cikarilmaz):
        cift = (zc["ifade_a"]["sira"], zc["ifade_b"]["sira"])
        k = (cift[0], cift[1], "mantik_zincir")
        zincir_uzun = len(zc.get("zincir_ifadeler") or [])
        if k not in gorulen and (zincir_uzun >= 3 or cift not in mevcut_ciftler):
            gorulen.add(k)
            mevcut_ciftler.add(cift)
            sonuc.append(zc)
    # Ek yüksek kesinlikli anlamsal / alan-içi çelişkiler (v2.0)
    for e in anlam_kurallari.ek_celiskileri_bul(konusma_analiz, iddia_cikarilmaz):
        k = (e["ifade_a"]["sira"], e["ifade_b"]["sira"], e["tur"])
        if k not in gorulen:
            gorulen.add(k)
            sonuc.append(e)
    for c in sonuc:
        for alan in ("ifade_a", "ifade_b"):
            sira = c.get(alan, {}).get("sira")
            if sira in orijinal_harita:
                c[alan]["cumle"] = orijinal_harita[sira]
        for z_ifade in c.get("zincir_ifadeler") or []:
            sira = z_ifade.get("sira")
            if sira in orijinal_harita:
                z_ifade["cumle"] = orijinal_harita[sira]
    sonuc.sort(key=lambda x: (x["ifade_a"]["sira"], x["ifade_b"]["sira"]))
    return sonuc


_ESKAL_ETIKET = {
    "kisi_sayisi": "kişi sayısı",
    "maske": "maske/yüz durumu",
    "plaka": "araç plakası",
    "arac_turu": "araç türü",
    "renk:arac": "araç rengi",
    "tutar:odeme": "para tutarı",
    "tutar:alim": "para tutarı",
    "mesafe": "mesafe/uzaklık",
}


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
    if duyum_ifadesi_mi(cumle_a) or duyum_ifadesi_mi(cumle_b):
        return "düşük", gerekce + " [not: duyum ifadesi]"
    return guc, gerekce


def capraz_celiskileri_bul(konusma):
    """Farklı konuşmacılar (tanık1 <-> tanık2 eşkal farkları ve şüpheli1 <-> şüpheli2 suç ortağı
    alibi/refakat çelişkileri) arasındaki tutarsızlıkları bulur.
    Tanık <-> Şüpheli ve Delil <-> İfade çiftleri kendi özel fonksiyonlarında işlenir."""
    iddialar = []
    supheli_iddialar = []
    for s in konusma:
        rol = konusmaci_rolu(s["konusmaci"])
        if rol == "delil":
            continue
        anahtar = konusmaci_anahtari(s["konusmaci"])
        for iddia in iddialari_cikar(s["cumle"], ifade_tarihi=s.get("ifade_tarihi")):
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
        if not zaman_uyumlu(a["zaman"], b["zaman"]):
            continue
        if a["tur"] == "eskal":
            if a["deger"] == b["deger"]:
                continue
            if a["anahtar"] == "mesafe" and not _mesafe_celisir_mi(a["deger"], b["deger"]):
                continue
            etiket = _ESKAL_ETIKET.get(a["anahtar"], a["anahtar"])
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
        uyumlu_z = zaman_uyumlu(a["zaman"], b["zaman"]) or _zaman_cakismasi_var_mi(a, b)[0]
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
                if not iddia_2["olumlu"] and (iddia_2["anahtar"] == iddia_1["anahtar"] or (iddia_2.get("kaynak") == "cikmadi" and iddia_1["anahtar"] not in IC_MEKANLAR)):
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
        return sorted(b for b in iddia["baglam"] if b in BILINEN_MEKANLAR)
    return []


_CAPRAZ_IYELIK_RE = re.compile(r"(?:s[ıiuü]n[ıiuü]|m[ıiuü]z[ıiuü]|[ıiuü]n[ıiuü]|[ıiuü]m[ıiuü]|n[ıiuü]|m[ıiuü])$")
_CAPRAZ_YUMUSAMA = {"borc": "borç", "kitab": "kitap", "hesab": "hesap", "kağıd": "kağıt", "bıçağ": "bıçak", "sened": "senet"}
_CAPRAZ_MUSTEKI_SOZ = {"müşteki", "mağdur", "şikayetçi", "tanık", "davacı"}
_CAPRAZ_SUPHELI_OZNE = {"şüpheli", "sanık", "zanlı", "fail"}


def _capraz_baglam_norm(baglam, rol):
    """Tanık/müşteki (3. kişi) <-> şüpheli (1. kişi) eylem karşılaştırması için bağlamı normalize eder:
    iyelik farklarını ('borcunu' <-> 'borcumu') ve perspektif farklarını ('bana' <-> 'müştekiye') eşler."""
    sonuc = set()
    for b in _baglam_genislet(baglam):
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
    za, zb = a["zaman"], b["zaman"]
    tol = (saat_tolerans_dk / 60.0) if saat_tolerans_dk > 0 else 0.0
    if za is not None and zb is not None:
        if zaman_esit(za, zb):
            return True, "aynı zaman diliminde"
        if saat_tolerans_dk > 0 and za[2] is not None and zb[2] is not None:
            gun_uygun = (za[0] is None or zb[0] is None or gun_esit(za[0], zb[0]))
            if gun_uygun and abs(za[2] - zb[2]) <= tol + 1e-6:
                fark_dk = round(abs(za[2] - zb[2]) * 60)
                return True, f"yakın saatte (~{fark_dk} dk fark)"
    if a.get("aralik") and zb and zb[2] is not None:
        if (saat_aralikta_mi(zb[2], a["aralik"], tol=0.0)
                and aralik_gun_uyumlu(za[0] if za else None, a["aralik"], zb[0], zb[2], tol=0.0)):
            return True, "saat aralığı içinde"
    if b.get("aralik") and za and za[2] is not None:
        if (saat_aralikta_mi(za[2], b["aralik"], tol=0.0)
                and aralik_gun_uyumlu(zb[0] if zb else None, b["aralik"], za[0], za[2], tol=0.0)):
            return True, "saat aralığı içinde"
    if (a.get("butun") or b.get("butun")) and not (a.get("cozulemeyen_gun") or b.get("cozulemeyen_gun")) and (
        zaman_iliskisi(zb, za, saat_tolerans_dk=saat_tolerans_dk) is not None if a.get("butun")
        else zaman_iliskisi(za, zb, saat_tolerans_dk=saat_tolerans_dk) is not None
    ):
        return True, "bütün süre boyunca başka yerde olma ile"
    return False, ""


def tanik_supheli_celiskileri_bul(konusma):
    """Görgü tanığı/mağdur ifadeleri ile şüpheli ifadeleri arasındaki alibi, eşkal, silah,
    refakat ve eylem çelişkilerini bulur."""
    tanik_iddialar, supheli_iddialar = [], []
    supheli_ozel_adlar = set()
    for s in konusma:
        rol = konusmaci_rolu(s["konusmaci"])
        if rol not in ("tanık", "şüpheli"):
            continue
        if rol == "şüpheli":
            supheli_ozel_adlar |= konusmaci_adlari(s["konusmaci"])
        hedef = tanik_iddialar if rol == "tanık" else supheli_iddialar
        for iddia in iddialari_cikar(s["cumle"], ifade_tarihi=s.get("ifade_tarihi")):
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
                zaman_uyumlu(t["zaman"], s["zaman"], saat_tolerans_dk=SAAT_TOLERANS_DK)
                or _zaman_cakismasi_var_mi(t, s, saat_tolerans_dk=SAAT_TOLERANS_DK)[0]
            )

            # 1) Eşkal farkı (maske, araç türü/rengi, kişi sayısı, para tutarı)
            eskal_eslesir = (
                t["tur"] == "eskal" and s["tur"] == "eskal"
                and (t["anahtar"] == s["anahtar"] or (t["anahtar"].startswith("tutar:") and s["anahtar"].startswith("tutar:")))
            )
            if eskal_eslesir:
                if t["deger"] != s["deger"] and uyumlu_zaman:
                    etiket = _ESKAL_ETIKET.get(t["anahtar"], t["anahtar"])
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
                        zk = zaman_iliskisi(
                            t["zaman"], s["zaman"],
                            saat_tolerans_dk=SAAT_TOLERANS_DK,
                            olumsuz_aralik=s.get("aralik"),
                        )
                        if zk is None:
                            continue
                        if s["anahtar"] == yer_t:
                            ekle(t, s, "tanik_supheli_alibi", "yüksek",
                                 f'alibi çelişkisi: {t["kisi_adi"]} "{yer_t}" konumunu belirtirken {s["kisi_adi"]} orada olmadığını/gitmediğini söylüyor',
                                 f"alibi:{yer_t}")
                        elif s.get("kaynak") == "cikmadi" and yer_t not in IC_MEKANLAR:
                            ekle(t, s, "tanik_supheli_alibi", "yüksek",
                                 f'alibi çelişkisi: {t["kisi_adi"]} "{yer_t}" konumunu belirtirken {s["kisi_adi"]} dışarı/evden çıkmadığını söylüyor',
                                 f"alibi:{yer_t}")
                    elif s["anahtar"] != yer_t:
                        cakisir, neden = _zaman_cakismasi_var_mi(t, s, saat_tolerans_dk=SAAT_TOLERANS_DK)
                        if cakisir:
                            ekle(t, s, "tanik_supheli_alibi", "yüksek",
                                 f'alibi çelişkisi ({neden}): {t["kisi_adi"]} "{yer_t}" konumunu belirtirken {s["kisi_adi"]} "{s["anahtar"]}" konumunda olduğunu söylüyor',
                                 f"alibi:{yer_t}")

            # 5) Eylem çelişkisi (tanık/müşteki 3. kişi <-> şüpheli 1. kişi, her iki yön)
            if (t["tur"] == "eylem" and s["tur"] == "eylem"
                    and t["olumlu"] != s["olumlu"]
                    and t["kisi"].startswith("3") and s["kisi"] in ("1t", "1ç")):
                olumlu_id, olumsuz_id = (t, s) if t["olumlu"] else (s, t)
                zk = zaman_iliskisi(
                    olumlu_id["zaman"], olumsuz_id["zaman"],
                    saat_tolerans_dk=SAAT_TOLERANS_DK,
                    olumsuz_aralik=olumsuz_id.get("aralik"),
                )
                if zk is not None and kip_uyumlu(olumlu_id, olumsuz_id):
                    bt = _capraz_baglam_norm(t["baglam"], "tanık")
                    bs = _capraz_baglam_norm(s["baglam"], "şüpheli")
                    bol, bom = (bt, bs) if t["olumlu"] else (bs, bt)
                    if _eylem_eslesir(olumlu_id["anahtar"], olumsuz_id["anahtar"], bol, bom):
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
    yerler = set()
    for k, _ in kelimeler_ekli(_tutanak_norm(cumle)):
        mk = _mekan_koku(k)
        if mk:
            yerler.add(mk)
    return sorted(yerler)


def delil_celiskileri_bul(konusma):
    """Maddi delil/bulgu kayıtları (Kamera, PTS, HTS, Kriminal, Olay Yeri) ile
    şüpheli veya tanık ifadeleri arasındaki alibi, eşkal, silah ve refakat çelişkilerini bulur."""
    delil_satirlar, ifade_iddialar = [], []
    for s in konusma:
        rol = konusmaci_rolu(s["konusmaci"])
        ifade_tarihi = s.get("ifade_tarihi")
        iddialar = iddialari_cikar(s["cumle"], ifade_tarihi=ifade_tarihi)
        if rol == "delil":
            c_kucuk = kucult(_tutanak_norm(s["cumle"]))
            saat_noktali = _saat_noktali_bul(c_kucuk)
            saat_aralik = _saat_araligi_bul(c_kucuk)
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
                        zk = zaman_iliskisi(
                            d["zaman"], f["zaman"],
                            saat_tolerans_dk=SAAT_TOLERANS_DK,
                            olumsuz_aralik=f.get("aralik"),
                        )
                        if zk is None:
                            continue
                        if f["anahtar"] == yer_d:
                            ekle(d, f, "delil_ifade_alibi", "yüksek",
                                 f'delil-alibi çelişkisi: {d["kisi_adi"]} "{yer_d}" konumunu kaydederken {f["kisi_adi"]} orada olmadığını söylüyor',
                                 f"delil_alibi:{yer_d}")
                        elif f.get("kaynak") == "cikmadi" and yer_d not in IC_MEKANLAR:
                            ekle(d, f, "delil_ifade_alibi", "yüksek",
                                 f'delil-alibi çelişkisi: {d["kisi_adi"]} "{yer_d}" konumunu kaydederken {f["kisi_adi"]} dışarı/evden çıkmadığını söylüyor',
                                 f"delil_alibi:{yer_d}")
                    elif f["anahtar"] != yer_d:
                        cakisir, neden = _zaman_cakismasi_var_mi(d, f, saat_tolerans_dk=SAAT_TOLERANS_DK)
                        if cakisir:
                            ekle(d, f, "delil_ifade_alibi", "yüksek",
                                 f'delil-alibi çelişkisi ({neden}): {d["kisi_adi"]} "{yer_d}" konumunu kaydederken {f["kisi_adi"]} "{f["anahtar"]}" konumunda olduğunu söylüyor',
                                 f"delil_alibi:{yer_d}")

            # 2) Delil <-> İfade eşkal, silah ve refakat çelişkisi
            for di in d["iddialar"]:
                uyumlu_zaman = (
                    zaman_uyumlu(di["zaman"], f["zaman"], saat_tolerans_dk=SAAT_TOLERANS_DK)
                    or _zaman_cakismasi_var_mi(di, f, saat_tolerans_dk=SAAT_TOLERANS_DK)[0]
                )
                if not uyumlu_zaman:
                    continue
                if di["tur"] == "eskal" and f["tur"] == "eskal" and di["anahtar"] == f["anahtar"] and di["deger"] != f["deger"]:
                    etiket = _ESKAL_ETIKET.get(di["anahtar"], di["anahtar"])
                    ekle(d, f, "delil_ifade_eskal", "yüksek",
                         f'delil-ifade farkı ({etiket}): {d["kisi_adi"]} "{di["deger"]}", {f["kisi_adi"]} "{f["deger"]}" diyor',
                         f'delil_eskal:{di["anahtar"]}')
                if (di["tur"] == "durum" and f["tur"] == "durum"
                        and di["anahtar"].startswith("silah:") and f["anahtar"].startswith("silah:")
                        and _silah_anahtar_eslesir(di["anahtar"], di["olumlu"], f["anahtar"], f["olumlu"])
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

    sonuc.sort(key=lambda x: (x["ifade_a"]["sira"], x["ifade_b"]["sira"]))
    return sonuc


def zaman_cizelgesi_olustur(konusma):
    """Konuşma ve delil kayıtlarından saat/zaman bilgisi taşıyan satırları kronolojik sıralar."""
    konusma_mirasli, _ = zaman_mirasi_uygula(konusma)
    orijinal_harita = {s["sira"]: s["cumle"] for s in konusma}
    kayitlar = []
    for s in konusma_mirasli:
        c_kucuk = kucult(_tutanak_norm(s["cumle"]))
        saat = _saat_noktali_bul(c_kucuk)
        aralik = _saat_araligi_bul(c_kucuk)
        z = zaman_anahtari(zaman_kelimelerden([k for k, _ in kelimeler_ekli(c_kucuk)]))
        if saat is None and aralik is None and z is None:
            continue
        if aralik is not None:
            saat_metin = f"{int(aralik[0]):02d}:{int((aralik[0]%1)*60):02d}-{int(aralik[1]):02d}:{int((aralik[1]%1)*60):02d}"
            sira_saat = aralik[0]
        elif saat is not None:
            saat_metin = f"{int(saat):02d}:{int((saat%1)*60):02d}"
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


def tum_celiskileri_bul(konusma):
    """Kendi-içi, delil-ifade, tanık-şüpheli ve çapraz (tanıklar arası) çelişkileri döndürür."""
    konusma_analiz, orijinal_harita = _analiz_kopyasi_hazirla(konusma)
    sonuc = {
        "kendi_ici": celiskileri_bul(konusma_analiz),
        "delil_ifade": delil_celiskileri_bul(konusma_analiz),
        "tanik_supheli": tanik_supheli_celiskileri_bul(konusma_analiz),
        "capraz": capraz_celiskileri_bul(konusma_analiz),
    }
    for kat in sonuc.values():
        for c in kat:
            for alan in ("ifade_a", "ifade_b"):
                sira = c.get(alan, {}).get("sira")
                if sira in orijinal_harita:
                    c[alan]["cumle"] = orijinal_harita[sira]
            for z_ifade in c.get("zincir_ifadeler") or []:
                sira = z_ifade.get("sira")
                if sira in orijinal_harita:
                    z_ifade["cumle"] = orijinal_harita[sira]
    return sonuc
