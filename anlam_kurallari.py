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
        r"\b(?:(?:hiçbir|herhangi\s+bir)\s+)?(?:şifrenizi|şifreyi|şifre|kodu|kod|doğrulama\s+kodunu)\s+(?:.{0,25})?"
        r"(?:sormayız|sormuyoruz|istemeyiz|istemiyoruz|söylemeyin|paylaşmayın|vermeyin|okumayın|"
        r"(?:söylemenize|paylaşmanıza|vermenize|iletmenize|okumanıza)\s+gerek\s+yok)\b"
    )),
]
_ISTEME_TALEP = [
    ("bilgi", re.compile(r"\b(?:kart\s+numaranızı|kimlik\s+bilgilerinizi|şifrenizi|şifreyi|kodu)\s+(?:.{0,30})?(?:söyler\s+misiniz|verir\s+misiniz|paylaşır\s+mısınız|okur\s+musunuz|iletir\s+misiniz|söyleyin|verin|paylaşın|okuyun|iletin)\b")),
    ("şifre", re.compile(
        r"\b(?:şifrenizi|şifreyi|kodu|doğrulama\s+kodunu)\s+(?:.{0,35})?"
        r"(?:söyler\s+misiniz|verir\s+misiniz|paylaşır\s+mısınız|girer\s+misiniz|okur\s+musunuz|iletir\s+misiniz|"
        r"söyleyin|verin|paylaşın|girin|okuyun|iletin|gönderin|"
        r"(?:tuşlamanız|girmeniz|vermeniz|söylemeniz|paylaşmanız)\s+(?:gerekiyor|gerekecek|gerekir|lazım|şart))\b"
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
_YALNIZ_BEYAN = re.compile(
    r"\b(?:tamamen\s+yalnızdım|yapayalnızdım|tek\s+başımaydım|"
    r"(?:tamamen\s+)?yalnız\s+geçirdim|"
    r"(?:içeride|evde|odada)\s+kimse\s+yoktu)\b"
)
_BIRLIKTE_ORTAM = re.compile(
    r"\bbenimle\s+(?:.{0,25})?(?:çalıştı|kaldı|oturdu|geldi|bekledi|sohbet\s+etti|yemek\s+yedi)\b"
    r"|\bbizde\s+kal(?:ıp|dı)\s+(?:.{0,25})?(?:ettik|oturduk|kaldık|çalıştık)\b"
    r"|\b(?:kuzenim|kardeşim|abim|ağabeyim|ablam|arkadaşım|arkadaşlarım|annem|babam|eşim|komşum)(?:la|le)\s+"
    r"(?:.{0,30})?(?:sohbet\s+ed\w*|konuş\w*|otur\w*|gittik|gittim|yedik|izledik|kaldık)\b"
    r"|\b(?:arkadaşlarım|misafirler|misafir|kardeşim|kuzenim|abim|ablam|eşim)\s+"
    r"(?:.{0,25})?(?:yemeğe\s+geldi|evdeydi|salonda\s+\w+\s+izliyordu|televizyon\s+izliyordu|oturuyordu)\b"
)

# 17. Kaçırdım <-> Yetiştim (aynı araç/etkinlik)
_ARAC_ETKINLIK = r"(otobüs|uçak|uçağ|tren|vapur|feribot|metro|toplantı|ders|sınav)"
_KACIR_RE = re.compile(r"\b" + _ARAC_ETKINLIK + r"\w*\s+(?:son\s+anda\s+)?kaçırdım\b")
_YETIS_RE = re.compile(r"\b" + _ARAC_ETKINLIK + r"\w*\s+(?:son\s+anda\s+)?yetiş(?:tim|ip)\b")

# 18. Hiç yemedim / öğün atladım <-> Yedim / karnımı doyurdum
_YEMEDIM_RE = re.compile(
    r"\b(?:ağzıma\s+(?:tek\s+)?lokma\s+koymadım|hiçbir\s+şey\s+yemedim|"
    r"(?:sabah|öğle|öğlen|akşam)?\s*yemeğ(?:ini|imi)\s+atladım)\b"
)
_YEDIM_RE = re.compile(
    r"\b(?:karnımı\s+doyurdum|sofraya\s+oturup\s+\w+\s+doyurdum|"
    r"(?:tabak|porsiyon|kase)\s+\w+\s+yedim)\b"
)

# 19. Sefer/araç iptal edildi <-> araca bindim
_ULASIM_RE = r"(vapur|uçak|uçağ|tren|otobüs|feribot|metro)"
_IPTAL_RE = re.compile(r"\b" + _ULASIM_RE + r"\w*\s+(?:seferi\s+)?iptal\s+edildi\b")
_BIN_RE = re.compile(r"\b" + _ULASIM_RE + r"\w*\s+(?:binip|bindim)\b")

# 20. Mesaj okudum/cevap verdim <-> açılmamış/okunmamış duruyor
_MESAJ_OKUDUM_RE = re.compile(r"\bmesaj\w*\s+okuy(?:up|arak)\s+(?:.{0,20})?(?:cevap|yanıt)\s+verdim\b")
_MESAJ_ACILMAMIS_RE = re.compile(r"\bmesaj\w*\s+(?:.{0,30})?(?:açılmamış|okunmamış)\s+(?:duruyor|bekliyor)\b")

# 16. Aynı anda mekândan ayrılma <-> hâlâ o mekânda olma / dışarı adım atmama
_MEKAN_AYRILMA = re.compile(
    r"\b(ev|iş|ofis|okul|hastane|dükkan|mağaza)(?:den|dan|ten|tan)\s+(?:çıktım|ayrıldım)\b"
)
_MEKAN_HALA_ICERIDE = re.compile(
    r"\b(?:hâlâ|hala)\s+(ev|iş|ofis|okul|hastane|dükkan|mağaza)(?:de|da|te|ta)yd(?:im|ım)\b"
    r"|\b(?:kapının\s+önüne\s+(?:bile\s+)?)?(?:dışarı(?:ya)?\s+)?adım(?:ımı)?\s+(?:bile\s+)?atma(?:dım|mıştım)\b"
)
_SAAT_SOZCUK_RE = re.compile(
    r"\b(bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|onbir|oniki|\d{1,2}(?:[:.]\d{2})?)"
    r"(?:['’]?(?:de|da|te|ta|den|dan|ten|tan))?\b"
)


def _saat_sozcukleri_cakisir_mi(ca, cb):
    """Her iki cümlede de saat belirten sayı/sözcük varsa ve kesişmiyorsa False döndürür."""
    sa = {m.group(1) for m in _SAAT_SOZCUK_RE.finditer(ca)}
    sb = {m.group(1) for m in _SAAT_SOZCUK_RE.finditer(cb)}
    if sa and sb and sa.isdisjoint(sb):
        return False
    return True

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


def _satir_ozet_cikar(s, iddia_cikarilmaz_fn=None):
    """Her satır için tüm kural tetikleyicilerini ve zaman bilgisini tek geçişte (O(N)) çıkarır."""
    m_orij = _TIRNAK.sub(" ", s["cumle"])
    c = kucult(m_orij)
    dis = iddia_cikarilmaz_fn(s["cumle"]) if iddia_cikarilmaz_fn else False

    isteme_inkar = {alan for alan, r in _ISTEME_INKAR if (not dis and r.search(c))}
    isteme_talep = {alan for alan, r in _ISTEME_TALEP if r.search(c)}

    if dis:
        if not isteme_talep:
            return None
        return {
            "s": s, "orij": m_orij, "c": c, "dis": True,
            "z": zaman_anahtari(zaman_bul(c)),
            "isteme_inkar": isteme_inkar, "isteme_talep": isteme_talep,
        }

    erken = _ERKEN_CIKIS.search(c)
    sonuna = _SONUNA_KADAR.search(c)
    ben_surucu = bool(_BEN_SURUCU.search(c))
    ben_surucu_inkar = bool(_BEN_SURUCU_INKAR.search(c))
    baskasi_surucu = _baskasi_surucu_mu(m_orij)
    kurum_ar = _KURUM_ARIYORUM.search(c)
    kurum_il = _KURUM_ILGI_YOK.search(c)
    kurum_kim = _kurum_kimligi_bul(c)
    acil = bool(_ACIL_ISLEM.search(c))
    acelesi_yok = bool(_ACELESI_YOK.search(c))
    para_guv = bool(_PARA_GUVENDE.search(c))
    baska_hesap = bool(_BASKA_HESABA_AKTAR.search(c))
    mesaj_ink = bool(_MESAJ_INKAR.search(c))
    mesaj_gon = bool(_MESAJ_GONDERDIM.search(c))
    odeme_nakit = bool(_ODEME_NAKIT.search(c))
    odeme_banka = bool(_ODEME_BANKA.search(c))
    imza_ink = _IMZA_INKAR.search(c)
    imza_var = _IMZA_VAR.search(c)
    eski_zaman = bool(_ESKI_ZAMAN_KURUM.search(c))
    uyelik_ink = None if eski_zaman else _UYELIK_INKAR.search(c)
    uyelik_var = None if eski_zaman else _UYELIK_VAR.search(c)
    fin_ink = _FINANSAL_CIKIS_INKAR.search(c)
    fin_var = _FINANSAL_CIKIS_VAR.search(c)
    dil_ink = _DIL_INKAR.search(c)
    dil_kul = _DIL_KULLANIM.search(c)
    enst_ink = _ENSTRUMAN_INKAR.search(c)
    enst_kul = _ENSTRUMAN_KULLANIM.search(c)
    ucretsiz = bool(_UCRETSIZ_BEYAN.search(c))
    ucret_zor = bool(_UCRET_ZORUNLU.search(c))
    yalniz = bool(_YALNIZ_BEYAN.search(c))
    birlikte = bool(_BIRLIKTE_ORTAM.search(c))
    mekan_ayril = _MEKAN_AYRILMA.search(c)
    mekan_hala = _MEKAN_HALA_ICERIDE.search(c)
    kacir = _KACIR_RE.search(c)
    yetis = _YETIS_RE.search(c)
    yemedim = bool(_YEMEDIM_RE.search(c))
    yedim = bool(_YEDIM_RE.search(c))
    iptal = _IPTAL_RE.search(c)
    bindim = _BIN_RE.search(c)
    mesaj_okudum = bool(_MESAJ_OKUDUM_RE.search(c))
    mesaj_acilmamis = bool(_MESAJ_ACILMAMIS_RE.search(c))

    herhangi = any((
        erken, sonuna, ben_surucu, ben_surucu_inkar, baskasi_surucu,
        kurum_ar, kurum_il, kurum_kim, acil, acelesi_yok,
        para_guv, baska_hesap, mesaj_ink, mesaj_gon, odeme_nakit, odeme_banka,
        imza_ink, imza_var, uyelik_ink, uyelik_var, fin_ink, fin_var,
        dil_ink, dil_kul, enst_ink, enst_kul, ucretsiz, ucret_zor,
        yalniz, birlikte, mekan_ayril, mekan_hala, isteme_inkar, isteme_talep,
        kacir, yetis, yemedim, yedim, iptal, bindim, mesaj_okudum, mesaj_acilmamis,
    ))
    if not herhangi:
        return None

    return {
        "s": s, "orij": m_orij, "c": c, "dis": False,
        "z": zaman_anahtari(zaman_bul(c)),
        "erken": erken, "sonuna": sonuna,
        "ben_surucu": ben_surucu, "ben_surucu_inkar": ben_surucu_inkar, "baskasi_surucu": baskasi_surucu,
        "kurum_ar": kurum_ar, "kurum_il": kurum_il, "kurum_kim": kurum_kim,
        "acil": acil, "acelesi_yok": acelesi_yok,
        "para_guv": para_guv, "baska_hesap": baska_hesap,
        "mesaj_ink": mesaj_ink, "mesaj_gon": mesaj_gon,
        "odeme_nakit": odeme_nakit, "odeme_banka": odeme_banka,
        "odeme_kalem": _odeme_kalemi(c) if (odeme_nakit or odeme_banka) else None,
        "imza_ink": imza_ink, "imza_var": imza_var,
        "eski_zaman": eski_zaman, "uyelik_ink": uyelik_ink, "uyelik_var": uyelik_var,
        "fin_ink": fin_ink, "fin_var": fin_var,
        "dil_ink": dil_ink, "dil_kul": dil_kul,
        "enst_ink": enst_ink, "enst_kul": enst_kul,
        "ucretsiz": ucretsiz, "ucret_zor": ucret_zor,
        "yalniz": yalniz, "birlikte": birlikte,
        "mekan_ayril": mekan_ayril, "mekan_hala": mekan_hala,
        "kacir": kacir, "yetis": yetis,
        "yemedim": yemedim, "yedim": yedim,
        "iptal": iptal, "bindim": bindim,
        "mesaj_okudum": mesaj_okudum, "mesaj_acilmamis": mesaj_acilmamis,
        "isteme_inkar": isteme_inkar, "isteme_talep": isteme_talep,
    }


def ek_celiskileri_bul(konusma, iddia_cikarilmaz_fn=None):
    """Aynı konuşmacı içinde yüksek kesinlikli anlamsal çelişkileri döndürür (O(N) ön-çıkarımlı)."""
    gruplar = {}
    adlar = {}
    for s in konusma:
        ozet = _satir_ozet_cikar(s, iddia_cikarilmaz_fn=iddia_cikarilmaz_fn)
        if ozet is None:
            continue
        k = _konusmaci_anahtari(s["konusmaci"])
        adlar.setdefault(k, konusmaci_temel_adi(s["konusmaci"]))
        gruplar.setdefault(k, []).append(ozet)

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

    for k_anahtar, ozetler in gruplar.items():
        for oa, ob in combinations(ozetler, 2):
            za, zb = oa["z"], ob["z"]
            if za is not None and zb is not None and not zaman_esit(za, zb):
                continue

            sa, sb = oa["s"], ob["s"]

            if not oa["dis"] and not ob["dis"]:
                # 1. Erken çıkış <-> sonuna kadar kalma
                me1, ms1 = oa["erken"], ob["sonuna"]
                me2, ms2 = ob["erken"], oa["sonuna"]
                if (me1 and ms1) or (me2 and ms2):
                    m_er, m_so = (me1, ms1) if (me1 and ms1) else (me2, ms2)
                    y_er = _ERKEN_YER_GRUP.get(m_er.group(1))
                    y_so = _sonuna_kadar_yer_grubu(m_so)
                    if not (y_er and y_so and y_er != y_so):
                        ekle(k_anahtar, sa, sb, "durum", "yüksek",
                             "erken ayrılma beyanı ile mesai/süreç sonuna kadar kalma beyanı çelişiyor")
                        continue

                # 2. Sürücü / direksiyon çakışması
                if (oa["ben_surucu"] and ob["baskasi_surucu"]) or (ob["ben_surucu"] and oa["baskasi_surucu"]):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "aracı kendisinin kullandığı beyanı ile direksiyonda başka birinin olduğu beyanı çelişiyor")
                    continue
                if (oa["ben_surucu"] and ob["ben_surucu_inkar"]) or (ob["ben_surucu"] and oa["ben_surucu_inkar"]):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "sürücü koltuğunda/direksiyonda olduğu beyanı ile aracı sürmediği beyanı çelişiyor")
                    continue

                # 3. Kurum aidiyeti / kimlik çelişkisi
                ma1, mb1 = oa["kurum_ar"], ob["kurum_il"]
                ma2, mb2 = ob["kurum_ar"], oa["kurum_il"]
                if (ma1 and mb1) or (ma2 and mb2):
                    m_ar, m_il = (ma1, mb1) if (ma1 and mb1) else (ma2, mb2)
                    k_ar = (m_ar.group(1) or m_ar.group(2) or "")[:5]
                    k_il = (m_il.group(1) or m_il.group(2) or "")[:5]
                    if k_ar and k_il and k_ar == k_il:
                        ekle(k_anahtar, sa, sb, "kimlik", "yüksek",
                             "kurum adına arama beyanı ile o kurumla ilgisi olmadığı/bilmediği beyanı çelişiyor")
                        continue
                ka_kurum, kb_kurum = oa["kurum_kim"], ob["kurum_kim"]
                if ka_kurum and kb_kurum and ka_kurum != kb_kurum:
                    ekle(k_anahtar, sa, sb, "kimlik", "yüksek",
                         f'aynı konuşmacı iki farklı kurum adına kendini tanıtıyor: "{ka_kurum}" ve "{kb_kurum}"')
                    continue

                # 4. Aciliyet zıtlığı
                if (oa["acil"] and ob["acelesi_yok"]) or (ob["acil"] and oa["acelesi_yok"]):
                    ekle(k_anahtar, sa, sb, "durum", "orta",
                         "acil işlem gerekliliği beyanı ile acelesi olmadığı beyanı çelişiyor")
                    continue

                # 5. Güvenlik-aksiyon çelişkisi
                if (oa["para_guv"] and ob["baska_hesap"]) or (ob["para_guv"] and oa["baska_hesap"]):
                    ekle(k_anahtar, sa, sb, "durum", "orta",
                         "paranın tamamen güvende olduğu beyanı ile hemen başka hesaba aktarma yönlendirmesi çelişiyor")
                    continue

                # 7. Mesaj atmadım <-> WhatsApp/SMS/DM üzerinden yazdım
                if ((oa["mesaj_ink"] and ob["mesaj_gon"]) or (ob["mesaj_ink"] and oa["mesaj_gon"])) and _mesaj_alici_uyumlu(oa["c"], ob["c"], oa["orij"], ob["orij"]):
                    ekle(k_anahtar, sa, sb, "eylem", "yüksek",
                         "hiç mesaj atmadığı/yazışmadığı beyanı ile dijital mesaj gönderdiği beyanı çelişiyor")
                    continue

                # 8. Elden nakit <-> banka havalesi / EFT / kart
                if (oa["odeme_nakit"] and ob["odeme_banka"]) or (ob["odeme_nakit"] and oa["odeme_banka"]):
                    kalem_a, kalem_b = oa["odeme_kalem"], ob["odeme_kalem"]
                    if not (kalem_a and kalem_b and kalem_a != kalem_b):
                        ekle(k_anahtar, sa, sb, "durum", "yüksek",
                             "paranın elden/nakit verildiği beyanı ile banka havalesi/EFT veya kart ile ödendiği beyanı çelişiyor")
                        continue

                # 9. Sözleşme/belge imza çelişkisi
                mi1, mv1 = oa["imza_ink"], ob["imza_var"]
                mi2, mv2 = ob["imza_ink"], oa["imza_var"]
                if (mi1 and mv1) or (mi2 and mv2):
                    m_in, m_va = (mi1, mv1) if (mi1 and mv1) else (mi2, mv2)
                    b_in = _belge_turu_norm(m_in.group(1))
                    b_va = _belge_turu_norm(m_va.group(1))
                    if not (b_in and b_va and b_in != b_va):
                        ekle(k_anahtar, sa, sb, "durum", "yüksek",
                             "belgeyi imzalamadığı beyanı ile belgede kendi imzasının bulunduğu beyanı çelişiyor")
                        continue

                # 10. Üyelik çelişkisi
                if not (oa["eski_zaman"] or ob["eski_zaman"]):
                    mu1, mv_u1 = oa["uyelik_ink"], ob["uyelik_var"]
                    mu2, mv_u2 = ob["uyelik_ink"], oa["uyelik_var"]
                    if (mu1 and mv_u1) or (mu2 and mv_u2):
                        m_in, m_va = (mu1, mv_u1) if (mu1 and mv_u1) else (mu2, mv_u2)
                        inkar_k = {k[:4] for k in (m_in.group(1), m_in.group(2)) if k}
                        var_k = (m_va.group(1) or "")[:4]
                        if var_k and var_k in inkar_k:
                            ekle(k_anahtar, sa, sb, "durum", "yüksek",
                                 "kuruma üye olmadığı beyanı ile üye olduğu beyanı çelişiyor")
                            continue

                # 11. Edilgen finansal çıkış çelişkisi
                mf1, mfv1 = oa["fin_ink"], ob["fin_var"]
                mf2, mfv2 = ob["fin_ink"], oa["fin_var"]
                if (mf1 and mfv1 and _finansal_cikis_uyumlu(mf1, mfv1)) or (
                        mf2 and mfv2 and _finansal_cikis_uyumlu(mf2, mfv2)):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "hesaptan/karttan para çıkışı veya harcama olmadığı beyanı ile edilgen çıkış/aktarım beyanı çelişiyor")
                    continue

                # 12. Yabancı dil bilmeme <-> o dilde aktif kullanım
                md1, mdk1 = oa["dil_ink"], ob["dil_kul"]
                md2, mdk2 = ob["dil_ink"], oa["dil_kul"]
                if (md1 and mdk1 and md1.group(1) == mdk1.group(1)) or (
                        md2 and mdk2 and md2.group(1) == mdk2.group(1)):
                    dil = (md1.group(1) if (md1 and mdk1 and md1.group(1) == mdk1.group(1)) else md2.group(1))
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         f'"{dil}" dilini hiç bilmediği/anlamadığı beyanı ile o dilde iletişim/işlem yaptığı beyanı çelişiyor')
                    continue

                # 13. Müzik aleti bilmeme <-> çalma
                me_i1, me_k1 = oa["enst_ink"], ob["enst_kul"]
                me_i2, me_k2 = ob["enst_ink"], oa["enst_kul"]
                if (me_i1 and me_k1 and me_i1.group(1) == me_k1.group(1)) or (
                        me_i2 and me_k2 and me_i2.group(1) == me_k2.group(1)):
                    enst = (me_i1.group(1) if (me_i1 and me_k1 and me_i1.group(1) == me_k1.group(1)) else me_i2.group(1))
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         f'"{enst}" çalmayı bilmediği beyanı ile çaldığı beyanı çelişiyor')
                    continue

                # 14. Ücretsiz beyanı <-> ücret/bedel ödeme zorunluluğu
                if (oa["ucretsiz"] and ob["ucret_zor"]) or (ob["ucretsiz"] and oa["ucret_zor"]):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "işlemin ücretsiz olduğu beyanı ile ücret/bedel ödeme zorunluluğu beyanı çelişiyor")
                    continue

                # 15. Tamamen yalnızlık <-> aynı ortamda başkalarıyla birlikte olma
                if (oa["yalniz"] and ob["birlikte"]) or (ob["yalniz"] and oa["birlikte"]):
                    ekle(k_anahtar, sa, sb, "refakat", "yüksek",
                         "tamamen yalnız olduğu beyanı ile aynı zamanda başkalarıyla birlikte bulunduğu beyanı çelişiyor")
                    continue

                # 16. Aynı anda mekândan ayrılma <-> hâlâ o mekânda olma / dışarı adım atmama
                ma_y1, mh_y1 = oa["mekan_ayril"], ob["mekan_hala"]
                ma_y2, mh_y2 = ob["mekan_ayril"], oa["mekan_hala"]
                if (ma_y1 and mh_y1) or (ma_y2 and mh_y2):
                    m_ay, m_ha = (ma_y1, mh_y1) if (ma_y1 and mh_y1) else (ma_y2, mh_y2)
                    yer_ay = m_ay.group(1)
                    yer_ha = m_ha.group(1)
                    mekan_uyumlu = (yer_ay == yer_ha) if yer_ha else (yer_ay == "ev")
                    if mekan_uyumlu and ((za is not None and zb is not None) or (za is None and zb is None)) and _saat_sozcukleri_cakisir_mi(oa["c"], ob["c"]):
                        ekle(k_anahtar, sa, sb, "yer", "yüksek",
                             f'aynı zaman diliminde "{yer_ay}" mekânından çıktığı beyanı ile hâlâ içeride olduğu/dışarı adım atmadığı beyanı çelişiyor')
                        continue

                # 17. Kaçırdım <-> Yetiştim
                kc1, yt1 = oa["kacir"], ob["yetis"]
                kc2, yt2 = ob["kacir"], oa["yetis"]
                if (kc1 and yt1) or (kc2 and yt2):
                    mk, my = (kc1, yt1) if (kc1 and yt1) else (kc2, yt2)
                    k_kok = mk.group(1).replace("uçağ", "uçak")
                    y_kok = my.group(1).replace("uçağ", "uçak")
                    if k_kok == y_kok:
                        ekle(k_anahtar, sa, sb, "eylem", "yüksek",
                             f'"{k_kok}" için hem kaçırdığı hem yetiştiği beyanı çelişiyor')
                        continue

                # 18. Hiç yemedim / öğün atladım <-> yedim / karnımı doyurdum
                if (oa["yemedim"] and ob["yedim"]) or (ob["yemedim"] and oa["yedim"]):
                    ekle(k_anahtar, sa, sb, "eylem", "yüksek",
                         "yemek yemediği/öğünü atladığı beyanı ile yemek yediği/karnını doyurduğu beyanı çelişiyor")
                    continue

                # 19. Sefer/araç iptal edildi <-> araca bindim
                ip1, bn1 = oa["iptal"], ob["bindim"]
                ip2, bn2 = ob["iptal"], oa["bindim"]
                if (ip1 and bn1) or (ip2 and bn2):
                    mi, mb = (ip1, bn1) if (ip1 and bn1) else (ip2, bn2)
                    i_kok = mi.group(1).replace("uçağ", "uçak")
                    b_kok = mb.group(1).replace("uçağ", "uçak")
                    if i_kok == b_kok:
                        ekle(k_anahtar, sa, sb, "durum", "yüksek",
                             f'"{i_kok}" seferinin iptal edildiği beyanı ile araca bindiği beyanı çelişiyor')
                        continue

                # 20. Mesaj okudum/cevap verdim <-> açılmamış/okunmamış duruyor
                if (oa["mesaj_okudum"] and ob["mesaj_acilmamis"]) or (ob["mesaj_okudum"] and oa["mesaj_acilmamis"]):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "mesajı okuyup cevap verdiği beyanı ile mesajın hâlâ açılmamış/okunmamış olduğu beyanı çelişiyor")
                    continue

            # 6. Bilgi/şifre/kod istememe beyanı <-> soru/istek biçiminde doğrudan isteme
            ortak_isteme = (oa["isteme_inkar"] & ob["isteme_talep"]) | (ob["isteme_inkar"] & oa["isteme_talep"])
            for alan in ortak_isteme:
                ekle(k_anahtar, sa, sb, "eylem", "yüksek",
                     f'"{alan}" istenmeyeceği/söylenmemesi beyanı ile doğrudan {alan} talebi çelişiyor')
                break

    return sonuc
