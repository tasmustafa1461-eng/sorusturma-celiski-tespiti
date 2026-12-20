"""Soruşturma çalışma tezgâhı ek analiz modülü (v1.3 — saf Python, çevrimdışı).

İçerik:
  1. kart_kimligi / takip_sorusu_uret / bulgulari_zenginlestir:
     Her çelişki kartına sabit kimlik (kart_id) ve kural tabanlı nötr doğrulama soruları ekler.
  2. zamir_coz:
     Aynı konuşmacının bir önceki cümlesinde tekil kişi adı geçtiyse sonraki cümledeki
     'O / Onun / Onu / Ona' zamirlerini analiz kopyasında çözümler (orijinal cümleyi değiştirmez).
  3. ifade_fark_analizi:
     Aynı kişinin farklı tarihli veya etiketli ifadelerini (Ön İfade <-> Ek İfade)
     karşılaştırıp sonradan eklenen, çıkarılan ve değişen detayları listeler.
  4. zaman_bosluklari_bul:
     Kronolojik zaman çizelgesinde açıklanmamış saat boşluklarını (karanlık aralıkları) tespit eder.
  5. varlik_iliski_ozeti:
     Tutanaklarda geçen kişi, plaka, mekân ve saat bağlarını özetler.
"""
import hashlib
import re

from celiski import (
    BILINEN_MEKANLAR,
    ESKAL_NESNELER,
    _saat_araligi_bul,
    _saat_noktali_bul,
    _tutanak_norm,
    eylem_ayrintili,
    govde,
    iddialari_cikar,
    konusmaci_adlari,
    konusmaci_anahtari,
    konusmaci_rolu,
)
from maskeleme import plaka_gecerli
from on_isleme import _IFADE_SURUM_RE, kelimeler_ekli, kucult


# ---------------------------------------------------------------------------
# 1. Kart kimliği ve nötr takip / doğrulama soruları
# ---------------------------------------------------------------------------

def kart_kimligi(kategori, kayit):
    """Vaka kaydet/yükle ve 'YENİ' bulgu farkı için satır numarasından bağımsız benzersiz kararlı kimlik.
    v2.0: Aynı cümle çiftinden farklı gerekçeyle çıkan iki kartın çakışmasını önlemek için gerekçe de dahil edilir."""
    a_c = kucult(kayit.get("ifade_a", {}).get("cumle", "")).strip()
    b_c = kucult(kayit.get("ifade_b", {}).get("cumle", "")).strip()
    sirali = sorted([a_c, b_c])
    gerekce_norm = " ".join(kucult(kayit.get("gerekce", "")).split())
    ham = f"{kategori}|{konusmaci_anahtari(kayit.get('konusmaci', ''))}|{kayit.get('tur', '')}|{sirali[0]}|{sirali[1]}|{gerekce_norm}"
    return hashlib.sha1(ham.encode("utf-8")).hexdigest()[:12]


def takip_sorusu_uret(kayit, kategori=""):
    """Yakalanan çelişki için nötr, yönlendirici olmayan 1-2 doğrulama sorusu üretir."""
    tur = kayit.get("tur", "")
    gerekce = kayit.get("gerekce", "")
    konusmaci = kayit.get("konusmaci", "")

    if tur == "delil_ifade_alibi":
        return [
            "Belirtilen zaman aralığında bulunduğunuz yeri doğrulayabilecek kamera kaydı, telefon/baz bilgisi veya tanık var mı?",
            "Kayıtta geçen konumda aynı saatlerde sizinle aynı kişi veya araç bulunmuş olabilir mi; bu farkı nasıl açıklarsınız?",
        ]
    if tur == "delil_ifade_eskal":
        return [
            "Fiziksel kayıtlardaki detay ile ifadenizdeki tarif arasındaki fark ışık, mesafe veya zaman karışıklığından kaynaklanıyor olabilir mi?",
        ]
    if tur == "delil_ifade_durum":
        return [
            "Olay yerinde/kayıtlarda tespit edilen cisim veya bulgunun orada bulunma nedeni hakkında bilginiz var mı?",
        ]
    if tur == "delil_ifade_refakat":
        return [
            "Kayıtlarda birden fazla kişi göründüğü belirtiliyor; o esnada yanınızda veya yakınınızda kimler vardı?",
        ]
    if tur.startswith("tanik_supheli_"):
        if "alibi" in tur:
            return [
                "Tanık beyanındaki konum ve saat ile sizin anlattığınız zaman çizelgesi arasındaki farkı nasıl açıklarsınız?",
                "O saatte bulunduğunuz yerde sizi gören başka bir kişi veya kayıt mevcut mu?",
            ]
        if "eylem" in tur:
            return [
                "Tanığın aktardığı bu eylemle ilgili olay anında başka bir kişiyle karışıklık yaşanmış olabilir mi?",
            ]
        return [
            "Tanık ifadesiyle çelişen bu detayda (eşkal, araç veya nesne) olayı kendi gördüğünüz şekliyle adım adım tekrar anlatır mısınız?",
        ]
    if tur.startswith("capraz_"):
        if "refakat" in tur or "alibi" in tur:
            return [
                "Diğer ifadede belirtilen birliktelik/konum bilgisiyle aradaki fark neden kaynaklanıyor; saat veya gün karışıklığı var mı?",
            ]
        return [
            "İki tanığın aktardığı bu detay (renk, sayı, araç veya silah) farklı açılardan veya farklı anlardan kaynaklanıyor olabilir mi?",
        ]
    if tur == "yer":
        return [
            "Aynı zaman dilimi için belirtilen iki farklı konum arasındaki geçiş saatlerinizi ve nasıl gittiğinizi netleştirir misiniz?",
        ]
    if tur == "eylem":
        return [
            "İki ifadenizde aynı eylem hakkında farklı anlatım bulunuyor; hangi ifadenizin doğru olduğunu ve farkın nedenini açıklar mısınız?",
        ]
    if tur in ("refakat", "eskal", "durum", "varlik"):
        return [
            "İfadenizdeki bu detayda (yanınızdaki kişi, nesne veya durum) sonradan hatırladığınız ya da düzeltmek istediğiniz bir nokta var mı?",
        ]
    if tur == "kimlik":
        return [
            "İfadelerde geçen farklı görev/kimlik bilgisinin hangisi geçerlidir; bunu belgeleyen bir kayıt var mı?",
        ]
    if tur in ("mantik", "mantik_zincir"):
        return [
            "Anlatılan iki durumun aynı anda gerçekleşmesi teknik/fiziksel olarak nasıl mümkün oldu; adım adım açıklar mısınız?",
        ]
    if "duyum" in gerekce:
        return [
            "Bu bilgiyi doğrudan kendiniz mi gördünüz, yoksa kimden ve ne zaman duydunuz?",
        ]
    etiket = kucult(kayit.get("etiket", ""))
    if "delil-ifade" in etiket:
        return [
            "Kayıt/delil bulgusu ile ifadeniz arasındaki bu farkın nedenini zaman ve yer vererek açıklar mısınız?",
        ]
    if "tanık-şüpheli" in etiket:
        return [
            "Diğer tarafın aktardığı bu ayrıntı ile sizin ifadeniz arasındaki farkı nasıl açıklarsınız?",
        ]
    if "çapraz" in etiket:
        return [
            "Farklı kaynakların aktardığı bu ayrıntıdaki uyumsuzluk farklı açı, mesafe veya zamandan kaynaklanıyor olabilir mi?",
        ]
    if "düzeltme" in etiket:
        return [
            "Önceki ifadenizde sonradan düzelttiğiniz bu ayrıntının hangisinin kesin doğru olduğunu teyit eder misiniz?",
        ]
    return [
        f"{konusmaci} için işaretlenen bu tutarsızlığı zaman ve detay vererek netleştirir misiniz?",
    ]


KARAR_SINIF_ETIKET = {
    "celiski": "Güçlü Çelişki",
    "belirsiz": "İnceleme Gerekli / Belirsiz",
    "tutarli": "Tutarlı / Çelişki Yok",
}


def bulgu_siniflandir(kayit, kategori=""):
    """Tek bir bulguyu 3 sınıflı çıktı düzeninde ('celiski' | 'belirsiz') sınıflandırır.

    - 'celiski'  : yüksek güçlü, duyum olmayan ve kendi-düzeltme etiketi taşımayan bulgular
    - 'belirsiz' : orta/düşük güçlü, duyum kaynaklı veya olası düzeltme etiketli (inceleme gerekli) bulgular
    ('tutarli' sınıfı çelişki bulunmayan cümleler ve elenen kartlar için kullanılır.)
    """
    guc = kucult(kayit.get("guc", "")).strip()
    etiket = kucult(kayit.get("etiket", ""))
    gerekce = kucult(kayit.get("gerekce", ""))
    if guc == "yüksek" and "düzeltme" not in etiket and "duyum" not in gerekce:
        return "celiski", KARAR_SINIF_ETIKET["celiski"]
    return "belirsiz", KARAR_SINIF_ETIKET["belirsiz"]


def sinif_ozeti_hesapla(konusma, tum_bulgular, ai_sonuc=None):
    """Tüm kural ve AI bulgularını 3 sınıflı (celiski / belirsiz / tutarli) vaka özetine toplar."""
    celiski_say = 0
    belirsiz_say = 0
    cumle_sinif = {str(s["sira"]): "tutarli" for s in (konusma or []) if "sira" in s}

    def _isle(liste, kat):
        nonlocal celiski_say, belirsiz_say
        for kayit in liste or []:
            sinif = kayit.get("karar_sinifi")
            if sinif not in ("celiski", "belirsiz"):
                sinif, etiket = bulgu_siniflandir(kayit, kat)
                kayit["karar_sinifi"] = sinif
                kayit["karar_etiketi"] = etiket
            if sinif == "celiski":
                celiski_say += 1
            else:
                belirsiz_say += 1
            for alan in ("ifade_a", "ifade_b"):
                sira = kayit.get(alan, {}).get("sira")
                if sira is None:
                    continue
                anahtar = str(sira)
                mevcut = cumle_sinif.get(anahtar, "tutarli")
                if sinif == "celiski" or mevcut == "tutarli":
                    cumle_sinif[anahtar] = sinif

    for kat in ("delil_ifade", "tanik_supheli", "capraz", "kendi_ici"):
        _isle((tum_bulgular or {}).get(kat, []), kat)
    if ai_sonuc and ai_sonuc.get("tutarsizliklar"):
        _isle(ai_sonuc.get("tutarsizliklar"), "ai")

    tutarli_cumle = sum(1 for v in cumle_sinif.values() if v == "tutarli")
    celiski_cumle = sum(1 for v in cumle_sinif.values() if v == "celiski")
    belirsiz_cumle = sum(1 for v in cumle_sinif.values() if v == "belirsiz")

    if celiski_say > 0:
        genel_durum = "celiski"
    elif belirsiz_say > 0:
        genel_durum = "belirsiz"
    else:
        genel_durum = "tutarli"

    return {
        "celiski": celiski_say,
        "belirsiz": belirsiz_say,
        "tutarli_cumle": tutarli_cumle,
        "celiski_cumle": celiski_cumle,
        "belirsiz_cumle": belirsiz_cumle,
        "toplam_cumle": len(konusma or []),
        "cumle_siniflari": cumle_sinif,
        "genel_durum": genel_durum,
        "genel_etiket": KARAR_SINIF_ETIKET[genel_durum],
    }


def ai_bulgulari_zenginlestir(ai_tutarsizliklar, onceki_id_kumesi=None):
    """Yapay zekâ anlamsal bulgularına da kararlı kart_id, takip_sorulari, 3-sınıf ve yeni_mi bayrağı ekler."""
    onceki = set(onceki_id_kumesi or [])
    yeni_sayisi = 0
    for kayit in ai_tutarsizliklar or []:
        kid = kart_kimligi("ai", kayit)
        kayit["kart_id"] = kid
        if not kayit.get("takip_sorulari"):
            kayit["takip_sorulari"] = takip_sorusu_uret(kayit, "ai")
        sinif, etiket = bulgu_siniflandir(kayit, "ai")
        kayit["karar_sinifi"] = sinif
        kayit["karar_etiketi"] = etiket
        if onceki:
            yeni = kid not in onceki
            kayit["yeni_mi"] = yeni
            if yeni:
                yeni_sayisi += 1
        else:
            kayit["yeni_mi"] = False
    return yeni_sayisi


def bulgulari_zenginlestir(tum_bulgular, onceki_id_kumesi=None):
    """Her çelişki kaydına kart_id, takip_sorulari, 3-sınıf ve (varsa) yeni_mi bayrağını ekler."""
    onceki = set(onceki_id_kumesi or [])
    yeni_sayisi = 0
    for kat in ("delil_ifade", "tanik_supheli", "capraz", "kendi_ici"):
        for kayit in tum_bulgular.get(kat, []):
            kid = kart_kimligi(kat, kayit)
            kayit["kart_id"] = kid
            kayit["takip_sorulari"] = takip_sorusu_uret(kayit, kat)
            sinif, etiket = bulgu_siniflandir(kayit, kat)
            kayit["karar_sinifi"] = sinif
            kayit["karar_etiketi"] = etiket
            if onceki:
                yeni = kid not in onceki
                kayit["yeni_mi"] = yeni
                if yeni:
                    yeni_sayisi += 1
            else:
                kayit["yeni_mi"] = False
    return yeni_sayisi


# ---------------------------------------------------------------------------
# 2. Temel Özne / Zamir Çözümleme (bir önceki cümleden tekil özel ad bağlama)
# ---------------------------------------------------------------------------

_OZEL_AD_ATLA = {
    "dün", "bugün", "yarın", "sabah", "öğle", "öğlen", "akşam", "gece",
    "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar",
    "ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos",
    "eylül", "ekim", "kasım", "aralık", "saat", "olay", "şahıs", "şüpheli",
    "tanık", "görgü", "kamera", "kayıt", "rapor", "ben", "sen", "biz", "siz",
    "onlar", "ama", "fakat", "ancak", "sonra", "önce", "ayrıca", "daha",
    "herhangi", "hiçbir", "bütün", "tüm", "aynı", "diğer", "başka", "kendi",
    "duyduğuma", "gördüğüme", "bildiğime", "sanırım", "belki", "galiba",
    "evet", "hayır", "yok", "var", "burada", "orada", "şurada", "bunu", "şunu",
    "o", "onu", "ona", "onun", "onda", "ondan", "kendisi",
    "maskeliydi", "tek", "yalnız", "hiç", "asla",
    "hava", "yer", "sokak", "cadde", "araba", "araç", "kapı", "polis", "ekip", "mahalle",
    # Cümle başı yaygın zarf, bağlaç, ünlem ve ortak adlar
    "maalesef", "aslında", "zaten", "gerçekten", "kesinlikle", "elbette", "tabii", "tabi",
    "neyse", "halbuki", "oysa", "oysaki", "çünkü", "lakin", "yalnızca", "sadece",
    "üstelik", "böylece", "dolayısıyla", "özellikle", "genellikle", "çoğunlukla",
    "bazen", "nadiren", "sıkça", "sürekli", "devamlı", "hemen", "şimdi", "artık",
    "hâlâ", "hala", "henüz", "bile", "hatta", "meğer", "keşke", "inşallah",
    "açıkçası", "doğrusu", "kısacası", "özetle", "sonuçta", "nihayet", "nihayetinde",
    "ilk", "son", "önceki", "sonraki", "ertesi", "geçen", "gelecek", "şimdiki",
    "normalde", "muhtemelen", "mutlaka", "herhalde", "bence", "sence", "bizce", "sizce",
    "tamamen", "kısmen", "yaklaşık", "tahminen", "derhal", "acilen", "aniden", "birden",
    "birdenbire", "tekrar", "yine", "gene", "birlikte", "beraber", "şahsen", "bizzat",
    "kimse", "herkes", "biri", "birisi", "bazı", "bazıları", "birkaç", "birçok",
    "çoğu", "hepsi", "tümü", "hiçbiri", "diğeri", "öteki", "nerede", "nasıl", "neden", "niçin",
    "ikisi", "ikisini", "ikisine", "ikisinin", "ikisinden", "ikisinde", "ikisiyle",
    "ilki", "birincisi", "ikincisi", "sonuncusu",
    "onları", "onlara", "onların", "onlardan", "onlarda", "onlarla",
    "bunları", "bunlara", "bunların", "bunlardan", "bunlarda", "bunlarla",
    "kargo", "elektrik", "internet", "kira", "fatura", "maaş", "borç", "para", "altın",
    "kredi", "hesap", "kart", "ekran", "mesaj", "arama", "görüşme", "toplantı", "randevu",
    "sipariş", "teslimat", "paket", "ürün", "hizmet", "işlem", "ödeme", "havale", "eft",
    "doktor", "hemşire", "avukat", "hakim", "savcı", "komiser", "memur", "müdür", "patron",
    "görevli", "çalışan", "personel", "müşteri", "komşu", "arkadaş", "kardeş", "anne", "baba",
    "ateş", "ateşim", "sabahleyin", "akşamleyin", "geceleyin", "evvelsi",
    "peki", "yüz", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz", "on",
    "düşününce", "mesela", "örneğin", "koyu", "açık", "siyah", "beyaz", "kırmızı", "mavi",
    "yeşil", "sarı", "gümüş", "gri", "bana", "sana", "yalnızdım", "sergi", "akşamüstü",
    # Selamlaşma, iyelik/kişi zamirleri ve günlük cümle başı sözcükleri
    "merhaba", "selam", "günaydın", "tünaydın", "tamam", "olur", "olmaz", "lütfen",
    "özür", "teşekkürler", "sağol", "benim", "senin", "bizim", "sizin",
    "arabam", "evim", "işyerim", "telefonum", "bekarım", "evliyim",
    "kardeşim", "eşim", "babam", "annem", "arkadaşım", "komşum",
}

_BILINEN_KURUM_MARKA = {
    "garanti", "akbank", "işbank", "yapıkredi", "ziraat", "halkbank", "vakıfbank",
    "qnb", "finansbank", "denizbank", "teb", "ing", "hsbc", "enpara", "papara",
    "tosla", "paycell", "iyzico", "turkcell", "vodafone", "turktelekom", "ptt",
    "mng", "yurtiçi", "aras", "sürat", "trendyol", "hepsiburada", "amazon",
    "sahibinden", "getir", "yemeksepeti", "migros", "bim", "şok",
    "whatsapp", "instagram", "telegram", "facebook", "twitter", "youtube", "tiktok",
    "google", "apple", "samsung", "microsoft", "edevlet", "uyap", "sgk", "tcmb",
    "bddk", "spk", "tbmm", "emniyet", "jandarma", "kızılay", "afad",
}

_KURUM_TAMLAMA_SONRASI = re.compile(
    r"^(?:bankası|şubesi|şirketi|firması|kurumu|kuruluşu|müdürlüğü|bakanlığı|belediyesi|"
    r"hastanesi|üniversitesi|fakültesi|okulu|lisesi|koleji|marketi|mağazası|restoranı|"
    r"kafesi|oteli|kargosu|sigortası|vakfı|derneği|odası|sendikası|partisi|ajansı|"
    r"havayolları|holding|plaza|avm|a\.ş|ltd)\b"
)

_UNLULER = "aeıioöuü"
_KALIN_UNLU = "aıou"
_SERT_UNSUZ = set("fstkçşhp")
_DORTLU_UYUM = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}


def _ad_ekle(ad, hal):
    """Özel ada veya [KİŞİ] etiketine Türkçe ünlü/ünsüz uyumuna uygun kesme eki ekler.
    Örn: ('Mehmet', 'belirtme') -> \"Mehmet'i\", ('Ali', 'belirtme') -> \"Ali'yi\"."""
    if not hal:
        return ad
    if ad.startswith("[") and ad.endswith("]"):
        ek_harita = {"belirtme": "'yi", "yonelme": "'ye", "ilgi": "'nin", "ayrilma": "'den", "bulunma": "'de"}
        return ad + ek_harita[hal]
    k = kucult(ad)
    son_harf = k[-1] if k else ""
    son_unlu = next((h for h in reversed(k) if h in _UNLULER), "e")
    unluyle_biter = son_harf in _UNLULER
    dortlu = _DORTLU_UYUM[son_unlu]
    ikili = "a" if son_unlu in _KALIN_UNLU else "e"
    uns = "t" if son_harf in _SERT_UNSUZ else "d"
    if hal == "belirtme":
        ek = ("y" if unluyle_biter else "") + dortlu
    elif hal == "yonelme":
        ek = ("y" if unluyle_biter else "") + ikili
    elif hal == "ilgi":
        ek = ("n" if unluyle_biter else "") + dortlu + "n"
    elif hal == "ayrilma":
        ek = f"{uns}{ikili}n"
    elif hal == "bulunma":
        ek = f"{uns}{ikili}"
    else:
        return ad
    return f"{ad}'{ek}"


_ZAMIR_KALIPLAR = [
    (re.compile(r"\b[Oo]nu\b"), "belirtme"),
    (re.compile(r"\b[Oo]na\b"), "yonelme"),
    (re.compile(r"\b[Oo]nun\b"), "ilgi"),
    (re.compile(r"\b[Oo]ndan\b"), "ayrilma"),
    (re.compile(r"\b[Oo]nda\b"), "bulunma"),
    (re.compile(r"\b[Kk]endisi\b"), ""),
]

_O_ZAMIR_RE = re.compile(r"\b[Oo]\b")
_SONRAKI_KELIME_RE = re.compile(r"^\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)")
_KOPULA_SONU_RE = re.compile(r"(?:yd[ıiuü]|ym[ıiuü]ş|d[ıiuü]r|t[ıiuü]r)(?:m|n|k|ım|im|um|üm|sın|sin|sun|sün|ız|iz|uz|üz|lar|ler)?$")
_ISARET_SIFATI_ISIMLERI = {
    "sırada", "esnada", "zaman", "gün", "gece", "akşam", "sabah", "saat", "saatte",
    "arada", "anda", "yüzden", "nedenle", "sebeple", "kadar", "yerde", "tarafta",
    "kişi", "adam", "kadın", "şahıs", "çocuk", "genç", "kız", "oğlan", "memur", "polis",
    "görevli", "sürücü", "şoför", "doktor", "avukat", "müşteri", "komşu", "arkadaş",
    "grup", "ekip", "yer", "mekan", "mekân", "konum", "adres", "sokak", "cadde", "bulvar",
    "mahalle", "semt", "köy", "ilçe", "şehir", "yol", "köşe", "taraf", "bölge",
    "şirket", "kurum", "banka", "mağaza", "dükkan", "işletme", "şube", "numara", "hat",
    "link", "bağlantı", "site", "uygulama", "program", "araç", "araba", "otomobil",
    "motosiklet", "kamyon", "minibüs", "otobüs", "taksi", "bisiklet", "ev", "bina",
    "daire", "oda", "kat", "bahçe", "kapı", "pencere", "tarih", "dönem", "vakit",
    "olay", "durum", "konu", "mesele", "sorun", "iş", "işlem", "hareket", "söz", "cümle",
    "konuşma", "görüşme", "toplantı", "tartışma", "kavga", "kaza", "ses", "ışık", "renk",
    "leke", "iz", "şey", "kısım", "bölüm", "parça", "miktar", "tutar", "fiyat", "ücret",
    "borç", "kira", "fatura", "günden", "geceden", "akşamdan", "sabahtan", "saatten",
    "hafta", "ay", "yıl", "sene", "taraf", "yön",
}


_HAL_EK_RE = re.compile(r"(?:larda|lerde|lardan|lerden|ları|leri|dan|den|tan|ten|da|de|ta|te|ya|ye|yı|yi|yu|yü|a|e|ı|i|u|ü)$")


def _o_isaret_sifati_mi(cumle, bitis_idx):
    """'o' kelimesinden hemen sonra gelen sözcük bir ad/mekân/nesne ise ('o araba', 'o evde',
    'o kişi') işaret sıfatıdır, kişi zamiri değildir. Ek-fiilli yüklemler ('O evdeydi', 'O polisti')
    kişi zamiri olarak kalır."""
    m = _SONRAKI_KELIME_RE.match(cumle[bitis_idx:])
    if not m:
        return False
    sonraki = kucult(m.group(1))
    if _KOPULA_SONU_RE.search(sonraki):
        return False
    g = govde(sonraki)
    kok_kisa = _HAL_EK_RE.sub("", sonraki)
    adaylar = {sonraki, g}
    if len(kok_kisa) >= 2:
        adaylar.add(kok_kisa)
    if adaylar & _ISARET_SIFATI_ISIMLERI:
        return True
    if adaylar & BILINEN_MEKANLAR:
        return True
    if _cansiz_nesne_mi(sonraki):
        return True
    return False


def _o_zamirini_coz(cumle, yerine):
    """Cümledeki yalnızca kişi zamiri olan 'O / o' kullanımlarını `yerine` ile değiştirir."""
    degisti = False

    def _deg(m):
        nonlocal degisti
        if _o_isaret_sifati_mi(cumle, m.end()):
            return m.group(0)
        degisti = True
        return yerine

    yeni = _O_ZAMIR_RE.sub(_deg, cumle)
    return yeni, degisti

_BUYUK_AD = re.compile(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})(?:['’][a-zçğıöşü]+)?\b")
_MASKELI_KISI = re.compile(r"\[KİŞİ(?:_\d+)?\]")


_CANSIZ_NESNE_KOKLERI = ESKAL_NESNELER | {
    "masa", "telefon", "kapı", "pencere", "sandalye", "koltuk", "dolap", "yatak",
    "çanta", "cüzdan", "anahtar", "silah", "bıçak", "bıçağ", "tabanca", "tüfek", "tüfeğ", "sopa",
    "para", "kart", "evrak", "belge", "dosya", "defter", "kitap", "kitab", "kalem", "kağıt", "kağıd",
    "bilgisayar", "ekran", "televizyon", "kamera", "kayıt", "kayd", "görüntü", "fotoğraf", "video",
    "mesaj", "mektup", "paket", "kutu", "poşet", "şişe", "bardak", "tabak", "yemek", "içecek", "ilaç",
    "gözlük", "saat", "yüzük", "kolye", "küpe", "bilezik", "altın", "hesap", "hesab", "şifre", "kod",
    "plaka", "bina", "daire", "kat", "merdiven", "asansör", "bahçe", "duvar", "çatı", "ışık", "lamba",
    "elektrik", "gaz", "internet", "ses", "gürültü", "kan", "leke", "cam", "ayna", "havlu",
    "battaniye", "yastık", "halı", "perde", "kilit", "zincir", "halat", "kablo", "şarj", "batarya",
    "fatura", "fiş", "makbuz", "senet", "sözleşme", "tutanak", "ifade", "dilekçe", "haber", "bilgi",
    "konu", "durum", "sorun", "işlem", "olay", "klima", "fırın", "ütü", "makine",
}

_CUMLE_BASI_EK_ATLA = re.compile(
    r"(?:mda|mde|mla|mle|ydım|ydim|ydum|ydüm|ydık|ydik|yım|yim|yum|yüm|dım|dim|dum|düm|tım|tim|tum|tüm|mız|miz|muz|müz"
    r"|yı|yi|yu|yü|ları|leri|lar|ler|ndan|nden|nda|nde|yla|yle)$"
)


def _cansiz_nesne_mi(k):
    """Kelimenin kendisi veya ek soyulmuş gövdesi bilinen bir cansız nesne/ortak ad mı?"""
    if k in _CANSIZ_NESNE_KOKLERI:
        return True
    g = govde(k)
    if g in _CANSIZ_NESNE_KOKLERI:
        return True
    if len(g) > 3 and g[-1] in ("a", "e", "ı", "i", "u", "ü") and g[:-1] in _CANSIZ_NESNE_KOKLERI:
        return True
    for ek in ("ım", "im", "um", "üm", "ın", "in", "un", "ün", "mı", "mi", "mu", "mü", "sı", "si", "su", "sü"):
        if g.endswith(ek) and len(g) - len(ek) >= 3 and g[:-len(ek)] in _CANSIZ_NESNE_KOKLERI:
            return True
    return False


_KISI_AD_MEKAN_CAKISMA = {"deniz", "kartal", "aydın", "bartın", "şahin", "kaya", "ırmak", "ada"}
_MEKAN_TAMLAMA_SONRASI = ("kenar", "kıyı", "suyu", "manzara", "ilçe", "semt", "mahalle", "cadde", "sokak", "taraf", "yol")
_MEKAN_KESME_EKI = ("da", "de", "ta", "te", "dan", "den", "tan", "ten")


def _cumlede_ozel_adlar(cumle):
    """Cümlede geçen olası tekil kişi adlarını ve [KİŞİ] maskelerini döndürür
    (mekân, gün, bağlaç, cansız nesneler ve cümle başı çekimli kelimeler hariç).
    Bitişik iki geçerli büyük harfli ad ('Ahmet Yılmaz') tek kişi olarak birleştirilir."""
    bulunan = []
    for m in _MASKELI_KISI.finditer(cumle):
        etiket = m.group(0)
        if etiket not in bulunan:
            bulunan.append(etiket)
    adaylar = []
    for m in _BUYUK_AD.finditer(cumle):
        ad = m.group(1)
        tam = m.group(0)
        k = kucult(ad)
        if k in _OZEL_AD_ATLA or k in _BILINEN_KURUM_MARKA:
            continue
        sonra_metin_genel = kucult(cumle[m.end():]).lstrip()
        if _KURUM_TAMLAMA_SONRASI.match(sonra_metin_genel):
            continue
        if k in BILINEN_MEKANLAR or govde(k) in BILINEN_MEKANLAR:
            # 'Deniz' gibi hem kişi adı hem mekân olan yalın/kişi-ekli kelimelere izin ver;
            # 'Denizde', 'Denize', 'Deniz kenarında', 'Kartal\'da' gibi mekân kullanımlarını atla.
            if k not in _KISI_AD_MEKAN_CAKISMA:
                continue
            sonra_metin = kucult(cumle[m.end():]).lstrip()
            if any(sonra_metin.startswith(t) for t in _MEKAN_TAMLAMA_SONRASI):
                continue
            if "'" in tam or "’" in tam:
                kesme_ek = kucult(re.split(r"['’]", tam, maxsplit=1)[1])
                if kesme_ek in _MEKAN_KESME_EKI:
                    continue
        if _cansiz_nesne_mi(k):
            continue
        # Cümle başındaki kesmesiz çekimli kelimeleri ("Yanımda", "Masayı", "Gördüm") özel ad sanma
        if m.start() == 0 and "'" not in tam and "’" not in tam:
            if _CUMLE_BASI_EK_ATLA.search(k) or eylem_ayrintili(k):
                continue
        kesmeli = ("'" in tam) or ("’" in tam)
        adaylar.append((m.start(), m.end(), ad, kesmeli))

    # Bitişik iki geçerli özel adı ("Ahmet Yılmaz") tek kişi olarak birleştir
    i = 0
    while i < len(adaylar):
        s1, e1, ad1, kesmeli1 = adaylar[i]
        if i + 1 < len(adaylar) and not kesmeli1:
            s2, e2, ad2, _ = adaylar[i + 1]
            ara = cumle[e1:s2]
            if ara and ara.strip() == "":
                birlesik = f"{ad1} {ad2}"
                if birlesik not in bulunan:
                    bulunan.append(birlesik)
                i += 2
                continue
        if ad1 not in bulunan:
            bulunan.append(ad1)
        i += 1
    return bulunan


_CANSIZ_NESNE_FIIL_KOKLERI = {
    "bırak", "koy", "al", "at", "sakl", "düşür", "kır", "boz", "kilitle", "kilitl", "tak", "çıkar",
}
_CANSIZ_YUKLEM_RE = re.compile(
    r"\b(?:masada|yerde|rafta|çekmecede|dolapta|çantada|cebimde|koltukta|orada)\s+(?:duruyor\w*|durdu\w*|kaldı\w*|bırak\w*)"
    r"|\b(?:masadaydı|yerdeydi|raftaydı|çekmecedeydi|çantadaydı|cebimdeydi)\b"
    r"|\b(?:kırıldı|bozuldu|çalışmıyor|kilitliydi|şarj\w*|kimse\s+almadı)\b"
)


def _cumlede_cansiz_nesne_odakli_mi(cumle):
    """Cümlede özel kişi adı olmadan belirgin bir cansız nesne odağı (örn. 'Telefonu masaya bıraktım') var mı?"""
    kelimeler = kelimeler_ekli(cumle)
    nesne_var = False
    belirtmeli_nesne = False
    fiil_var = False
    for k, ek in kelimeler:
        if ek:
            continue
        if _cansiz_nesne_mi(k):
            nesne_var = True
            if k.endswith(("ı", "i", "u", "ü", "yı", "yi", "yu", "yü")):
                belirtmeli_nesne = True
        e = eylem_ayrintili(k)
        if e and e["kok"] in _CANSIZ_NESNE_FIIL_KOKLERI:
            fiil_var = True
    return nesne_var and (belirtmeli_nesne or fiil_var)


def _cansiz_nesne_yuklemi_mi(cumle):
    """Cümledeki yüklem cansız bir nesneye mi işaret ediyor ('hâlâ masada duruyor', 'kimse almadı')?"""
    return bool(_CANSIZ_YUKLEM_RE.search(kucult(cumle)))


_COKLU_ZAMIR_KALIPLAR = [
    (re.compile(r"\b(?:[Hh]er\s+ikisi(?:\s+de)?|[İi]kisi\s+de|[İi]kisi|[Oo]nlar|[Bb]unlar)\b"), "yalin"),
    (re.compile(r"\b(?:[İi]kisini\s+de|[İi]kisini|[Oo]nları|[Bb]unları)\b"), "belirtme"),
    (re.compile(r"\b(?:[İi]kisine\s+de|[İi]kisine|[Oo]nlara|[Bb]unlara)\b"), "yonelme"),
    (re.compile(r"\b(?:[İi]kisinin\s+de|[İi]kisinin|[Oo]nların|[Bb]unların)\b"), "ilgi"),
    (re.compile(r"\b(?:[İi]kisinden\s+de|[İi]kisinden|[Oo]nlardan|[Bb]unlardan)\b"), "ayrilma"),
    (re.compile(r"\b(?:[İi]kisinde\s+de|[İi]kisinde|[Oo]nlarda|[Bb]unlarda)\b"), "bulunma"),
    (re.compile(r"\b(?:[İi]kisiyle\s+de|[İi]kisiyle|[Oo]nlarla|[Bb]unlarla)\b"), "ile"),
]

_SIRALI_ILK_RE = re.compile(r"\b(?:[İi]lki|[Bb]irincisi)\b")
_SIRALI_IKINCI_RE = re.compile(r"\b(?:[İi]kincisi|[Dd]iğeri|[Öö]teki|[Ss]onuncusu)\b")


def _coklu_ad_birlestir(adlar, hal):
    """['Ahmet', 'Mehmet'] ve hal='belirtme' -> \"Ahmet'i ve Mehmet'i\"."""
    if hal == "yalin":
        return " ve ".join(adlar)
    if hal == "ile":
        return " ve ".join(f"{a} ile" for a in adlar)
    return " ve ".join(_ad_ekle(a, hal) for a in adlar)


def zamir_coz(konusma, pencere=2):
    """Aynı konuşmacının son `pencere` (varsayılan 2) cümlesinde:
      - Tek özel kişi adı geçtiyse: 'O / Onu / Ona / Onun / Kendisi' zamirlerini çözer.
      - İki özel kişi adı geçtiyse ('Ahmet ve Mehmet geldi.'):
          * Çoğul zamirleri ('İkisini de', 'Onları', 'Onlarla') her iki kişiye bağlar.
          * Sıralı zamirleri ('İlki/Birincisi' -> 1., 'İkincisi/Diğeri' -> 2.) çözer.
          * Sonraki cümlede kişilerden biri açıkça anılıp tekil zamir ('onu/ona') kullanıldıysa
            kalan diğer kişiye bağlar ('Ahmet gitti ama onu görmedim' -> Mehmet'i).
          * Gerçekten belirsiz tekil zamirleri ('Onu görmedim') yanlış eşlemez, `belirsiz_zamir`
            meta verisiyle şeffaf biçimde işaretler.
    Dönüş: (cozulmus_konusma, cozumler)
    Orijinal konuşma listesi değiştirilmez."""
    sonuc = []
    cozumler = []
    # anahtar -> (ad, kalan_adim)
    son_ad_kisiye = {}
    # anahtar -> ([ad1, ad2, ...], kalan_adim)
    son_coklu_kisiye = {}
    son_soru_adi = None

    for s in konusma:
        anahtar = " ".join(kucult(s["konusmaci"]).split())
        cumle = s["cumle"]
        yeni_cumle = cumle
        hafiza = son_ad_kisiye.get(anahtar)
        onceki_ad = hafiza[0] if (hafiza and hafiza[1] > 0) else None
        if onceki_ad is None and son_soru_adi and "?" not in cumle:
            onceki_ad = son_soru_adi
        coklu_hafiza = son_coklu_kisiye.get(anahtar)
        onceki_coklu = coklu_hafiza[0] if (coklu_hafiza and coklu_hafiza[1] > 0) else None

        bu_adlar = _cumlede_ozel_adlar(cumle)
        belirsiz_isaret = None

        if onceki_ad and not bu_adlar and not _cansiz_nesne_yuklemi_mi(cumle):
            degisti = False
            yeni_cumle, o_degisti = _o_zamirini_coz(yeni_cumle, onceki_ad)
            if o_degisti:
                degisti = True
            for kalip, hal in _ZAMIR_KALIPLAR:
                if kalip.search(yeni_cumle):
                    yerine = _ad_ekle(onceki_ad, hal)
                    yeni_cumle = kalip.sub(lambda _m, y=yerine: y, yeni_cumle)
                    degisti = True
            if degisti:
                cozumler.append({
                    "sira": s["sira"],
                    "konusmaci": s["konusmaci"],
                    "onceki_ad": onceki_ad,
                    "orijinal": cumle,
                    "cozulmus": yeni_cumle,
                })
        elif onceki_coklu and len(onceki_coklu) >= 2 and not _cansiz_nesne_yuklemi_mi(cumle):
            degisti = False
            baglanan_etiket = " ve ".join(onceki_coklu)
            if not bu_adlar:
                # 1) Çoğul zamirler: "İkisini de görmedim" / "Onları tanımıyorum"
                for kalip, hal in _COKLU_ZAMIR_KALIPLAR:
                    if kalip.search(yeni_cumle):
                        yerine = _coklu_ad_birlestir(onceki_coklu[:2], hal)
                        yeni_cumle = kalip.sub(lambda _m, y=yerine: y, yeni_cumle)
                        degisti = True
                # 2) Sıralı zamirler: "İlki ... diğeri ..."
                if _SIRALI_ILK_RE.search(yeni_cumle):
                    yeni_cumle = _SIRALI_ILK_RE.sub(lambda _m, y=onceki_coklu[0]: y, yeni_cumle)
                    degisti = True
                if _SIRALI_IKINCI_RE.search(yeni_cumle):
                    yeni_cumle = _SIRALI_IKINCI_RE.sub(lambda _m, y=onceki_coklu[1]: y, yeni_cumle)
                    degisti = True
                # 3) Hâlâ çözülemeyen tekil zamir varsa gerçekten belirsizdir: dokunma ama işaretle
                if not degisti and (any(k.search(cumle) for k, _ in _ZAMIR_KALIPLAR) or _O_ZAMIR_RE.search(cumle)):
                    belirsiz_isaret = list(onceki_coklu)
            elif len(onceki_coklu) == 2 and len(bu_adlar) == 1:
                # Kısmi eleme: önceki ["Ahmet", "Mehmet"], bu cümlede "Ahmet gitti ama onu görmedim" -> Mehmet
                gecen = kucult(bu_adlar[0])
                kalanlar = [a for a in onceki_coklu if kucult(a) != gecen]
                if len(kalanlar) == 1:
                    hedef_ad = kalanlar[0]
                    for kalip, hal in _ZAMIR_KALIPLAR:
                        if kalip.search(yeni_cumle):
                            yerine = _ad_ekle(hedef_ad, hal)
                            yeni_cumle = kalip.sub(lambda _m, y=yerine: y, yeni_cumle)
                            degisti = True
                            baglanan_etiket = hedef_ad
            if degisti:
                cozumler.append({
                    "sira": s["sira"],
                    "konusmaci": s["konusmaci"],
                    "onceki_ad": baglanan_etiket,
                    "orijinal": cumle,
                    "cozulmus": yeni_cumle,
                })

        if len(bu_adlar) == 1:
            son_ad_kisiye[anahtar] = (bu_adlar[0], pencere)
            son_coklu_kisiye.pop(anahtar, None)
        elif len(bu_adlar) > 1:
            # Birden fazla kişi adı varsa tekil zamir belirsiz olur (sıfırla), çoğul/sıralı hafızayı tut
            son_ad_kisiye.pop(anahtar, None)
            son_coklu_kisiye[anahtar] = (list(bu_adlar), pencere)
        elif _cumlede_cansiz_nesne_odakli_mi(cumle):
            son_ad_kisiye.pop(anahtar, None)
            son_coklu_kisiye.pop(anahtar, None)
        else:
            if hafiza:
                kalan = hafiza[1] - 1
                if kalan > 0:
                    son_ad_kisiye[anahtar] = (hafiza[0], kalan)
                else:
                    son_ad_kisiye.pop(anahtar, None)
            if coklu_hafiza:
                kalan_c = coklu_hafiza[1] - 1
                if kalan_c > 0:
                    son_coklu_kisiye[anahtar] = (coklu_hafiza[0], kalan_c)
                else:
                    son_coklu_kisiye.pop(anahtar, None)

        if "?" in cumle and len(bu_adlar) == 1:
            son_soru_adi = bu_adlar[0]
        elif "?" not in cumle:
            son_soru_adi = None

        kopya = dict(s)
        kopya["cumle"] = yeni_cumle
        if belirsiz_isaret:
            kopya["belirsiz_zamir"] = belirsiz_isaret
        kopya["orijinal_cumle"] = cumle
        sonuc.append(kopya)

    return sonuc, cozumler


# ---------------------------------------------------------------------------
# 3. Ön İfade <-> Ek İfade Karşılaştırması
# ---------------------------------------------------------------------------


def _temel_konusmaci_ve_etiket(s):
    """Konuşmacı etiketinden temel kişiyi ve ifade sürüm etiketini ayırır.
    Örn: 'Şüpheli (Ön İfade)' -> ('şüpheli', 'Şüpheli', 'Ön İfade')
         Aynı konuşmacı farklı '# Tarih:' ile gelmişse tarih sürüm etiketi olur."""
    ad = s["konusmaci"].strip()
    m = _IFADE_SURUM_RE.search(ad)
    if m:
        temel_ad = ad[:m.start()].strip() or ad
        surum = m.group(0).strip(" ()-–")
        if s.get("ifade_tarihi"):
            surum = f"{surum} ({s['ifade_tarihi']})"
        return konusmaci_anahtari(temel_ad), temel_ad, surum
    if s.get("ifade_tarihi"):
        return konusmaci_anahtari(ad), ad, f"Tarih: {s['ifade_tarihi']}"
    if s.get("kaynak_dosya"):
        return konusmaci_anahtari(ad), ad, f"Dosya: {s['kaynak_dosya']}"
    return konusmaci_anahtari(ad), ad, "Tek İfade"


def _ifade_gercekleri(satirlar):
    """Bir ifade bloğundan yapılandırılmış detay haritası çıkarır: {anahtar: (deger, ornek_cumle, sira)}."""
    harita = {}
    for s in satirlar:
        c = s["cumle"]
        for iddia in iddialari_cikar(c, ifade_tarihi=s.get("ifade_tarihi")):
            tur = iddia["tur"]
            if tur == "yer":
                k = f"Yer: {iddia['anahtar']}"
                v = "oradaydı" if iddia["olumlu"] else "orada değildi"
            elif tur == "eskal":
                k = f"Detay ({iddia['anahtar']})"
                v = str(iddia["deger"])
            elif tur == "durum":
                k = f"Durum ({iddia['anahtar']})"
                v = "var/evet" if iddia["olumlu"] else "yok/hayır"
            elif tur == "refakat":
                k = "Refakat"
                v = "birlikte" if iddia["olumlu"] else "yalnız"
            elif tur == "eylem":
                bag = ", ".join(sorted(iddia["baglam"])) if iddia.get("baglam") else ""
                k = f"Eylem: {iddia['anahtar']}" + (f" ({bag})" if bag else "")
                v = "yaptı" if iddia["olumlu"] else "yapmadı"
            elif tur == "varlik":
                k = f"Varlık ({iddia['anahtar']})"
                v = "var" if iddia["olumlu"] else "yok"
            else:
                continue
            harita[k] = {"deger": v, "cumle": c, "sira": s["sira"]}
    return harita


def ifade_fark_analizi(konusma):
    """Aynı kişinin 2 veya daha fazla ifade sürümü (Ön İfade / Ek İfade, farklı # Tarih veya farklı dosya)
    varsa bunları karşılaştırıp eklenen, çıkarılan ve değişen detayları döndürür."""
    gruplar = {}
    ad_harita = {}
    for s in konusma:
        if konusmaci_rolu(s["konusmaci"]) == "delil":
            continue
        temel_k, temel_ad, surum = _temel_konusmaci_ve_etiket(s)
        ad_harita.setdefault(temel_k, temel_ad)
        kisi_surumler = gruplar.setdefault(temel_k, [])
        if not kisi_surumler or kisi_surumler[-1]["surum"] != surum:
            # Aynı sürüm daha önce açıldıysa ona ekle
            mevcut = next((g for g in kisi_surumler if g["surum"] == surum), None)
            if mevcut:
                mevcut["satirlar"].append(s)
            else:
                kisi_surumler.append({"surum": surum, "satirlar": [s]})
        else:
            kisi_surumler[-1]["satirlar"].append(s)

    raporlar = []
    for temel_k, surumler in gruplar.items():
        if len(surumler) < 2:
            continue
        for i in range(len(surumler) - 1):
            ilk, sonra = surumler[i], surumler[i + 1]
            g1 = _ifade_gercekleri(ilk["satirlar"])
            g2 = _ifade_gercekleri(sonra["satirlar"])
            degisen, eklenen, cikarilan = [], [], []
            for k, v2 in g2.items():
                if k not in g1:
                    eklenen.append({"alan": k, "deger": v2["deger"], "sira": v2["sira"], "cumle": v2["cumle"]})
                elif g1[k]["deger"] != v2["deger"]:
                    degisen.append({
                        "alan": k,
                        "once": g1[k]["deger"],
                        "sonra": v2["deger"],
                        "once_sira": g1[k]["sira"],
                        "sonra_sira": v2["sira"],
                        "once_cumle": g1[k]["cumle"],
                        "sonra_cumle": v2["cumle"],
                    })
            for k, v1 in g1.items():
                if k not in g2:
                    cikarilan.append({"alan": k, "deger": v1["deger"], "sira": v1["sira"], "cumle": v1["cumle"]})
            if degisen or eklenen or cikarilan:
                raporlar.append({
                    "konusmaci": ad_harita[temel_k],
                    "ilk_surum": ilk["surum"],
                    "sonraki_surum": sonra["surum"],
                    "degisen": degisen,
                    "eklenen": eklenen,
                    "cikarilan": cikarilan,
                })
    return raporlar


# ---------------------------------------------------------------------------
# 4. Zaman Boşlukları (Karanlık Saat Aralıkları)
# ---------------------------------------------------------------------------

def _saat_bicimle(deger):
    saat = int(deger) % 24
    dk = int(round((deger - int(deger)) * 60))
    if dk == 60:
        saat = (saat + 1) % 24
        dk = 0
    return f"{saat:02d}:{dk:02d}"


def _sure_metni(saat_farki):
    toplam_dk = int(round(saat_farki * 60))
    s, d = divmod(toplam_dk, 60)
    if s and d:
        return f"{s} saat {d} dk"
    if s:
        return f"{s} saat"
    return f"{d} dk"


def zaman_bosluklari_bul(zaman_cizelgesi, esik_saat=1.0):
    """Zaman çizelgesindeki kesin saat kayıtları arasında 'esik_saat' (varsayılan 1 saat) ve
    üzeri açıklanmamış boşlukları bulur.
    - Farklı '# Tarih:' günlerini ayrı gruplar; farklı tarihler arasında sahte gün-içi boşluk üretmez.
    - Gece yarısı geçişlerinde (örn. 23:30 -> 00:15 veya 23:00-01:00) gün dönümünü doğru hesaplar."""
    tarih_gruplari = {}
    for k in zaman_cizelgesi:
        sira_saat = k.get("sira_saat", 99.0)
        if sira_saat >= 99.0:
            continue
        bas = sira_saat
        bit = sira_saat
        zm = k.get("zaman_metni", "")
        m = re.match(r"^(\d{2}):(\d{2})-(\d{2}):(\d{2})$", zm)
        if m:
            bas = int(m.group(1)) + int(m.group(2)) / 60.0
            bit = int(m.group(3)) + int(m.group(4)) / 60.0
            if bit < bas:
                bit += 24.0
        tarih = (k.get("ifade_tarihi") or "").strip()
        tarih_gruplari.setdefault(tarih, []).append((bas, bit, k))

    bosluklar = []
    for tarih, ham_araliklar in tarih_gruplari.items():
        if len(ham_araliklar) < 2:
            continue

        # Gece yarısı geçişi kontrolü: grupta hem geç akşam (>=18:00) hem erken sabah (<06:00)
        # kayıtları var ve gündüz [06:00, 18:00) kaydı yoksa erken sabah saatlerini +24 saat kaydır.
        gece_var = any(b >= 18.0 for b, _, _ in ham_araliklar)
        sabah_var = any(b < 6.0 for b, _, _ in ham_araliklar)
        gunduz_var = any(6.0 <= b < 18.0 for b, _, _ in ham_araliklar)
        if gece_var and sabah_var and not gunduz_var:
            araliklar = [
                (b + 24.0, e + 24.0, kayit) if b < 6.0 else (b, e, kayit)
                for b, e, kayit in ham_araliklar
            ]
        else:
            araliklar = list(ham_araliklar)

        araliklar.sort(key=lambda x: (x[0], x[1]))
        en_uzak_bitis = araliklar[0][1]
        son_kayit = araliklar[0][2]

        for bas, bit, kayit in araliklar[1:]:
            fark = bas - en_uzak_bitis
            if fark >= esik_saat:
                kayit_bosluk = {
                    "baslangic": _saat_bicimle(en_uzak_bitis),
                    "bitis": _saat_bicimle(bas),
                    "sure_metni": _sure_metni(fark),
                    "sure_saat": round(fark, 2),
                    "onceki_kayit": f"#{son_kayit['sira']} {son_kayit['konusmaci']}",
                    "sonraki_kayit": f"#{kayit['sira']} {kayit['konusmaci']}",
                }
                if tarih:
                    kayit_bosluk["tarih"] = tarih
                bosluklar.append(kayit_bosluk)
            if bit >= en_uzak_bitis:
                en_uzak_bitis = bit
                son_kayit = kayit

    return bosluklar


# ---------------------------------------------------------------------------
# 5. Kişi / Plaka / Mekân İlişki Özeti
# ---------------------------------------------------------------------------

_PLAKA_RE = re.compile(r"\b(?:0[1-9]|[1-7]\d|8[01])\s+[A-ZÇĞİÖŞÜ]{1,3}\s+\d{2,4}\b")
_MASKELI_PLAKA_RE = re.compile(r"\[PLAKA(?:_\d+)?\]")


def varlik_iliski_ozeti(konusma):
    """Her konuşmacı/kaynak için geçen mekân, plaka, saat ve kişi adlarını çıkarır;
    birden fazla kaynakta ortak geçen varlıkları bağlantı listesi olarak döndürür."""
    kaynak_varlik = {}
    ortak_harita = {}  # (tur, deger) -> set(konusmaci)

    for s in konusma:
        kon = s["konusmaci"]
        cumle = s.get("orijinal_cumle", s["cumle"])
        kutu = kaynak_varlik.setdefault(kon, {
            "konusmaci": kon,
            "rol": konusmaci_rolu(kon),
            "mekanlar": set(),
            "plakalar": set(),
            "saatler": set(),
            "kisiler": set(),
        })

        # Konuşmacı etiketindeki kişi adları (ör. "Şüpheli (Ahmet Yılmaz)" -> "Ahmet Yılmaz")
        m_parantez = re.search(r"\(([^()]+)\)", kon)
        adlar_eklendi = False
        if m_parantez:
            ic_kelimeler = m_parantez.group(1).strip().split()
            gecerli_kume = set(konusmaci_adlari(m_parantez.group(0)))
            sirali_adlar = [
                w.capitalize()
                for w in ic_kelimeler
                if re.fullmatch(r"[A-Za-zÇĞİÖŞÜçğıöşü]+", w) and kucult(w) in gecerli_kume
            ]
            if len(sirali_adlar) >= 2:
                kutu["kisiler"].add(" ".join(sirali_adlar))
                adlar_eklendi = True
        if not adlar_eklendi:
            for ad in konusmaci_adlari(kon):
                kutu["kisiler"].add(ad.capitalize())

        # Mekânlar (yalın ad, gövde veya "-deydim/-daydım" ek-fiilli konum)
        norm = _tutanak_norm(cumle)
        for k, _ in kelimeler_ekli(norm):
            kk = kucult(k)
            mekan = None
            if kk in BILINEN_MEKANLAR:
                mekan = kk
            else:
                g = govde(kk)
                if g in BILINEN_MEKANLAR:
                    mekan = g
                else:
                    kok_ekfiil = re.sub(
                        r"(?:da|de|ta|te)y(?:d[ıiuü]m|d[ıiuü]n|d[ıiuü]k|d[ıiuü]|m[ıiuü]ş\w*)$",
                        "",
                        kk,
                    )
                    if kok_ekfiil != kk and kok_ekfiil in BILINEN_MEKANLAR:
                        mekan = kok_ekfiil
            if mekan:
                kutu["mekanlar"].add(mekan)
                ortak_harita.setdefault(("Mekân", mekan), set()).add(kon)

        # Plakalar
        for pm in _PLAKA_RE.findall(cumle):
            if not plaka_gecerli(pm):
                continue
            pl = " ".join(pm.split())
            kutu["plakalar"].add(pl)
            ortak_harita.setdefault(("Plaka", pl), set()).add(kon)
        for pm in _MASKELI_PLAKA_RE.findall(cumle):
            kutu["plakalar"].add(pm)
            ortak_harita.setdefault(("Plaka", pm), set()).add(kon)

        # Saatler
        c_kucuk = kucult(norm)
        aralik = _saat_araligi_bul(c_kucuk)
        saat = _saat_noktali_bul(c_kucuk)
        if aralik is not None:
            sm = f"{_saat_bicimle(aralik[0])}-{_saat_bicimle(aralik[1])}"
            kutu["saatler"].add(sm)
        elif saat is not None:
            sm = _saat_bicimle(saat)
            kutu["saatler"].add(sm)
            ortak_harita.setdefault(("Saat", sm), set()).add(kon)

        # Cümlede geçen özel kişi adları
        for ad in _cumlede_ozel_adlar(cumle):
            kutu["kisiler"].add(ad)
            ortak_harita.setdefault(("Kişi", ad), set()).add(kon)

    kaynaklar = []
    for v in kaynak_varlik.values():
        kaynaklar.append({
            "konusmaci": v["konusmaci"],
            "rol": v["rol"],
            "mekanlar": sorted(v["mekanlar"]),
            "plakalar": sorted(v["plakalar"]),
            "saatler": sorted(v["saatler"]),
            "kisiler": sorted(v["kisiler"]),
        })

    ortaklar = []
    for (tur, deger), kisiler in sorted(ortak_harita.items()):
        if len(kisiler) >= 2:
            ortaklar.append({
                "tur": tur,
                "deger": deger,
                "kaynaklar": sorted(kisiler),
            })

    return {"kaynaklar": kaynaklar, "ortak_baglar": ortaklar}
