"""Ek anlamsal ve alan-içi çelişki kuralları (v2.0 — saf Python, çevrimdışı).

Kural tabanlı temel iddia eşleştiricisinin yakalamakta zorlandığı ancak yüksek kesinlikle
tespit edilebilen aynı-konuşmacı anlamsal tutarsızlıklarını yakalar:
  1. Süreç / mesai zıtlığı ("işten erken çıktım" <-> "mesai bitene kadar işteydim")
  2. Sürücü / direksiyon çakışması ("arabayı ben kullanıyordum" <-> "direksiyonda Ali vardı")
  3. Kurum aidiyeti çelişkisi ("bankadan arıyorum" <-> "bankayla ilgim yok")
  4. Aciliyet zıtlığı ("bugün içinde / hemen işlem yapmalısınız" <-> "acelesi yok")
  5. Güvenlik-aksiyon çelişkisi ("paranız güvende" <-> "hemen başka hesaba aktarmanız lazım")
  6. Bilgi/şifre/kod istememe beyanı <-> doğrudan bilgi/şifre/kod isteme talebi
"""
import re
from itertools import combinations

from on_isleme import konusmaci_anahtari, konusmaci_temel_adi, kucult
from zaman import zaman_anahtari, zaman_bul, zaman_esit

_TIRNAK = re.compile(r"(?:(?<=\s)|^)[\"“”‘'«](.+?)[\"“”’'»](?=[\s.,!?;:]|$)")

_ERKEN_CIKIS = re.compile(r"\b(işten|ofisten|okuldan|toplantıdan|mesaiden)\s+erken\s+(?:çıktım|ayrıldım)\b")
_SONUNA_KADAR = re.compile(
    r"\b(mesai\s+(?:bitene|bitimine|sonuna)|kapanışa|sonuna)\s+kadar\s+"
    r"(işteydim|ofisteydim|oradaydım|okuldaydım|çalıştım|kaldım|işte\s+kaldım|ofiste\s+kaldım)\b"
)

_ERKEN_YER_GRUP = {
    "işten": "iş",
    "ofisten": "iş",
    "mesaiden": "iş",
    "okuldan": "okul",
    "toplantıdan": "toplantı",
}


def _sonuna_kadar_yer_grubu(m):
    onek, yer = m.group(1), m.group(2)
    if yer == "okuldaydım":
        return "okul"
    if yer in ("işteydim", "ofisteydim", "işte kaldım", "ofiste kaldım", "çalıştım"):
        return "iş"
    if onek.startswith("mesai"):
        return "iş"
    return None

_BEN_SURUCU = re.compile(
    r"\b(?:arabayı|aracı)\s+ben\s+(?:kullanıyordum|sürüyordum|kullandım|sürdüm)\b"
    r"|\bben\s+(?:arabayı|aracı)\s+(?:kullanıyordum|sürüyordum|kullandım|sürdüm)\b"
    r"|\b(?:arabayı|aracı)\s+(?:kullanıyordum|sürüyordum|kullandım|sürdüm)\b"
    r"|\bdireksiyonda\s+ben\s+(?:vardım|oturuyordum)\b"
    r"|\b(?:ben\s+)?direksiyondaydım\b"
    r"|\bsürücü\s+koltuğunda\s+ben\s+(?:vardım|oturuyordum)\b"
    r"|\b(?:ben\s+)?sürücü\s+koltuğundaydım\b"
)
_BEN_SURUCU_INKAR = re.compile(
    r"\b(?:arabayı|aracı)\s+(?:ben\s+)?(?:sürmedim|kullanmadım|sürmüyordum|kullanmıyordum)\b"
    r"|\bben\s+(?:arabayı|aracı)\s+(?:sürmedim|kullanmadım|sürmüyordum|kullanmıyordum)\b"
    r"|\b(?:direksiyonda|sürücü\s+koltuğunda)\s+(?:ben\s+)?(?:yoktum|değildim)\b"
)

_SURUCU_KISI_KELIMELER = {
    "o", "kendisi", "biri", "birisi", "başkası", "şahıs", "adam", "kadın", "kişi",
    "şoför", "sürücü", "arkadaşım", "arkadaşı", "arkadaş", "kardeşim", "kardeşi",
    "abim", "ağabeyim", "ablam", "babam", "annem", "eşim", "karım", "kocam",
    "oğlum", "kızım", "dayım", "amcam", "teyzem", "halam", "kuzenim", "komşum",
    "patronum", "müdürüm", "ortağım", "tanıdığım", "tanık", "şüpheli", "sanık",
    "yeğenim", "eniştem", "kayınbiraderim",
}
_DIREKSIYON_BASKASI = re.compile(
    r"\b[Dd]ireksiyonda\s+(\[KİŞİ(?:_\d+)?\]|[A-Za-zÇĞİÖŞÜçğıöşü]{2,}(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü]{2,})?)\s+(?:vardı|oturuyordu)\b"
)
_ARAC_BASKASI = re.compile(
    r"\b(?:[Aa]rabayı|[Aa]racı)\s+(\[KİŞİ(?:_\d+)?\]|[A-Za-zÇĞİÖŞÜçğıöşü]{2,}(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü]{2,})?)\s+(?:kullanıyordu|sürüyordu|kullandı|sürdü)\b"
    r"|\b(\[KİŞİ(?:_\d+)?\]|[A-Za-zÇĞİÖŞÜçğıöşü]{2,}(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü]{2,})?)\s+(?:arabayı|aracı)\s+(?:kullanıyordu|sürüyordu|kullandı|sürdü)\b"
)
_SURUCU_ADAY_DISLA = {
    "dün", "bugün", "yarın", "sabah", "öğlen", "akşam", "gece", "saat",
    "ben", "biz", "hiç", "asla", "sonra", "önce", "ama", "fakat", "ancak", "ve",
}

_KURUM_ARIYORUM = re.compile(r"\b(banka\w*|emniyet\w*|polis\w*|savcılı\w*|kargo\w*|operatör\w*)\s+(?:genel\s+müdürlüğünden\s+)?arıyor(?:um|uz)\b|\b(banka)dan\s+arıyor(?:um|uz)\b")
_KURUM_ILGI_YOK = re.compile(
    r"\b(banka|emniyet|polis|savcılık|kargo|operatör)\w*\s+"
    r"(?:(?:hiçbir|hiç|herhangi\s+bir|bir)\s+)?(?:ilgim|alakam|bağlantım|bağım)\s+yok\b"
    r"|\bhangi\s+(banka)\w*\s+çalıştığınızı\s+bilmiyorum\b"
)
_KURUM_KIMLIK_GRUPLARI = [
    ("emniyet", re.compile(r"\b(?:emniyet(?:\s+genel\s+müdürlüğü)?\w*|polis\w*|asayiş\w*|jandarma\w*)\b")),
    ("yargi", re.compile(r"\b(?:savcılı\w*|savcı\w*|mahkeme\w*|adliye\w*)\b")),
    ("banka", re.compile(r"\b(?:banka\w*|kart\s+güvenlik\s+merkez\w*)\b")),
    ("kargo", re.compile(r"\b(?:kargo\w*|ptt\w*)\b")),
    ("telekom", re.compile(r"\b(?:operatör\w*|telekom\w*)\b")),
    ("sigorta", re.compile(r"\b(?:sigorta\w*)\b")),
]
_KURUM_ROL_BEYANI = re.compile(
    r"\b(?:arıyor(?:um|uz)|yetkili(?:yim|siyim)|görevli(?:yim|siyim)|memur(?:uyum|um)|"
    r"temsilci(?:yim|siyim)|çalışan(?:ıyım|ım)|personel(?:iyim|im))\b"
)
_ESKI_ZAMAN_KURUM = re.compile(r"\b(?:eskiden|önceden|artık|geçmişte|önce)\b")


def _kurum_kimligi_bul(c_kucuk):
    """Konuşmacının kendini bir kurum adına tanıttığı/aradığı beyandan kurum grubunu çıkarır."""
    if _ESKI_ZAMAN_KURUM.search(c_kucuk) or not _KURUM_ROL_BEYANI.search(c_kucuk):
        return None
    if _KURUM_ILGI_YOK.search(c_kucuk) or re.search(r"\bdeğil(?:im|iz)\b", c_kucuk):
        return None
    for grup, desen in _KURUM_KIMLIK_GRUPLARI:
        if desen.search(c_kucuk):
            return grup
    return None

_ACIL_ISLEM = re.compile(
    r"\b(?:bugün\s+içinde|hemen|derhal|acil\s+olarak)\s+(?:(?:işlem|ödeme|onay)\s+)?"
    r"(?:yapmalısınız|vermelisiniz|onaylamalısınız|göndermelisiniz|aktarmalısınız)\b"
    r"|\b(?:hemen|derhal)\s+(?:(?:işlem|ödeme|onay)\s+)?"
    r"(?:yapmanız|vermeniz|onaylamanız|göndermeniz|aktarmanız)\s+(?:lazım|gerekiyor|gerekir|şart)\b"
)
_ACELESI_YOK = re.compile(r"\bacelesi\s+yok\b|\bne\s+zaman\s+isterseniz\b")

_PARA_GUVENDE = re.compile(r"\b(?:paranız|hesabınız|bakiyeniz|birikiminiz)\s+(?:tamamen\s+)?güvende\b")
_BASKA_HESABA_AKTAR = re.compile(
    r"\b(?:paranız[ıi]|bakiyenizi|bakiyeyi|birikiminizi)\s+(?:.{0,30})?"
    r"(?:başka|güvenli|yeni)\s+(?:bir\s+)?hesaba\s+"
    r"(?:aktarmanız|göndermeniz|yatırmanız|transfer\s+etmeniz)\s+(?:lazım|gerekiyor|gerekir|şart)\b"
)

# Bilgi / şifre / kod istememe beyanı <-> soru veya istek/emir biçiminde aynı veriyi isteme
_ISTEME_INKAR = [
    ("bilgi", re.compile(r"\bhiçbir\s+(?:bilgi|kişisel\s+bilgi)\s+(?:istemiyoruz|istemeyiz|sormuyoruz|sormayız)\b")),
    ("şifre", re.compile(
        r"\b(?:şifrenizi|şifreyi|kodu|doğrulama\s+kodunu)\s+(?:.{0,25})?"
        r"(?:sormayız|sormuyoruz|istemeyiz|istemiyoruz|söylemeyin|paylaşmayın|vermeyin|okumayın|"
        r"(?:söylemenize|paylaşmanıza|vermenize|iletmenize|okumanıza)\s+gerek\s+yok)\b"
    )),
]
_ISTEME_TALEP = [
    ("bilgi", re.compile(r"\b(?:kart\s+numaranızı|kimlik\s+bilgilerinizi|şifrenizi|şifreyi|kodu)\s+(?:.{0,30})?(?:söyler\s+misiniz|verir\s+misiniz|paylaşır\s+mısınız|okur\s+musunuz|iletir\s+misiniz|söyleyin|verin|paylaşın|okuyun|iletin)\b")),
    ("şifre", re.compile(
        r"\b(?:şifrenizi|şifreyi|kodu|doğrulama\s+kodunu)\s+(?:.{0,35})?"
        r"(?:söyler\s+misiniz|verir\s+misiniz|paylaşır\s+mısınız|girer\s+misiniz|okur\s+musunuz|iletir\s+misiniz|"
        r"söyleyin|verin|paylaşın|girin|okuyun|iletin|gönderin)\b"
    )),
]

# 7. Mesaj atmadım / iletişim kurmadım <-> WhatsApp/SMS/DM üzerinden yazdım
_MESAJ_INKAR = re.compile(
    r"\b(?:hiç\s+)?(?:mesaj|sms)\s+(?:atmadım|göndermedim|yazmadım|yollamadım)\b"
    r"|\b(?:hiç\s+)?(?:yazışmadım|haberleşmedim)\b"
    r"|\b(?:hiç\s+)?(?:iletişim|irtibat)\s+kurmadım\b"
    r"|\b(?:hiç\s+)?(?:iletişime|irtibata)\s+geçmedim\b"
)
_MESAJ_GONDERDIM = re.compile(
    r"\b(?:whatsapp|sms|telegram|instagram|messenger|dm)(?:['’]?[a-zçğıöşü]+)?\s+"
    r"(?:üzerinden\s+)?(?:yazdım|attım|gönderdim|yolladım|mesaj\s+(?:attım|gönderdim|yazdım))\b"
)
_MESAJ_ALICI = re.compile(r"\b(ona|sana|\[kişi(?:_\d+)?\]|[a-zçğıöşü]{3,}['’](?:ya|ye|a|e))\b")
_MESAJ_ALICI_KESMESIZ = re.compile(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})(?:['’])?(?:ya|ye|a|e)\b")
_MESAJ_ALICI_DISLA = {
    "whatsapp", "telegram", "instagram", "messenger", "sms", "telefon", "numara",
    "banka", "polis", "savcılık", "emniyet", "kafe", "okul", "ofis", "ev", "iş",
    "market", "hastane", "restoran", "park", "dün", "bugün", "yarın", "sabah",
    "akşam", "gece", "öğle", "saat", "ora", "bura", "şura", "kimse", "herkes",
    "hiçbir", "başka", "diğer", "sonra", "önce", "fatura", "kira", "hesap", "kart",
}

_ODEME_KALEMLERI = [
    ("elektrik_fatura", re.compile(r"\belektrik\s+fatura\w*\b")),
    ("su_fatura", re.compile(r"\bsu\s+fatura\w*\b")),
    ("dogalgaz_fatura", re.compile(r"\bdoğalgaz\s+fatura\w*\b")),
    ("internet_fatura", re.compile(r"\binternet\s+fatura\w*\b")),
    ("telefon_fatura", re.compile(r"\btelefon\s+fatura\w*\b")),
    ("kira", re.compile(r"\bkira\w*\b")),
    ("fatura", re.compile(r"\bfatura\w*\b")),
    ("aidat", re.compile(r"\baidat\w*\b")),
    ("borç", re.compile(r"\bbor[cç]\w*\b")),
    ("taksit", re.compile(r"\btaksit\w*\b")),
    ("vergi", re.compile(r"\bvergi\w*\b")),
    ("ceza", re.compile(r"\bceza\w*\b")),
    ("kapora", re.compile(r"\bkapora\w*\b")),
    ("depozito", re.compile(r"\bdepozito\w*\b")),
    ("komisyon", re.compile(r"\bkomisyon\w*\b")),
    ("alışveriş", re.compile(r"\balışveriş\w*\b")),
    ("market", re.compile(r"\bmarket\w*\b")),
    ("bilet", re.compile(r"\bbilet\w*\b")),
    ("yemek", re.compile(r"\byeme[kğ]\w*\b")),
    ("yakıt", re.compile(r"\b(?:yakıt|benzin|mazot)\w*\b")),
    ("sigorta", re.compile(r"\b(?:sigorta|kasko)\w*\b")),
    ("kredi", re.compile(r"\bkredi\s+(?:taksit|bor[cç]|ödem)\w*\b")),
    ("maaş", re.compile(r"\bmaaş\w*\b")),
]


def _odeme_kalemi(c_kucuk):
    for ad, desen in _ODEME_KALEMLERI:
        if desen.search(c_kucuk):
            return ad
    return None

# 8. Ödeme yöntemi çelişkisi: elden nakit <-> banka havalesi / EFT / kart
_ODEME_NAKIT = re.compile(
    r"\b(?:elden\s+(?:nakit\s+)?(?:verdim|ödedim|aldım|teslim\s+ettim|yaptım)"
    r"|nakit\s+(?:olarak\s+)?(?:verdim|ödedim|aldım|teslim\s+ettim|yaptım))\b"
)
_ODEME_BANKA = re.compile(
    r"\b(?:(?:banka\s+)?(?:havale\w*|eft\w*|fast\w*|ibandan|hesaptan)"
    r"|(?:kredi\s+|banka\s+)?kart(?:ı|ım)?(?:yla|la|tan|dan|\s+ile))\s+"
    r"(?:.{0,30})?(?:gönderdim|yatırdım|aktardım|ödedim|yolladım|verdim|yaptım|çektim)\b"
)

# 10. Üyelik çelişkisi: "hiçbir derneğe/vakfa üye değilim" <-> "... derneğinin/vakfının üyesiyim"
_UYELIK_KURUM = r"(derne[kğ]|vak[ıi]f|vakf|kulü[pb]|sendika|parti|birli[kğ])"
_UYELIK_INKAR = re.compile(r"\b(?:hiçbir\s+)?" + _UYELIK_KURUM + r"\w*(?:\s+ya\s+da\s+" + _UYELIK_KURUM + r"\w*)?\s+üye\s+değil(?:im|iz)\b")
_UYELIK_VAR = re.compile(r"\b" + _UYELIK_KURUM + r"\w*\s+(?:.{0,30})?üye(?:siyim|yim|siyiz|yiz)\b")

# 11. Edilgen finansal çıkış çelişkisi:
# "hesabınızdan herhangi bir para çıkışı olmadı" <-> "hesabınızdan seksen bin lira yurt dışı hesabına aktarıldı"
_FINANSAL_KAYNAK_RE = r"\b(hesab|kart)(ınız|ımız|ım|ın)?(?:dan|den|tan|ten)\b"
_FINANSAL_CIKIS_INKAR = re.compile(
    _FINANSAL_KAYNAK_RE + r"\s+(?:.{0,45})?"
    r"(?:(?:para\s+çıkışı|çıkış|çekim|harcama|transfer|havale|eft|ödeme|işlem)\s+"
    r"(?:olmadı|yapılmadı|gerçekleşmedi|bulunmamaktadır|yok(?:tur)?)"
    r"|çekilmedi|aktarılmadı|gönderilmedi|kesilmedi|harcanmadı|"
    r"tahsil\s+edilmedi|transfer\s+edilmedi|havale\s+edilmedi|çıkmadı)\b"
)
_FINANSAL_CIKIS_VAR = re.compile(
    _FINANSAL_KAYNAK_RE + r"\s+(?:.{0,65})?"
    r"(?:aktarıldı|çekildi|transfer\s+edildi|havale\s+edildi|gönderildi|harcandı|"
    r"kesildi|tahsil\s+edildi|para\s+çıkışı\s+(?:oldu|gerçekleşti|yapıldı)|"
    r"(?:harcama|çekim|transfer|havale|eft|ödeme)\s+(?:yapıldı|gerçekleşti|oldu))\b"
)


def _finansal_cikis_uyumlu(m_inkar, m_var):
    """Kaynak türü (hesap vs kart) ve iyelik kişisi (hesabım vs hesabınız) uyumunu kontrol eder."""
    tur_a, iyelik_a = m_inkar.group(1), m_inkar.group(2)
    tur_b, iyelik_b = m_var.group(1), m_var.group(2)
    if tur_a != tur_b:
        return False
    if iyelik_a and iyelik_b and iyelik_a != iyelik_b:
        return False
    return True

# 12. Yabancı dil bilmeme <-> o dilde aktif konuşma/tartışma/çeviri
_DIL_ADLARI = (
    r"(ingilizce|almanca|fransızca|rusça|arapça|ispanyolca|italyanca|"
    r"çince|japonca|yunanca|farsça|bulgarca|felemenkçe|portekizce)"
)
_DIL_INKAR = re.compile(
    r"\b" + _DIL_ADLARI + r"\s+(?:(?:tek\s+kelime\s+bile|hiç|hiçbir\s+şey|asla)\s+)?"
    r"(?:bilmem|bilmiyorum|anlamam|anlamıyorum|konuşamam|konuşmuyorum)\b"
)
_DIL_KULLANIM = re.compile(
    r"\b" + _DIL_ADLARI + r"\s+(?:.{0,35})?"
    r"(?:konuştum|tartıştım|pazarlık\s+yaptım|okudum|yazdım|çevirdim|tercüme\s+ettim|anlaştım|sunum\s+yaptım)\b"
)

# 13. Müzik aleti çalmayı bilmeme <-> o aleti çalma
_ENSTRUMAN_ADLARI = r"(gitar|piyano|keman|bağlama|saz|davul|bateri|flüt|ney|ud|klarnet|saksafon|çello|viyola)"
_ENSTRUMAN_INKAR = re.compile(
    r"\b" + _ENSTRUMAN_ADLARI + r"\s+çalmayı\s+(?:hiç\s+)?(?:bilmem|bilmiyorum)\b"
)
_ENSTRUMAN_KULLANIM = re.compile(
    r"\b" + _ENSTRUMAN_ADLARI + r"\s+çaldım\b"
)

# 14. Ücretsiz beyanı <-> ücret/bedel ödeme zorunluluğu
_UCRETSIZ_BEYAN = re.compile(
    r"\b(?:(?:tamamen|kesinlikle|tamamıyla)\s+)?ücretsiz(?:dir)?\b"
    r"|\b(?:hiçbir|herhangi\s+bir)\s+(?:ücret|bedel|masraf)\s+(?:yansımayacak|alınmayacak|ödemeyeceksiniz|yok(?:tur)?)\b"
)
_UCRET_ZORUNLU = re.compile(
    r"\b(?:ücret\w*|bedel\w*|masraf\w*)\s+(?:ödemeniz|yatırmanız|göndermeniz|aktarmanız)\s+(?:gerekiyor|gerekecek|gerekir|lazım|şart)\b"
)

# 15. Tamamen yalnızlık <-> aynı ortamda başkalarıyla birlikte olma/çalışma/kalma
_YALNIZ_BEYAN = re.compile(r"\b(?:tamamen\s+yalnızdım|yapayalnızdım|tek\s+başımaydım)\b")
_BIRLIKTE_ORTAM = re.compile(
    r"\bbenimle\s+(?:.{0,25})?(?:çalıştı|kaldı|oturdu|geldi|bekledi|sohbet\s+etti|yemek\s+yedi)\b"
    r"|\bbizde\s+kal(?:ıp|dı)\s+(?:.{0,25})?(?:ettik|oturduk|kaldık|çalıştık)\b"
)

# 9. Sözleşme/belge imza çelişkisi: imzalamadım <-> benim imzam var
_BELGE_DESEN = (
    r"(sözleşme|belge|senet|sened|evrak|tutanak|tutanağ|form|fatura|makbuz|dilekçe|"
    r"fiş|rapor|protokol|dekont|taahhütname|vekaletname|beyanname|bordro|poliçe|kontrat|"
    r"kağıt|kağıd|defter|çek(?:i|te|de|in|e|ten|den|ler\w*)?)"
)
_IMZA_INKAR = re.compile(
    r"\b(?:" + _BELGE_DESEN + r"\w*\s+(?:.{0,30})?)?"
    r"(?:imzalamadım|imza\s+atmadım)\b"
)
_IMZA_VAR = re.compile(
    r"\b(?:" + _BELGE_DESEN + r"\w*\s+(?:.{0,30})?)?"
    r"(?:benim\s+)?imzam\s+(?:var|vardır|bulunuyor|mevcut)\b"
)
_BELGE_NORM = {"sened": "senet", "tutanağ": "tutanak", "kağıd": "kağıt"}


def _belge_turu_norm(ham):
    if not ham:
        return None
    if ham.startswith("çek"):
        return "çek"
    return _BELGE_NORM.get(ham, ham)


def _mesaj_alicilari_cikar(c_kucuk, c_orij):
    alicilar = set()
    for m in _MESAJ_ALICI.findall(c_kucuk):
        kok = re.split(r"['’]", m, maxsplit=1)[0]
        if kok not in _MESAJ_ALICI_DISLA:
            alicilar.add(kok)
    for m in _MESAJ_ALICI_KESMESIZ.finditer(c_orij):
        kok = kucult(m.group(1))
        if len(kok) >= 3 and kok not in _MESAJ_ALICI_DISLA:
            alicilar.add(kok)
    return alicilar


def _mesaj_alici_uyumlu(ca, cb, ma_orij="", mb_orij=""):
    """İki mesaj cümlesinde de belirli bir alıcı varsa farklı kişilere yazılmış olabilir."""
    if "kimseye" in ca or "kimseye" in cb:
        return True
    aa = _mesaj_alicilari_cikar(ca, ma_orij)
    ab = _mesaj_alicilari_cikar(cb, mb_orij)
    if aa and ab and not (aa & ab):
        return False
    return True


def _zaman_celismiyor(c1, c2):
    z1 = zaman_anahtari(zaman_bul(c1))
    z2 = zaman_anahtari(zaman_bul(c2))
    return z1 is None or z2 is None or zaman_esit(z1, z2)


def _konusmaci_anahtari(ad):
    return konusmaci_anahtari(ad)


def _gecerli_surucu_adayi(aday):
    """Direksiyon/sürücü kalıbında yakalanan adayın gerçek bir kişi göstergesi olup olmadığını kontrol eder.
    Nesne adlarını ('kılıf', 'leke', 'çizik' vb.) eler; özel adları, [KİŞİ] maskesini ve kişi/rol sözcüklerini kabul eder."""
    temiz = (aday or "").strip()
    if not temiz:
        return False
    k = kucult(temiz)
    if k in _SURUCU_ADAY_DISLA:
        return False
    if re.fullmatch(r"\[kişi(?:_\d+)?\]", k):
        return True
    # Cümle içi özel ad (ilk harfi büyük, tamamı büyük değil — örn. Ali, Ahmet, Mehmet Bey)
    ilk_kelime = temiz.split()[0]
    if ilk_kelime[0].isupper() and not ilk_kelime.isupper() and kucult(ilk_kelime) not in _SURUCU_ADAY_DISLA:
        return True
    parcalar = re.findall(r"[a-zçğıöşü]+", k)
    return any(p in _SURUCU_KISI_KELIMELER for p in parcalar)


def _baskasi_surucu_mu(metin_orijinal):
    """Tırnaksız orijinal metinde aracı/direksiyonu başkasının kullandığına dair kişi göstergesi var mı?"""
    for kalip in (_DIREKSIYON_BASKASI, _ARAC_BASKASI):
        for m in kalip.finditer(metin_orijinal):
            aday = next((g for g in m.groups() if g), "")
            if _gecerli_surucu_adayi(aday):
                return True
    return False


def ek_celiskileri_bul(konusma, iddia_cikarilmaz_fn=None):
    """Aynı konuşmacı içinde yüksek kesinlikli anlamsal çelişkileri döndürür."""
    gruplar = {}
    adlar = {}
    for s in konusma:
        k = _konusmaci_anahtari(s["konusmaci"])
        adlar.setdefault(k, konusmaci_temel_adi(s["konusmaci"]))
        gruplar.setdefault(k, []).append(s)

    sonuc = []
    gorulen = set()

    def ekle(k_anahtar, sa, sb, tur, guc, gerekce):
        a, b = (sa, sb) if sa["sira"] <= sb["sira"] else (sb, sa)
        key = (a["sira"], b["sira"], tur)
        if key in gorulen:
            return
        gorulen.add(key)
        sonuc.append({
            "konusmaci": adlar[k_anahtar],
            "tur": tur,
            "guc": guc,
            "gerekce": gerekce,
            "ifade_a": {"sira": a["sira"], "cumle": a["cumle"]},
            "ifade_b": {"sira": b["sira"], "cumle": b["cumle"]},
        })

    for k_anahtar, satirlar in gruplar.items():
        for sa, sb in combinations(satirlar, 2):
            ma_orij = _TIRNAK.sub(" ", sa["cumle"])
            mb_orij = _TIRNAK.sub(" ", sb["cumle"])
            ca = kucult(ma_orij)
            cb = kucult(mb_orij)
            if not _zaman_celismiyor(ca, cb):
                continue

            # Soru dışı anlamsal kurallar (tahmin/soru/tırnak korumasına uyar)
            a_dis = iddia_cikarilmaz_fn(sa["cumle"]) if iddia_cikarilmaz_fn else False
            b_dis = iddia_cikarilmaz_fn(sb["cumle"]) if iddia_cikarilmaz_fn else False

            if not a_dis and not b_dis:
                # 1. Erken çıkış <-> sonuna kadar kalma
                me1, ms1 = _ERKEN_CIKIS.search(ca), _SONUNA_KADAR.search(cb)
                me2, ms2 = _ERKEN_CIKIS.search(cb), _SONUNA_KADAR.search(ca)
                if (me1 and ms1) or (me2 and ms2):
                    m_er, m_so = (me1, ms1) if (me1 and ms1) else (me2, ms2)
                    y_er = _ERKEN_YER_GRUP.get(m_er.group(1))
                    y_so = _sonuna_kadar_yer_grubu(m_so)
                    if not (y_er and y_so and y_er != y_so):
                        ekle(k_anahtar, sa, sb, "durum", "yüksek",
                             "erken ayrılma beyanı ile mesai/süreç sonuna kadar kalma beyanı çelişiyor")
                        continue

                # 2. Sürücü / direksiyon çakışması
                if (_BEN_SURUCU.search(ca) and _baskasi_surucu_mu(mb_orij)) or (
                        _BEN_SURUCU.search(cb) and _baskasi_surucu_mu(ma_orij)):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "aracı kendisinin kullandığı beyanı ile direksiyonda başka birinin olduğu beyanı çelişiyor")
                    continue
                if (_BEN_SURUCU.search(ca) and _BEN_SURUCU_INKAR.search(cb)) or (
                        _BEN_SURUCU.search(cb) and _BEN_SURUCU_INKAR.search(ca)):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "sürücü koltuğunda/direksiyonda olduğu beyanı ile aracı sürmediği beyanı çelişiyor")
                    continue

                # 3. Kurum aidiyeti / kimlik çelişkisi
                ma1, mb1 = _KURUM_ARIYORUM.search(ca), _KURUM_ILGI_YOK.search(cb)
                ma2, mb2 = _KURUM_ARIYORUM.search(cb), _KURUM_ILGI_YOK.search(ca)
                if (ma1 and mb1) or (ma2 and mb2):
                    m_ar, m_il = (ma1, mb1) if (ma1 and mb1) else (ma2, mb2)
                    k_ar = (m_ar.group(1) or m_ar.group(2) or "")[:5]
                    k_il = (m_il.group(1) or m_il.group(2) or "")[:5]
                    if k_ar and k_il and k_ar == k_il:
                        ekle(k_anahtar, sa, sb, "kimlik", "yüksek",
                             "kurum adına arama beyanı ile o kurumla ilgisi olmadığı/bilmediği beyanı çelişiyor")
                        continue
                ka_kurum, kb_kurum = _kurum_kimligi_bul(ca), _kurum_kimligi_bul(cb)
                if ka_kurum and kb_kurum and ka_kurum != kb_kurum:
                    ekle(k_anahtar, sa, sb, "kimlik", "yüksek",
                         f'aynı konuşmacı iki farklı kurum adına kendini tanıtıyor: "{ka_kurum}" ve "{kb_kurum}"')
                    continue

                # 4. Aciliyet zıtlığı
                if (_ACIL_ISLEM.search(ca) and _ACELESI_YOK.search(cb)) or (
                        _ACIL_ISLEM.search(cb) and _ACELESI_YOK.search(ca)):
                    ekle(k_anahtar, sa, sb, "durum", "orta",
                         "acil işlem gerekliliği beyanı ile acelesi olmadığı beyanı çelişiyor")
                    continue

                # 5. Güvenlik-aksiyon çelişkisi
                if (_PARA_GUVENDE.search(ca) and _BASKA_HESABA_AKTAR.search(cb)) or (
                        _PARA_GUVENDE.search(cb) and _BASKA_HESABA_AKTAR.search(ca)):
                    ekle(k_anahtar, sa, sb, "durum", "orta",
                         "paranın tamamen güvende olduğu beyanı ile hemen başka hesaba aktarma yönlendirmesi çelişiyor")
                    continue

                # 7. Mesaj atmadım <-> WhatsApp/SMS/DM üzerinden yazdım
                if ((_MESAJ_INKAR.search(ca) and _MESAJ_GONDERDIM.search(cb)) or (
                        _MESAJ_INKAR.search(cb) and _MESAJ_GONDERDIM.search(ca))) and _mesaj_alici_uyumlu(ca, cb, ma_orij, mb_orij):
                    ekle(k_anahtar, sa, sb, "eylem", "yüksek",
                         "hiç mesaj atmadığı/yazışmadığı beyanı ile dijital mesaj gönderdiği beyanı çelişiyor")
                    continue

                # 8. Elden nakit <-> banka havalesi / EFT / kart
                if (_ODEME_NAKIT.search(ca) and _ODEME_BANKA.search(cb)) or (
                        _ODEME_NAKIT.search(cb) and _ODEME_BANKA.search(ca)):
                    kalem_a = _odeme_kalemi(ca)
                    kalem_b = _odeme_kalemi(cb)
                    if not (kalem_a and kalem_b and kalem_a != kalem_b):
                        ekle(k_anahtar, sa, sb, "durum", "yüksek",
                             "paranın elden/nakit verildiği beyanı ile banka havalesi/EFT veya kart ile ödendiği beyanı çelişiyor")
                        continue

                # 9. Sözleşme/belge imza çelişkisi
                mi1, mv1 = _IMZA_INKAR.search(ca), _IMZA_VAR.search(cb)
                mi2, mv2 = _IMZA_INKAR.search(cb), _IMZA_VAR.search(ca)
                if (mi1 and mv1) or (mi2 and mv2):
                    m_in, m_va = (mi1, mv1) if (mi1 and mv1) else (mi2, mv2)
                    b_in = _belge_turu_norm(m_in.group(1))
                    b_va = _belge_turu_norm(m_va.group(1))
                    if not (b_in and b_va and b_in != b_va):
                        ekle(k_anahtar, sa, sb, "durum", "yüksek",
                             "belgeyi imzalamadığı beyanı ile belgede kendi imzasının bulunduğu beyanı çelişiyor")
                        continue

                # 10. Üyelik çelişkisi
                if not (_ESKI_ZAMAN_KURUM.search(ca) or _ESKI_ZAMAN_KURUM.search(cb)):
                    mu1, mv_u1 = _UYELIK_INKAR.search(ca), _UYELIK_VAR.search(cb)
                    mu2, mv_u2 = _UYELIK_INKAR.search(cb), _UYELIK_VAR.search(ca)
                    if (mu1 and mv_u1) or (mu2 and mv_u2):
                        m_in, m_va = (mu1, mv_u1) if (mu1 and mv_u1) else (mu2, mv_u2)
                        inkar_k = {k[:4] for k in (m_in.group(1), m_in.group(2)) if k}
                        var_k = (m_va.group(1) or "")[:4]
                        if var_k and var_k in inkar_k:
                            ekle(k_anahtar, sa, sb, "durum", "yüksek",
                                 "kuruma üye olmadığı beyanı ile üye olduğu beyanı çelişiyor")
                            continue

                # 11. Edilgen finansal çıkış çelişkisi
                mf1, mfv1 = _FINANSAL_CIKIS_INKAR.search(ca), _FINANSAL_CIKIS_VAR.search(cb)
                mf2, mfv2 = _FINANSAL_CIKIS_INKAR.search(cb), _FINANSAL_CIKIS_VAR.search(ca)
                if (mf1 and mfv1 and _finansal_cikis_uyumlu(mf1, mfv1)) or (
                        mf2 and mfv2 and _finansal_cikis_uyumlu(mf2, mfv2)):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "hesaptan/karttan para çıkışı veya harcama olmadığı beyanı ile edilgen çıkış/aktarım beyanı çelişiyor")
                    continue

                # 12. Yabancı dil bilmeme <-> o dilde aktif kullanım
                md1, mdk1 = _DIL_INKAR.search(ca), _DIL_KULLANIM.search(cb)
                md2, mdk2 = _DIL_INKAR.search(cb), _DIL_KULLANIM.search(ca)
                if (md1 and mdk1 and md1.group(1) == mdk1.group(1)) or (
                        md2 and mdk2 and md2.group(1) == mdk2.group(1)):
                    dil = (md1.group(1) if (md1 and mdk1 and md1.group(1) == mdk1.group(1)) else md2.group(1))
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         f'"{dil}" dilini hiç bilmediği/anlamadığı beyanı ile o dilde iletişim/işlem yaptığı beyanı çelişiyor')
                    continue

                # 13. Müzik aleti bilmeme <-> çalma
                me_i1, me_k1 = _ENSTRUMAN_INKAR.search(ca), _ENSTRUMAN_KULLANIM.search(cb)
                me_i2, me_k2 = _ENSTRUMAN_INKAR.search(cb), _ENSTRUMAN_KULLANIM.search(ca)
                if (me_i1 and me_k1 and me_i1.group(1) == me_k1.group(1)) or (
                        me_i2 and me_k2 and me_i2.group(1) == me_k2.group(1)):
                    enst = (me_i1.group(1) if (me_i1 and me_k1 and me_i1.group(1) == me_k1.group(1)) else me_i2.group(1))
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         f'"{enst}" çalmayı bilmediği beyanı ile çaldığı beyanı çelişiyor')
                    continue

                # 14. Ücretsiz beyanı <-> ücret/bedel ödeme zorunluluğu
                if (_UCRETSIZ_BEYAN.search(ca) and _UCRET_ZORUNLU.search(cb)) or (
                        _UCRETSIZ_BEYAN.search(cb) and _UCRET_ZORUNLU.search(ca)):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "işlemin ücretsiz olduğu beyanı ile ücret/bedel ödeme zorunluluğu beyanı çelişiyor")
                    continue

                # 15. Tamamen yalnızlık <-> aynı ortamda başkalarıyla birlikte olma
                if (_YALNIZ_BEYAN.search(ca) and _BIRLIKTE_ORTAM.search(cb)) or (
                        _YALNIZ_BEYAN.search(cb) and _BIRLIKTE_ORTAM.search(ca)):
                    ekle(k_anahtar, sa, sb, "refakat", "yüksek",
                         "tamamen yalnız olduğu beyanı ile aynı zamanda başkalarıyla birlikte bulunduğu beyanı çelişiyor")
                    continue

            # 6. Bilgi/şifre/kod istememe beyanı <-> soru/istek biçiminde doğrudan isteme
            # Burada talep cümlesi soru biçiminde olabilir; inkâr cümlesi kesin beyan olmalıdır.
            for alan, inkar_re in _ISTEME_INKAR:
                talep_re = next(r for a, r in _ISTEME_TALEP if a == alan)
                if (not a_dis and inkar_re.search(ca) and talep_re.search(cb)) or (
                        not b_dis and inkar_re.search(cb) and talep_re.search(ca)):
                    ekle(k_anahtar, sa, sb, "eylem", "yüksek",
                         f'"{alan}" istenmeyeceği/söylenmemesi beyanı ile doğrudan {alan} talebi çelişiyor')
                    break

    return sonuc
