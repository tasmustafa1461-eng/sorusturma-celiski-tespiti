"""Ön işleme: konuşma dosyasını okur, cümlelere ve kelimelere ayırır."""
import io
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib


def kaynak_klasoru():
    """Paketli (.exe / PyInstaller _MEIPASS) veya kaynak çalışma klasörünü döndürür."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return meipass
    return os.path.dirname(os.path.abspath(__file__))


def kucult(s):
    # Türkçe büyük İ ve I harfleri Python'un lower() fonksiyonunda yanlış dönüşür, önce düzeltiyoruz
    return s.replace("İ", "i").replace("I", "ı").lower()


def katla(s):
    """Yalnız ARAMA için: küçük harfe çevirir ve ı/i farkını kaldırır.
    'IBAN' -> 'iban' (kucult 'ıban' yapardı). Metnin kendisi değiştirilmez."""
    return kucult(s).replace("ı", "i")


_ASCII_CEVIR = str.maketrans({
    "ç": "c", "Ç": "C", "ğ": "g", "Ğ": "G", "ı": "i", "İ": "I",
    "ö": "o", "Ö": "O", "ş": "s", "Ş": "S", "ü": "u", "Ü": "U",
    "â": "a", "Â": "A", "î": "i", "Î": "I", "û": "u", "Û": "U",
})

_MOJIBAKE_HARITA = (
    ("Ã§", "ç"), ("Ã‡", "Ç"), ("ÄŸ", "ğ"), ("Äž", "Ğ"),
    ("Ä±", "ı"), ("Ä°", "İ"), ("Ã¶", "ö"), ("Ã–", "Ö"),
    ("ÅŸ", "ş"), ("Åž", "Ş"), ("Ã¼", "ü"), ("Ãœ", "Ü"),
    ("Ã¢", "â"), ("Ã®", "î"), ("Ã»", "û"),
)

# Harflerin arasında kalmış bariz OCR rakam hataları (plaka/kod/sayı bozulmaz)
_OCR_HARF_ICI_SIFIR = re.compile(r"(?<=[A-Za-zÇĞİÖŞÜçğıöşü])0(?=[A-Za-zÇĞİÖŞÜçğıöşü])")
_OCR_HARF_ICI_BIR = re.compile(r"(?<=[a-zçğıöşü])1(?=[a-zçğıöşü])")

# Yüksek kesinlikli ASCII -> Türkçe sözlüğü (tam kelime eşleşmeleri)
_ASCII_KELIME_SOZLUK = {
    "supheli": "şüpheli", "suphelinin": "şüphelinin", "supheliyi": "şüpheliyi",
    "tanik": "tanık", "tanigin": "tanığın", "musteki": "müşteki", "magdur": "mağdur",
    "cikmadim": "çıkmadım", "ciktim": "çıktım", "cikti": "çıktı", "cikmadi": "çıkmadı",
    "cikmiyorum": "çıkmıyorum", "cikiyorum": "çıkıyorum", "cikarken": "çıkarken",
    "bicak": "bıçak", "bicagi": "bıçağı", "bicakla": "bıçakla", "bicakli": "bıçaklı",
    "gorulmedi": "görülmedi", "goruldu": "görüldü", "gorundu": "göründü", "gorunmedi": "görünmedi",
    "gormedim": "görmedim", "gordum": "gördüm", "gormedi": "görmedi", "gordu": "gördü",
    "gormuyorum": "görmüyorum", "goruyorum": "görüyorum", "gorusmedim": "görüşmedim",
    "gorustum": "görüştüm", "goruntusu": "görüntüsü", "goruntu": "görüntü", "goruntuler": "görüntüler",
    "degildim": "değildim", "degildi": "değildi", "degil": "değil", "degilim": "değilim",
    "icmedim": "içmedim", "ictim": "içtim", "icmiyorum": "içmiyorum", "iciyorum": "içiyorum",
    "icki": "içki", "icinde": "içinde", "icindeki": "içindeki", "iceri": "içeri", "iceride": "içeride",
    "almadim": "almadım", "aldim": "aldım", "almadi": "almadı", "aldi": "aldı",
    "tanimiyorum": "tanımıyorum", "taniyorum": "tanıyorum", "tanimam": "tanımam", "tanimadim": "tanımadım",
    "tanismadik": "tanışmadık", "tanistik": "tanıştık", "tanismadim": "tanışmadım",
    "bulusup": "buluşup", "konustuk": "konuştuk", "omrumde": "ömrümde", "alisveris": "alışveriş", "cikardim": "çıkardım",
    "aksam": "akşam", "aksami": "akşamı", "aksamustu": "akşamüstü",
    "dun": "dün", "oglen": "öğlen", "ogle": "öğle", "ogleden": "öğleden",
    "uc": "üç", "dort": "dört", "bes": "beş", "alti": "altı",
    "gecmis": "geçmiş", "gecen": "geçen", "kapi": "kapı", "kapiyi": "kapıyı", "kapida": "kapıda",
    "arac": "araç", "araci": "aracı", "aracim": "aracım", "aracimla": "aracımla", "aracta": "araçta",
    "sofor": "şoför", "canta": "çanta", "cantayi": "çantayı", "cantada": "çantada", "cuzdan": "cüzdan",
    "guvenlik": "güvenlik", "kayit": "kayıt", "kaydi": "kaydı", "kayitlar": "kayıtlar",
    "sifre": "şifre", "sifremi": "şifremi", "odeme": "ödeme", "odedim": "ödedim", "odemedim": "ödemedim",
    "borc": "borç", "borcum": "borcum", "borclu": "borçlu",
    "acmadim": "açmadım", "actim": "açtım", "acilmadi": "açılmadı", "acildi": "açıldı",
    "acikti": "açıktı", "acik": "açık", "acikca": "açıkça",
    "kapali": "kapalı", "kapaliydi": "kapalıydı", "kapattim": "kapattım", "kapatmadim": "kapatmadım",
    "dokunmadim": "dokunmadım", "dokundum": "dokundum",
    "konusmadim": "konuşmadım", "konustum": "konuştum", "konusuyordum": "konuşuyordum",
    "bulusmadim": "buluşmadım", "bulustum": "buluştum",
    "calismiyor": "çalışmıyor", "calisiyor": "çalışıyor", "calismiyordu": "çalışmıyordu",
    "kirik": "kırık", "yuzunu": "yüzünü", "yuzu": "yüzü", "yuz": "yüz",
    "yalnizdim": "yalnızdım", "yalniz": "yalnız", "yalnizca": "yalnızca",
    "disari": "dışarı", "disarida": "dışarıda", "disaridaydim": "dışarıdaydım", "disariya": "dışarıya",
    "hic": "hiç", "hicbir": "hiçbir", "butun": "bütün", "tum": "tüm",
    "gondermedim": "göndermedim", "gonderdim": "gönderdim",
    "soylemedim": "söylemedim", "soyledim": "söyledim",
    "duymadim": "duymadım", "duydum": "duydum",
    "yapmadim": "yapmadım", "yaptim": "yaptım",
    "kalmadim": "kalmadım", "kaldim": "kaldım",
    "oturmadim": "oturmadım", "oturdum": "oturdum",
    "uyumadim": "uyumadım", "calmadim": "çalmadım", "caldim": "çaldım",
    "basim": "başım", "esim": "eşim", "kardesim": "kardeşim", "oglum": "oğlum", "kizim": "kızım",
    "kirmizi": "kırmızı", "yesil": "yeşil", "sari": "sarı",
    "plakasini": "plakasını", "isyerinde": "işyerinde", "isteydim": "işteydim", "isten": "işten",
    "sube": "şube", "subesi": "şubesi", "sehir": "şehir", "sehirde": "şehirde",
    "kisi": "kişi", "kisilik": "kişilik", "ucak": "uçak", "sarjim": "şarjım", "sarji": "şarjı",
    "komsu": "komşu", "musteri": "müşteri", "sikayet": "şikâyet",
    "evdeydim": "evdeydim", "ofisteydim": "ofisteydim", "okuldaki": "okuldaki",
    "eskisehir": "eskişehir", "diyarbakir": "diyarbakır", "cesme": "çeşme",
    "agustos": "ağustos", "eylul": "eylül", "kasim": "kasım", "aralik": "aralık", "subat": "şubat",
    "sali": "salı", "carsamba": "çarşamba", "persembe": "perşembe",
    "gun": "gün", "gunu": "günü", "gunde": "günde", "gundur": "gündür",
    "ayni": "aynı", "once": "önce", "onceki": "önceki", "baska": "başka",
    "yaninda": "yanında", "yanindaydim": "yanındaydım", "yanimda": "yanımda", "yanimdaydi": "yanımdaydı",
    "civarinda": "civarında", "sularinda": "sularında", "arasinda": "arasında",
}

_KELIME_PARCA_RE = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşü]+")


def ascii_katla(s):
    """Türkçe özel harfleri ASCII karşılıklarına katlar (yalnız karşılaştırma/arama için)."""
    return (s or "").translate(_ASCII_CEVIR)


def _buyuk_harf_koru(orijinal, yeni):
    """Dönüştürülen kelimede orijinalin büyük harf biçimini (Başlık / TÜMÜ) korur."""
    if orijinal.isupper():
        return yeni.replace("i", "İ").replace("ı", "I").upper()
    if orijinal[:1].isupper():
        ilk = "İ" if yeni[:1] == "i" else ("I" if yeni[:1] == "ı" else yeni[:1].upper())
        return ilk + yeni[1:]
    return yeni


def ocr_ve_ascii_norm(metin):
    """Mojibake, kelime içi OCR rakam hataları (k0nusmadim, evdeyd1m) ve ASCII Türkçe
    yazımları ('cikmadim', 'bicak', 'supheli', 'gorulmedi') deterministik biçimde onarır.
    Düzgün yazılmış Türkçe metinleri değiştirmez."""
    if not metin:
        return metin
    s = metin
    # 1) UTF-8/cp1254 mojibake onarımı
    if any(k in s for k, _ in _MOJIBAKE_HARITA):
        for bozuk, dogru in _MOJIBAKE_HARITA:
            s = s.replace(bozuk, dogru)
    # 2) Kelime içi bariz OCR rakamları (0 -> o, 1 -> i)
    s = _OCR_HARF_ICI_SIFIR.sub("o", s)
    s = _OCR_HARF_ICI_BIR.sub("i", s)

    # 3) Yüksek kesinlikli ASCII Türkçe kelime normalizasyonu
    def _duzelt(m):
        kel = m.group(0)
        k = kucult(kel)
        hedef = _ASCII_KELIME_SOZLUK.get(k)
        if hedef and hedef != k:
            return _buyuk_harf_koru(kel, hedef)
        return kel

    return _KELIME_PARCA_RE.sub(_duzelt, s)


_IFADE_SURUM_RE = re.compile(
    r"\s*(?:\(|-|–)?\s*(?:ön\s*ifade|ek\s*ifade|ilk\s*ifade|ikinci\s*ifade|\d+\.\s*ifade|ifade\s*\d+)\s*\)?\s*$",
    re.IGNORECASE,
)


def konusmaci_temel_adi(ad):
    """Konuşmacı etiketinden '(Ön İfade)' / '(Ek İfade)' gibi sürüm eklerini temizler."""
    s = (ad or "").strip()
    m = _IFADE_SURUM_RE.search(s)
    if m:
        temel = s[:m.start()].strip()
        if temel:
            return temel
    return s


def konusmaci_anahtari(ad):
    """'Tanık', 'tanık', 'Şüpheli (Ön İfade)' ve 'Şüpheli (Ek İfade)' aynı temel kişidir."""
    return " ".join(kucult(konusmaci_temel_adi(ad)).split())


SATIR = re.compile(r"^\s*([^:\n]{1,40}?)\s*:\s*(.+?)\s*$")
_ZAMAN_ONEK = re.compile(
    r"^\s*(?:\[\d{1,2}:\d{2}(?::\d{2})?\]|\(\d{1,2}:\d{2}(?::\d{2})?\)|\d{1,2}:\d{2}(?::\d{2})?(?:\s*[-–])?)\s+"
)
_SAAT_KOLON = re.compile(r"(?:^|[\s(\[])\d{1,2}:\d[0-9Oo](?:$|\D)")
_KONUSMACI_ZAMAN_RE = re.compile(
    r"(?:^\s*\d{1,2}[./]\d{1,2}[./]\d{2,4}\b|\bsaat\s+\d{1,2}(?:[.:]\d{2})?\b|\d{1,2}[.:]\d[0-9Oo]\s*$)",
    re.IGNORECASE,
)


def _satir_ayir(satir):
    """'Konuşmacı: cümle' satırını ayırır; baştaki '[14:20]' zaman damgasını temizler ve
    'Saat 21:30'da ...' / '05.11.2026 saat 10.00: ...' gibi zaman ifadelerinin yanlışlıkla
    konuşmacı sanılmasını önler."""
    temiz = _ZAMAN_ONEK.sub("", satir, count=1)
    m = SATIR.match(temiz)
    if not m:
        return None
    konusmaci = m.group(1).strip()
    if any(k in konusmaci for k, _ in _MOJIBAKE_HARITA):
        konusmaci = ocr_ve_ascii_norm(konusmaci)
    icerik = m.group(2)
    # İki nokta işareti HH:MM (veya OCR 20:0O) saat ifadesinin parçasıysa konuşmacı değildir
    kolon_idx = temiz.find(":")
    if kolon_idx > 0:
        pencere = temiz[max(0, kolon_idx - 3):kolon_idx + 4]
        if _SAAT_KOLON.search(pencere):
            return None
    if _KONUSMACI_ZAMAN_RE.search(konusmaci):
        return None
    if konusmaci.count("(") > konusmaci.count(")"):
        return None
    return konusmaci, icerik
TOKEN = re.compile(r"(?:\[[a-zçğıöşüâîû0-9_-]+\]|[a-zçğıöşüâîû0-9]+)(?:['’][a-zçğıöşüâîû]+)?")

# Bunlardan sonra gelen nokta cümle sonu değildir ("Dr. Ali geldi.").
KISALTMALAR = {
    "dr", "prof", "doç", "doc", "yrd", "uzm", "op", "av", "sn", "bkz", "vb", "vs", "no", "nu",
    "mah", "mh", "cad", "cd", "sok", "sk", "blv", "bulv", "apt", "bşk", "müd", "md", "şb",
    "alb", "yzb", "tğm", "ütğm", "bnb", "kur", "kom",
    "org", "gen", "st", "hz", "ord", "öğr", "gör", "arş", "ecz", "tel", "örn",
}
_SON = re.compile(r"[.!?…]+")


def cumlelere_ayir(metin):
    """Metni cümlelere böler. Kısaltma ('Dr.'), tek harf ('A. Kaya') ve sıra sayısından sonra
    küçük harfle devam eden ('3. kattaydım') noktalarda bölmez."""
    metin = metin.strip()
    parcalar, bas = [], 0
    for m in _SON.finditer(metin):
        son = m.end()
        if son < len(metin) and not metin[son].isspace():
            continue                      # "10.30", "a.b" gibi
        if son >= len(metin):
            break
        if m.group() == ".":
            once = re.search(r"(\w+)$", metin[bas:m.start()])
            kelime = once.group(1) if once else ""
            sonraki = metin[son:].lstrip()[:1]
            if kucult(kelime) in KISALTMALAR or (len(kelime) == 1 and kelime.isalpha()):
                continue
            if kelime.isdigit() and sonraki.islower():
                continue
        parcalar.append(metin[bas:son].strip())
        bas = son
    parcalar.append(metin[bas:].strip())
    return [p for p in parcalar if p]


def konusma_oku_ayrintili(metin):
    """'Konuşmacı: cümle' satırlarını okur.
    Dönüş: (konusma, atlanan)
      konusma: [{'sira': 1, 'konusmaci': 'Tanık', 'cumle': '...'}, ...]
      atlanan: [(satır_no, satır), ...]  biçime uymadığı için okunmayan satırlar
    '#' ile başlayan satırlar yorum sayılır, boş satırlar atlanır (bunlar uyarı üretmez)."""
    sonuc, atlanan = [], []
    aktif_tarih = None
    for no, satir in enumerate(metin.splitlines(), 1):
        s_strip = satir.strip()
        if not s_strip:
            continue
        if s_strip.startswith("#"):
            m_t = _TARIH_YORUM.match(s_strip)
            if m_t:
                aktif_tarih = m_t.group(1).strip()
            continue
        ayrilan = _satir_ayir(satir)
        if not ayrilan:
            atlanan.append((no, s_strip))
            continue
        konusmaci, icerik = ayrilan
        for c in cumlelere_ayir(icerik):
            kayit = {"sira": len(sonuc) + 1, "konusmaci": konusmaci, "cumle": c}
            if aktif_tarih:
                kayit["ifade_tarihi"] = aktif_tarih
            sonuc.append(kayit)
    return sonuc, atlanan


def konusma_oku(metin):
    """konusma_oku_ayrintili() ile aynı, yalnız konuşma listesini döndürür."""
    return konusma_oku_ayrintili(metin)[0]


_TARIH_YORUM = re.compile(
    r"^#?\s*(?:(?:ifade|tutanak|düzenleme|duzenleme)\s+)?tarih(?:i)?\s*:\s*"
    r"(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[./]\d{1,2}[./]\d{4})"
    r"(?:\s+saat\s*:\s*\d{1,2}[.:]\d{2}(?:[.:]\d{2})?)?\s*$",
    re.IGNORECASE,
)

# UYAP / resmî tutanak üst başlıkları (tek başına satır olarak gelirse belge rolünü belirler)
_IFADE_EK_RE = r"(?:(?:ek|ön|on|ilk|ikinci|üçüncü|ucuncu|\d+\.)\s+)?"
_UYAP_BASLIK_ROL = (
    (re.compile(rf"^\s*(?:şüpheli|supheli|sanık|sanik|zanlı|zanli)\s+{_IFADE_EK_RE}(?:ifade|sorgu|savunma)\s+tutana[ğg][ıi]\s*$", re.IGNORECASE), "Şüpheli"),
    (re.compile(rf"^\s*(?:görgü\s+tanı[ğg][ıi]|gorgu\s+tanigi)\s+{_IFADE_EK_RE}(?:ifade|bilgi\s+alma)\s+tutana[ğg][ıi]\s*$", re.IGNORECASE), "Görgü Tanığı"),
    (re.compile(rf"^\s*(?:tanık|tanik)\s+{_IFADE_EK_RE}(?:ifade|bilgi\s+alma)\s+tutana[ğg][ıi]\s*$", re.IGNORECASE), "Tanık"),
    (re.compile(rf"^\s*(?:müşteki|musteki|şikayetçi|sikayetci)\s+{_IFADE_EK_RE}(?:ifade|beyan)\s+tutana[ğg][ıi]\s*$", re.IGNORECASE), "Müşteki"),
    (re.compile(rf"^\s*(?:mağdur|magdur)\s+{_IFADE_EK_RE}(?:ifade|beyan)\s+tutana[ğg][ıi]\s*$", re.IGNORECASE), "Mağdur"),
    (re.compile(rf"^\s*{_IFADE_EK_RE}(?:bilgi\s+alma|ifade)\s+tutana[ğg][ıi]\s*$", re.IGNORECASE), "İfade Sahibi"),
)

# Köşeli parantezli bölüm başlıkları: "[DELİL - KGYS Tutanağı]", "[ŞÜPHELİ - Murat Demir]" vb.
_KOSELI_BASLIK_RE = re.compile(r"^\s*\[([^\]]{2,80})\]\s*$")
_TARIH_IC_RE = re.compile(r"(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[./]\d{1,2}[./]\d{4})")
_KOSELI_ROL_DESEN = (
    (re.compile(r"^(?:delil|tespit\s+tutana[ğg][ıi]|kgys|pts|hts|kamera|banka|kriminal|adli\s+tıp|bilirkişi|bilirkisi|olay\s+yeri|tutanak)\b", re.IGNORECASE), "Delil"),
    (re.compile(r"^(?:şüpheli|supheli|sanık|sanik|zanlı|zanli)\b", re.IGNORECASE), "Şüpheli"),
    (re.compile(r"^(?:görgü\s+tanı[ğg][ıi]|gorgu\s+tanigi)\b", re.IGNORECASE), "Görgü Tanığı"),
    (re.compile(r"^(?:tanık|tanik)\b", re.IGNORECASE), "Tanık"),
    (re.compile(r"^(?:müşteki|musteki|şikayetçi|sikayetci)\b", re.IGNORECASE), "Müşteki"),
    (re.compile(r"^(?:mağdur|magdur)\b", re.IGNORECASE), "Mağdur"),
)


def _koseli_baslik_coz(satir_s):
    """'[ROL - Detay]' satırını (rol, kisi_adi, tarih) olarak çözer; değilse None döner."""
    m = _KOSELI_BASLIK_RE.match(satir_s)
    if not m:
        return None
    ic = m.group(1).strip()
    parcalar = re.split(r"\s*[-–:]\s*", ic, maxsplit=1)
    sol = parcalar[0].strip()
    sag = parcalar[1].strip() if len(parcalar) > 1 else ""
    rol = None
    for des, ad in _KOSELI_ROL_DESEN:
        if des.match(sol):
            rol = ad
            break
    if not rol:
        return None
    tarih = None
    mt = _TARIH_IC_RE.search(sag)
    if mt:
        tarih = mt.group(1)
    kisi_adi = None
    if rol != "Delil" and sag:
        parca_sag = [p.strip() for p in re.split(r"\s*[-–]\s*", sag) if p.strip()]
        aday = parca_sag[0] if parca_sag else sag
        temiz_sag = re.sub(
            r"\s+(?:(?:kolluk|cumhuriyet\s+savc[ıi]l[ıi][ğg][ıi]|savc[ıi]l[ıi]k|sulh\s+ceza(?:\s+h[âa]kimli[ğg]i)?|mahkeme)\s+)?"
            r"(?:(?:ön|on|ek|ilk|ikinci|\d+\.)\s+)?"
            r"(?:ifade\s+tutana[ğg][ıi]|sorgu(?:su)?|beyan\s+tutana[ğg][ıi]|ifadesi|beyanı|beyani|ifade|beyan)\s*$",
            "",
            aday,
            flags=re.IGNORECASE,
        ).strip()
        if temiz_sag and not _TARIH_IC_RE.search(temiz_sag) and len(temiz_sag) <= 50:
            kisi_adi = temiz_sag
    return rol, kisi_adi, tarih

# UYAP üst bilgi anahtarları (konuşmacı cümlesi sayılmaz)
_UYAP_META_ANAHTAR = frozenset({
    "soruşturma no", "sorusturma no", "dosya no", "esas no", "hazırlık no", "hazirlik no",
    "tc kimlik no", "t.c. kimlik no", "tckn", "kimlik no",
    "baba adı", "baba adi", "anne adı", "anne adi", "ana adı", "ana adi",
    "doğum yeri", "dogum yeri", "doğum tarihi", "dogum tarihi", "doğum yeri ve tarihi",
    "nüfusa kayıtlı olduğu yer", "ikamet adresi", "adresi", "telefonu", "mesleği", "meslegi",
    "ifade yeri", "ifade başlama saati", "ifade bitiş saati", "ifade saati",
    "ifade alan", "zabıt katibi", "zabit katibi", "müdafi", "mudafi", "vekili", "avukatı", "avukati",
    "olay yeri", "olay tarihi", "suç", "suc", "suç türü", "suc turu",
})
_UYAP_AD_ANAHTAR = frozenset({
    "adı soyadı", "adi soyadi", "ad soyad", "ifade veren", "ifade verenin adı soyadı",
    "şüpheli adı", "supheli adi", "tanık adı", "tanik adi", "müşteki adı", "musteki adi",
})
_UYAP_SIFAT_ANAHTAR = frozenset({"sıfatı", "sifati", "ifade verenin sıfatı", "rolü", "rolu"})
_UYAP_SORU_ETIKET = frozenset({"soruldu", "soru", "sorgu", "soruşturmacı", "sorusturmaci"})
_UYAP_CEVAP_ETIKET = frozenset({"cevaben", "cevap", "beyanında", "beyaninda", "beyanı", "beyani", "ifadesi", "ifadesinde"})


def _uyap_konusmaci_adi(belge_rolu, belge_kisi_adi, varsayilan_konusmaci):
    """UYAP başlık/kimlik bilgisinden standart konuşmacı etiketi üretir (ör. 'Şüpheli (Ahmet Yılmaz)')."""
    rol = belge_rolu or varsayilan_konusmaci or "İfade Sahibi"
    if belge_kisi_adi and belge_kisi_adi.lower() not in rol.lower():
        return f"{rol} ({belge_kisi_adi})"
    return rol


def _uyap_sifat_norm(deger):
    d = kucult(deger).strip()
    if any(k in d for k in ("şüpheli", "supheli", "sanık", "sanik", "zanlı", "zanli")):
        return "Şüpheli"
    if "görgü" in d or "gorgu" in d:
        return "Görgü Tanığı"
    if "tanık" in d or "tanik" in d:
        return "Tanık"
    if "müşteki" in d or "musteki" in d or "şikayetçi" in d or "sikayetci" in d:
        return "Müşteki"
    if "mağdur" in d or "magdur" in d:
        return "Mağdur"
    return None


def tutanak_oku_ayrintili(metin, varsayilan_konusmaci=None, kaynak_dosya=None, baslangic_sira=1):
    """Çok satırlı resmî tutanak/ifade paragraflarını okur ve konuşmacı başlamadan önceki
    biçimsiz satırları `atlanan` listesinde döndürür.
    Dönüş: (konusma, atlanan)
    'Konuşmacı:' satırından sonraki başsız devam satırları aktif konuşmacıya bağlanır.
    UYAP 'ŞÜPHELİ/TANIK İFADE TUTANAĞI', 'Adı Soyadı:', 'Sıfatı:', 'SORULDU:' / 'CEVABEN:'
    yapılarını otomatik tanır ve cevapları ilgili ifade sahibine bağlar.
    '# Tarih: YYYY-AA-GG' veya 'İfade Tarihi: GG.AA.YYYY' satırı sonraki satırlara ifade_tarihi işler."""
    sonuc, atlanan = [], []
    aktif_konusmaci = varsayilan_konusmaci
    aktif_tarih = None
    belge_rolu = None
    belge_kisi_adi = None
    for no, satir in enumerate(metin.splitlines(), 1):
        s = satir.strip()
        if not s:
            continue
        if s.startswith("#") or _TARIH_YORUM.match(s):
            m_t = _TARIH_YORUM.match(s)
            if m_t:
                aktif_tarih = m_t.group(1).strip()
            continue

        # Köşeli parantezli bölüm başlığı ("[DELİL - KGYS]", "[ŞÜPHELİ - Murat Demir]")
        koseli = _koseli_baslik_coz(s)
        if koseli:
            belge_rolu, belge_kisi_adi, k_tarih = koseli
            if k_tarih:
                aktif_tarih = k_tarih
            aktif_konusmaci = _uyap_konusmaci_adi(belge_rolu, belge_kisi_adi, varsayilan_konusmaci)
            continue

        # UYAP belge başlığı kontrolü (yeni tutanak başladığında rolü günceller, kişiyi sıfırlar)
        baslik_eslesti = False
        for des, rol in _UYAP_BASLIK_ROL:
            if des.match(s):
                belge_rolu = rol
                belge_kisi_adi = None
                aktif_konusmaci = _uyap_konusmaci_adi(belge_rolu, belge_kisi_adi, varsayilan_konusmaci)
                baslik_eslesti = True
                break
        if baslik_eslesti:
            continue

        # Tek başına "SORULDU:" veya "CEVABEN:" satırı (metin alt satırda devam ediyorsa)
        if s.endswith(":"):
            yaln_etiket = kucult(s[:-1]).strip()
            if yaln_etiket in _UYAP_SORU_ETIKET:
                aktif_konusmaci = "Soru"
                continue
            if yaln_etiket in _UYAP_CEVAP_ETIKET:
                aktif_konusmaci = _uyap_konusmaci_adi(belge_rolu, belge_kisi_adi, varsayilan_konusmaci)
                continue

        ayrilan = _satir_ayir(satir)
        if ayrilan:
            etiket, icerik = ayrilan
            etiket_k = kucult(etiket).strip()
            if etiket_k in _UYAP_AD_ANAHTAR:
                temiz_ad = icerik.strip().strip(".,;:")
                if temiz_ad and len(temiz_ad) <= 60:
                    belge_kisi_adi = temiz_ad
                    aktif_konusmaci = _uyap_konusmaci_adi(belge_rolu, belge_kisi_adi, varsayilan_konusmaci)
                continue
            if etiket_k in _UYAP_SIFAT_ANAHTAR:
                yeni_rol = _uyap_sifat_norm(icerik)
                if yeni_rol:
                    belge_rolu = yeni_rol
                    aktif_konusmaci = _uyap_konusmaci_adi(belge_rolu, belge_kisi_adi, varsayilan_konusmaci)
                continue
            if etiket_k in _UYAP_META_ANAHTAR:
                continue
            if etiket_k in _UYAP_SORU_ETIKET:
                aktif_konusmaci = "Soru"
            elif etiket_k in _UYAP_CEVAP_ETIKET:
                aktif_konusmaci = _uyap_konusmaci_adi(belge_rolu, belge_kisi_adi, varsayilan_konusmaci)
            else:
                aktif_konusmaci = etiket
        else:
            if not aktif_konusmaci:
                atlanan.append((no, s))
                continue
            icerik = s
        for c in cumlelere_ayir(icerik):
            kayit = {
                "sira": baslangic_sira + len(sonuc),
                "konusmaci": aktif_konusmaci,
                "cumle": c,
            }
            if kaynak_dosya:
                kayit["kaynak_dosya"] = kaynak_dosya
            if aktif_tarih:
                kayit["ifade_tarihi"] = aktif_tarih
            sonuc.append(kayit)
    return sonuc, atlanan


def tutanak_oku(metin, varsayilan_konusmaci=None, kaynak_dosya=None, baslangic_sira=1):
    """Çok satırlı resmî tutanak/ifade paragraflarını okur (yalnız konuşma listesini döndürür)."""
    return tutanak_oku_ayrintili(
        metin,
        varsayilan_konusmaci=varsayilan_konusmaci,
        kaynak_dosya=kaynak_dosya,
        baslangic_sira=baslangic_sira,
    )[0]


def coklu_dosya_oku(yollar, maskele_fn=None):
    """Birden fazla ifade/delil dosyasını okuyup tek bir soruşturma listesinde birleştirir.
    Dönüş: (konusma, uyarilar, toplam_maske_sayac)"""
    konusma, uyarilar, toplam_sayac = [], [], {}
    for yol in yollar:
        metin, uyari = dosya_oku(yol)
        if uyari:
            uyarilar.append(f"{os.path.basename(yol)}: {uyari}")
        if maskele_fn:
            metin, sayac = maskele_fn(metin)
            for k, v in sayac.items():
                toplam_sayac[k] = toplam_sayac.get(k, 0) + v
        ad = os.path.splitext(os.path.basename(yol))[0]
        parcalar = tutanak_oku(
            metin,
            varsayilan_konusmaci=ad,
            kaynak_dosya=os.path.basename(yol),
            baslangic_sira=len(konusma) + 1,
        )
        konusma.extend(parcalar)
    return konusma, uyarilar, toplam_sayac


_AZAMI_ZIP_XML_BAYT = 20 * 1024 * 1024  # XML zip-bomb koruması (20 MB)
_AZAMI_PDF_AKIS_BAYT = 10 * 1024 * 1024  # Tek PDF akışı açma sınırı (10 MB)
_AZAMI_PDF_TOPLAM_BAYT = 40 * 1024 * 1024  # Tüm PDF akışları toplam açma sınırı (40 MB)


def _zip_guvenli_oku(zf, giris_adi, azami_bayt=_AZAMI_ZIP_XML_BAYT):
    """ZIP içindeki bir XML dosyasını sıkıştırma bombasına karşı boyut sınırı ile okur."""
    bilgi = zf.getinfo(giris_adi)
    if bilgi.file_size > azami_bayt:
        raise ValueError(
            f"Belge içi '{giris_adi}' bileşeni izin verilen sınırı aşıyor "
            f"({bilgi.file_size // (1024 * 1024)} MB > {azami_bayt // (1024 * 1024)} MB)."
        )
    parcalar = []
    toplam = 0
    with zf.open(bilgi, "r") as akis:
        while True:
            parca = akis.read(65536)
            if not parca:
                break
            toplam += len(parca)
            if toplam > azami_bayt:
                raise ValueError(
                    f"Belge içi '{giris_adi}' açılırken boyut sınırı aşıldı "
                    f"(en fazla {azami_bayt // (1024 * 1024)} MB)."
                )
            parcalar.append(parca)
    return b"".join(parcalar)


def _pdf_guvenli_ac(ham_akis, azami_bayt=_AZAMI_PDF_AKIS_BAYT):
    """PDF zlib akışını açma bombasına karşı boyut sınırı ile açar."""
    for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
        try:
            acici = zlib.decompressobj(wbits)
            veri = acici.decompress(ham_akis, azami_bayt + 1)
            if len(veri) > azami_bayt or acici.unconsumed_tail:
                raise ValueError(
                    f"PDF içerik akışı izin verilen açma sınırını aşıyor (en fazla {azami_bayt // (1024 * 1024)} MB)."
                )
            kalan = acici.flush()
            if len(veri) + len(kalan) > azami_bayt:
                raise ValueError(
                    f"PDF içerik akışı izin verilen açma sınırını aşıyor (en fazla {azami_bayt // (1024 * 1024)} MB)."
                )
            return veri + kalan
        except zlib.error:
            continue
    return None


def docx_metin_oku(ham_bytes):
    """Word (.docx) belgesinin ham baytlarından ek kütüphane olmadan düz metin çıkarır."""
    try:
        with zipfile.ZipFile(io.BytesIO(ham_bytes)) as zf:
            xml_veri = _zip_guvenli_oku(zf, "word/document.xml")
    except (zipfile.BadZipFile, KeyError) as e:
        raise ValueError(f"Geçerli bir .docx belgesi değil: {e}") from e
    kok = ET.fromstring(xml_veri)
    paragraflar = []
    for p in kok.iter():
        if p.tag.endswith("}p"):
            parcalar = []
            for el in p.iter():
                if el.tag.endswith("}t") and el.text:
                    parcalar.append(el.text)
                elif el.tag.endswith("}tab"):
                    parcalar.append(" ")
                elif el.tag.endswith("}br"):
                    parcalar.append("\n")
            satir = "".join(parcalar).strip()
            if satir:
                for alt in satir.splitlines():
                    if alt.strip():
                        paragraflar.append(alt.strip())
    return "\n".join(paragraflar)


def udf_metin_oku(ham_bytes):
    """UYAP (.udf) belgesinin ham baytlarından ek kütüphane olmadan düz metin çıkarır.
    UYAP .udf dosyaları içinde content.xml barındıran standart ZIP arşivleridir."""
    try:
        with zipfile.ZipFile(io.BytesIO(ham_bytes)) as zf:
            xml_ad = None
            for ad in zf.namelist():
                if ad.lower().endswith("content.xml"):
                    xml_ad = ad
                    break
            if not xml_ad:
                raise KeyError("content.xml bulunamadı")
            xml_veri = _zip_guvenli_oku(zf, xml_ad)
    except (zipfile.BadZipFile, KeyError) as e:
        raise ValueError(f"Geçerli bir UYAP .udf belgesi değil: {e}") from e
    try:
        kok = ET.fromstring(xml_veri)
    except ET.ParseError as e:
        raise ValueError(f"UYAP .udf XML içeriği bozuk: {e}") from e

    for el in kok.iter():
        if el.tag == "content" or el.tag.endswith("}content"):
            if el.text and el.text.strip():
                satirlar = [s.rstrip() for s in el.text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
                return "\n".join(satirlar).strip()

    # Yedek: content etiketi boşsa metin düğümlerini topla
    parcalar = []
    for el in kok.iter():
        if el.text and el.text.strip() and el.tag not in ("properties", "styles"):
            parcalar.append(el.text.strip())
    return "\n".join(parcalar).strip()


_PDF_STREAM_RE = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.DOTALL)
_PDF_BT_ET_RE = re.compile(rb"BT(.*?)ET", re.DOTALL)
_PDF_HEX_RE = re.compile(rb"<([0-9A-Fa-f\s]+)>")


def _pdf_str_coz(ham_parca):
    """PDF parantez içi string literal kaçışlarını (\\n, \\(, \\ddd) çözer."""
    out = bytearray()
    i = 0
    n = len(ham_parca)
    while i < n:
        b = ham_parca[i]
        if b == 92 and i + 1 < n:  # backslash
            nxt = ham_parca[i + 1]
            if nxt in (ord("n"), ord("r")):
                out.append(10)
                i += 2
            elif nxt == ord("t"):
                out.append(9)
                i += 2
            elif nxt in (ord("("), ord(")"), 92):
                out.append(nxt)
                i += 2
            elif 48 <= nxt <= 55:  # oktal \ddd
                j = i + 1
                while j < min(n, i + 4) and 48 <= ham_parca[j] <= 55:
                    j += 1
                out.append(int(ham_parca[i + 1:j], 8) & 0xFF)
                i = j
            elif nxt in (10, 13):  # satır devamı
                i += 2
                if nxt == 13 and i < n and ham_parca[i] == 10:
                    i += 1
            else:
                out.append(nxt)
                i += 2
        else:
            out.append(b)
            i += 1
    raw = bytes(out)
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", errors="ignore")
    for enc in ("utf-8", "cp1254", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="ignore")


def _pdf_hex_coz(hex_bytes):
    temiz = re.sub(rb"\s+", b"", hex_bytes)
    if len(temiz) % 2 == 1:
        temiz += b"0"
    try:
        raw = bytes.fromhex(temiz.decode("ascii"))
    except ValueError:
        return ""
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", errors="ignore")
    if len(raw) >= 2 and raw[0] == 0:
        return raw.decode("utf-16-be", errors="ignore")
    for enc in ("utf-8", "cp1254", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return ""


def _pdf_icerik_metin_cikar(icerik_bytes):
    """PDF içerik akışındaki BT..ET metin bloklarından Tj/TJ metin parçalarını çıkarır."""
    satirlar = []
    for blok in _PDF_BT_ET_RE.findall(icerik_bytes):
        parcalar = []
        i = 0
        n = len(blok)
        while i < n:
            ch = blok[i]
            if ch == ord("("):
                derin = 1
                j = i + 1
                while j < n and derin > 0:
                    if blok[j] == 92:
                        j += 2
                        continue
                    if blok[j] == ord("("):
                        derin += 1
                    elif blok[j] == ord(")"):
                        derin -= 1
                    j += 1
                parcalar.append(_pdf_str_coz(blok[i + 1:j - 1]))
                i = j
            elif ch == ord("<") and i + 1 < n and blok[i + 1] != ord("<"):
                kapan = blok.find(b">", i + 1)
                if kapan != -1:
                    parcalar.append(_pdf_hex_coz(blok[i + 1:kapan]))
                    i = kapan + 1
                else:
                    i += 1
            else:
                i += 1
        satir = "".join(parcalar).strip()
        if satir:
            satirlar.append(satir)
    return "\n".join(satirlar)


def pdf_metin_oku(ham_bytes):
    """Metin katmanlı .pdf belgesinden düz metin çıkarır.
    Varsa opsiyonel pypdf/fitz kullanır; yoksa saf Python (zlib FlateDecode + BT/ET) ile okur.
    Taranmış görüntü (OCR gerektiren) PDF'lerde açıklayıcı ValueError fırlatır."""
    if not ham_bytes or b"%PDF-" not in ham_bytes[:1024]:
        raise ValueError("Geçerli bir .pdf belgesi değil (%PDF- başlığı bulunamadı).")

    # 1) Opsiyonel pypdf varsa (en doğru font/ToUnicode desteği)
    try:
        import pypdf  # type: ignore
        okuyucu = pypdf.PdfReader(io.BytesIO(ham_bytes))
        sayfalar = [(s.extract_text() or "").strip() for s in okuyucu.pages]
        metin = "\n".join(p for p in sayfalar if p).strip()
        if metin:
            return metin
    except ImportError:
        pass
    except Exception:
        pass

    # 2) Saf Python yedek (harici bağımlılık gerekmez)
    parcalar = []
    toplam_acilan = 0
    for ham_akis in _PDF_STREAM_RE.findall(ham_bytes):
        cozulmus = _pdf_guvenli_ac(ham_akis)
        veri = cozulmus if cozulmus is not None else ham_akis
        toplam_acilan += len(veri)
        if toplam_acilan > _AZAMI_PDF_TOPLAM_BAYT:
            raise ValueError(
                f"PDF belgesi izin verilen toplam içerik sınırını aşıyor "
                f"(en fazla {_AZAMI_PDF_TOPLAM_BAYT // (1024 * 1024)} MB)."
            )
        if b"BT" in veri and b"ET" in veri:
            cikan = _pdf_icerik_metin_cikar(veri)
            if cikan:
                parcalar.append(cikan)

    sonuc = "\n".join(p for p in parcalar if p.strip()).strip()
    if not sonuc:
        raise ValueError(
            "PDF dosyasından metin çıkarılamadı (taranmış görüntü / OCR gerektiren PDF olabilir). "
            "Önce metin katmanlı PDF veya .txt / .docx / .udf biçimine dönüştürün."
        )
    return sonuc


def dosya_oku(yol):
    """Dosyayı (.txt, .docx, UYAP .udf veya metin katmanlı .pdf) okur. Dönüş: (metin, uyarı ya da None).
    UTF-8 değilse Türkçe Windows kodlamasıyla (cp1254) okur ve bunu açıkça söyler."""
    with open(yol, "rb") as f:
        ham = f.read()
    yol_kucuk = yol.lower()
    if yol_kucuk.endswith(".docx"):
        try:
            return docx_metin_oku(ham), None
        except ValueError as e:
            raise ValueError(f"'{yol}' okunamadı ({e}).") from e
    if yol_kucuk.endswith(".udf"):
        try:
            return udf_metin_oku(ham), None
        except ValueError as e:
            raise ValueError(f"'{yol}' okunamadı ({e}).") from e
    if yol_kucuk.endswith(".pdf"):
        try:
            return pdf_metin_oku(ham), None
        except ValueError as e:
            raise ValueError(f"'{yol}' okunamadı ({e}).") from e
    try:
        return metin_baytlarini_coz(ham)
    except ValueError as e:
        raise ValueError(f"'{yol}' okunamadı. {e}") from e


def metin_baytlarini_coz(ham):
    """Düz metin (.txt) baytlarını çözer. Dönüş: (metin, uyarı ya da None).
    Sıra: UTF-16 BOM (Not Defteri 'Unicode') -> UTF-8 (BOM'lu/BOM'suz) -> Türkçe Windows (cp1254)."""
    if ham[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            return ham.decode("utf-16"), None
        except UnicodeDecodeError:
            pass
    try:
        return ham.decode("utf-8-sig"), None
    except UnicodeDecodeError:
        pass
    try:
        return ham.decode("cp1254"), ("Uyarı: dosya UTF-8 değil; Türkçe Windows kodlamasıyla (cp1254) "
                                      "okundu. Harfler bozuk görünüyorsa dosyayı UTF-8 olarak kaydedin.")
    except UnicodeDecodeError as e:
        raise ValueError(
            "Dosya UTF-8, UTF-16 ya da Windows-1254 kodlamasında değil. "
            "Not Defteri'nde 'Farklı Kaydet' > Kodlama: UTF-8 seçip yeniden deneyin."
        ) from e


def kelimelere_ayir(cumle):
    """Küçük harfe çevirir, kesme işaretinden sonrasını atar (Ali'yi -> ali)."""
    return [t.split("'")[0].split("’")[0] for t in TOKEN.findall(kucult(cumle))]


from functools import lru_cache


@lru_cache(maxsize=4096)
def _kelimeler_ekli_onbellekli(cumle):
    sonuc = []
    for t in TOKEN.findall(kucult(cumle)):
        parca = re.split(r"['’]", t, maxsplit=1)
        sonuc.append((parca[0], parca[1] if len(parca) > 1 else ""))
    return tuple(sonuc)


def kelimeler_ekli(cumle):
    """Kesme işaretinden sonraki eki de verir: "Ali'nin" -> ('ali', 'nin'), "gördüm" -> ('gördüm', '')."""
    return list(_kelimeler_ekli_onbellekli(cumle))
