"""Ön işleme: konuşma dosyasını okur, cümlelere ve kelimelere ayırır."""
import io
import os
import re
import xml.etree.ElementTree as ET
import zipfile


def kucult(s):
    # Türkçe büyük İ ve I harfleri Python'un lower() fonksiyonunda yanlış dönüşür, önce düzeltiyoruz
    return s.replace("İ", "i").replace("I", "ı").lower()


def katla(s):
    """Yalnız ARAMA için: küçük harfe çevirir ve ı/i farkını kaldırır.
    'IBAN' -> 'iban' (kucult 'ıban' yapardı). Metnin kendisi değiştirilmez."""
    return kucult(s).replace("ı", "i")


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
_SAAT_KOLON = re.compile(r"(?:^|[\s(\[])\d{1,2}:\d{2}(?:$|\D)")


def _satir_ayir(satir):
    """'Konuşmacı: cümle' satırını ayırır; baştaki '[14:20]' zaman damgasını temizler ve
    'Saat 21:30'da ...' gibi saat ifadelerinin yanlışlıkla konuşmacı sanılmasını önler."""
    temiz = _ZAMAN_ONEK.sub("", satir, count=1)
    m = SATIR.match(temiz)
    if not m:
        return None
    konusmaci = m.group(1).strip()
    icerik = m.group(2)
    # İki nokta işareti boşluksuz HH:MM saat ifadesinin parçasıysa (ör. "Saat 21:30'da ...") konuşmacı değildir
    kolon_idx = temiz.find(":")
    if kolon_idx > 0:
        pencere = temiz[max(0, kolon_idx - 3):kolon_idx + 4]
        if _SAAT_KOLON.search(pencere):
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


_TARIH_YORUM = re.compile(r"^#\s*tarih\s*:\s*(.+?)\s*$", re.IGNORECASE)


def tutanak_oku_ayrintili(metin, varsayilan_konusmaci=None, kaynak_dosya=None, baslangic_sira=1):
    """Çok satırlı resmî tutanak/ifade paragraflarını okur ve konuşmacı başlamadan önceki
    biçimsiz satırları `atlanan` listesinde döndürür.
    Dönüş: (konusma, atlanan)
    'Konuşmacı:' satırından sonraki başsız devam satırları aktif konuşmacıya bağlanır.
    '# Tarih: YYYY-AA-GG' yorumu varsa sonraki satırlara ifade_tarihi olarak işlenir."""
    sonuc, atlanan = [], []
    aktif_konusmaci = varsayilan_konusmaci
    aktif_tarih = None
    for no, satir in enumerate(metin.splitlines(), 1):
        s = satir.strip()
        if not s:
            continue
        if s.startswith("#"):
            m_t = _TARIH_YORUM.match(s)
            if m_t:
                aktif_tarih = m_t.group(1).strip()
            continue
        ayrilan = _satir_ayir(satir)
        if ayrilan:
            aktif_konusmaci, icerik = ayrilan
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


def docx_metin_oku(ham_bytes):
    """Word (.docx) belgesinin ham baytlarından ek kütüphane olmadan düz metin çıkarır."""
    try:
        with zipfile.ZipFile(io.BytesIO(ham_bytes)) as zf:
            xml_veri = zf.read("word/document.xml")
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
            xml_veri = zf.read(xml_ad)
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


def dosya_oku(yol):
    """Dosyayı (.txt, .docx veya UYAP .udf) okur. Dönüş: (metin, uyarı ya da None).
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
    try:
        return ham.decode("utf-8-sig"), None
    except UnicodeDecodeError:
        pass
    try:
        return ham.decode("cp1254"), ("Uyarı: dosya UTF-8 değil; Türkçe Windows kodlamasıyla (cp1254) "
                                      "okundu. Harfler bozuk görünüyorsa dosyayı UTF-8 olarak kaydedin.")
    except UnicodeDecodeError as e:
        raise ValueError(
            f"'{yol}' okunamadı. Dosya UTF-8 ya da Windows-1254 kodlamasında değil. "
            "Not Defteri'nde 'Farklı Kaydet' > Kodlama: UTF-8 seçip yeniden deneyin."
        ) from e


def kelimelere_ayir(cumle):
    """Küçük harfe çevirir, kesme işaretinden sonrasını atar (Ali'yi -> ali)."""
    return [t.split("'")[0].split("’")[0] for t in TOKEN.findall(kucult(cumle))]


def kelimeler_ekli(cumle):
    """Kesme işaretinden sonraki eki de verir: "Ali'nin" -> ('ali', 'nin'), "gördüm" -> ('gördüm', '')."""
    sonuc = []
    for t in TOKEN.findall(kucult(cumle)):
        parca = re.split(r"['’]", t, maxsplit=1)
        sonuc.append((parca[0], parca[1] if len(parca) > 1 else ""))
    return sonuc
