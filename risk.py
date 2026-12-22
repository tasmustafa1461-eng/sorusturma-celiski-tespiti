"""Riskli kalıp tespiti (kural tabanlı), v0.1.3. Kimseye 'yalancı' demez, sadece hangi kalıbın geçtiğini söyler.

v0.1'den farkı:
  * Alt dize değil, KELİME (token) eşleşmesi: "Defteri" artık "eft" sayılmaz, "inanç" "inan" sayılmaz.
  * Arama ı/i farkını yok sayar (yalnız arama için): büyük harfli "IBAN" yakalanır.
  * Kalıptan hemen sonra "değil" ya da "yok" geliyorsa sayılmaz: "acil değil".
  * Tek başına "hemen", "şimdi" puan vermez; "hemen söyleyin / gönderin" verir.
  * Maskeleme etiketleri ([IBAN], [KART], [TCKN]) para/şifre/kod kalıbı sayılır.
  * Koruyucu uyarı ayrımı: "Şifrenizi kimseyle paylaşmayın" bir bankanın uyarısı olabilir.
    Kalıp yine gösterilir, ama 1 puan alır ve "koruyucu uyarı olabilir" diye işaretlenir.

v0.1.2:
  * Kendi eylemini anlatma: son kelime 1. kişi fiilse ve karşıya hitap ya da istek yoksa ("EFT ile
    kirayı gönderdim") kalıplar puan vermez. Güven telkini muaf.

v0.1.3:
  * Tuş adı istek değildir: "gönder tuşuna bastım", "öde butonuna".
  * Koruyucu uyarı genişledi: "asla" olmadan da "şifre istemez / kod sormaz"; kart bilgisi ve CVV
    da kimlik bilgisi sayılır ("Kimseye kart bilgilerinizi vermeyin").
"""
import re

from on_isleme import kucult

_KELIME = re.compile(r"[a-zçğıöşüâîû0-9]+")

# İstek/emir/koşul biçimleri: söyleyin, söyler misiniz, söylerseniz, söylemeniz (gerekiyor), göndermelisiniz ...
# Olumsuz biçimler (söyleme, söylemeyin) bilerek DIŞARIDA: (?!m[ea](?:y|$))
_ISTEK_EKI = (
    r"(?!m[ea](?:y|$))"
    r"(?:|y?in|y?iniz|y?un|y?unuz|r|ir|ur|er|ar|m[ea]n\w*|m[ea]li\w*|m[ea]m[iu]z|sene|sana|"
    r"[aeıiuü]?rs[ae]n(?:[ıi]z)?|y?[ae]bilir\w*)"
)
_ISTEK_FIIL = r"(?:soyle|söyle|paylas|paylaş|ver|gonder|gönder|ilet|oku|yaz|gir|yolla|ode|öde|yatir|yatır|aktar|tikla|tıkla|teslim|teyit|dogrula|doğrula|onayla|al|indir|kur|yukle|yükle|cek|çek|birak|bırak|uygula)"
ISTEK = _ISTEK_FIIL + _ISTEK_EKI
OLUMSUZ_PAYLAS = r"(?:söyle|paylaş|ver|gönder|ilet|oku|anlat|bahset|yaz)m[ea]\w*"
KIMLIK_BILGISI = r"(?:kod\w*|şifre\w*|parola\w*|pin\w*|kart\w*|cvv|kimli[kğ]\w*)"

# Her kalıp: (kelime desenleri, araya girebilecek en fazla kelime sayısı). Desenler katlanmış metinde
# (küçük harf, ı -> i) TAM kelime olarak eşleşir. Desenlerdeki ı harfleri de katlanır.
KALIPLAR = {
    "Acele ettirme": ([
        (("acil|acilen",), 0),
        (("derhal",), 0),
        (("son", "dakika\\w*"), 1),
        (("vakit|zaman|vaktimiz|zamanımız", "yok|az"), 2),
        (("bugün", "içinde", "(?:yap|öde|gönder|yatır|aktar|dönüş|işlem|onayla|tamamla|hallet|başvur|ver|ilet|teslim)\\w*"), 2),
        (("bugün", "son", "gün"), 0),
        (("(?:yarım|bir|on|beş|iki|üç|onbeş|yirmi|otuz|\\d+)", "(?:saat|dakika|dk)", "içinde", "(?:ödeme|dönüş|işlem|yap|gönder|yatır|aktar|onayla|ver)\\w*"), 2),
        (("acele", "et|edin|ediniz|edelim|etmeniz\\w*|etmelisiniz|etmeli\\w*|eder"), 0),
        (("hemen|şimdi|çabuk|hızla|derhal", ISTEK), 2),
        (("hemen|şimdi|çabuk", "işlem", "yap\\w*"), 0),
        (("hemen|şimdi", "(?:kredi|para|hesaba)", "(?:çek|aktar|gönder|yatır)\\w*"), 3),
        (("hemen|şimdi", "atm\\w*", "(?:gid\\w*|git\\w*|çek\\w*|yatır\\w*|uygula\\w*)"), 5),
    ], 2),
    "Gizlilik isteme": ([
        (("kimseye|kimseyle", "(?:söyle|anlat|bahset|paylaş)m[ea]\\w*"), 2),
        (("kimseye", "haber", "verme\\w*"), 1),
        (("kimseye|aile\\w*|eşin\\w*|eşiniz\\w*|çocuk\\w*|komşu\\w*", "tek", "kelime", "etme\\w*"), 2),
        (("kimseyi", "arama\\w*"), 1),
        (("kimsenin", "bilmesine", "gerek", "yok"), 1),
        (("aramızda", "kalsın|kalmalı\\w*"), 0),
        (("sadece", "sen|siz", "bil\\w*"), 0),
        (("kimse", "duymasın|bilmesin|bilmemeli\\w*|dinletme\\w*"), 3),
        (("aile\\w*|eşin\\w*|eşiniz\\w*|banka\\w*|polis\\w*|çocuk\\w*|komşu\\w*|görevli\\w*|şube\\w*|çalışan\\w*", "(?:söyle|anlat|bahset|paylaş|görüş|haber|çaktır|dinlet|ver)m[ea]\\w*"), 3),
        (("aile\\w*|eşin\\w*|eşiniz\\w*|banka\\w*|görevli\\w*|şube\\w*|çalışan\\w*", "bilgi", "verme\\w*"), 2),
        (("aile\\w*|eşin\\w*|eşiniz\\w*|çocuk\\w*|komşu\\w*|yakın\\w*", "haber", "verme\\w*"), 3),
        (("aile\\w*|eşin\\w*|eşiniz\\w*|banka\\w*|görevli\\w*|şube\\w*|kimse\\w*", "belli", "etme\\w*"), 3),
        (("banka\\w*|şube\\w*", "gitme(?:yin|yiniz|nize|men\\w*)?"), 2),
        (("şubeye", "gitmenize", "gerek", "yok"), 1),
        (("soruşturma|operasyon|tutanak", "gizli\\w*"), 1),
        (("gizli", "soruşturma\\w*|operasyon\\w*|tutanak\\w*"), 2),
    ], 3),
    "Para/şifre/kod": ([
        (("iban|ibanı|ibanını|ibanınızı|ibanınız|ibanın",), 0),
        (("şifre(?!li\\b)\\w*",), 0),
        (("parola\\w*",), 0),
        (("doğrulama|onay|güvenlik|sms|aktivasyon|tek", "kod\\w*|numara\\w*|mesaj\\w*|rakam\\w*|şifre\\w*"), 2),
        (("kod\\w*", ISTEK + "|" + OLUMSUZ_PAYLAS), 2),
        (("(?:altı|üç|dört|on)", "(?:hane\\w*|rakam\\w*)", ISTEK), 3),
        (("son", "üç", "rakam\\w*", ISTEK), 2),
        (("ekrandaki", "numara\\w*|kod\\w*", ISTEK), 3),
        (("havale\\w*|eft\\w*", "(?:yap|et|ed|gönder|yolla|at|ilet|çıkar|ol)(?!m[ea])\\w*"), 2),
        (("(?:hemen|acil|acilen|derhal|hesaba|hesabına|hesabımıza|bana|bize)", "havale\\w*|eft\\w*"), 2),
        (("havale\\w*|eft\\w*", "(?:lazım|gerekiyor|gerekir|şart|zorunda\\w*)"), 2),
        (("kart\\w*", "numara\\w*|bilgi\\w*|şifre\\w*|limit\\w*"), 1),
        (("kart\\w*", "son", "kullanma", "tarih\\w*"), 2),
        (("kart\\w*", "arkasındaki", "(?:üç|son|numara|rakam|hane)\\w*"), 2),
        (("cvv",), 0),
        (("arka", "yüz\\w*", "numara\\w*|rakam\\w*|kod\\w*"), 2),
        (("teminat\\w*", "(?:yatır|öde|gönder|aktar)\\w*"), 2),
        (("para\\w*|birikim\\w*|altın\\w*|döviz\\w*", "(?:gönder|yatır|aktar|yolla|transfer|çek|çekip|teslim|bırak)(?!m[ea])\\w*|ver(?:in|iniz|men\\w*|meli\\w*|ecek\\w*|ir\\w*|s[ae]n\\w*)"), 8),
        (("para\\w*|ücret\\w*|tutar\\w*|birikim\\w*", "iade", "edilece\\w*|olaca\\w*|edeceğ\\w*"), 4),
        (("para\\w*|ücret\\w*|tutar\\w*|birikim\\w*", "geri", "yat\\w*|dön\\w*|gönder\\w*|aktar\\w*|iade\\w*"), 5),
        (("güvenli|geçici", "hesap|hesaba|kasa", "(?:aktar|gönder|yatır|transfer|söylüyorum|al)\\w*"), 3),
        (("ücret\\w*|bedel\\w*|komisyon\\w*|masraf\\w*|harç(?!lık)\\w*|harc(?:ı|ını|ınızı|lar\\w*)|kapora\\w*", "(?:yatır|öde|gönder)(?!m[ea](?:y|d|z|m|$))\\w*"), 2),
        (("\\d+", "lira|tl|dolar|euro|avro", "(?:gönder|yatır|aktar|yolla|öde)(?!m[ea])\\w*"), 1),
        (("uzaktan", "erişim", "uygulama\\w*|program\\w*"), 2),
        (("anydesk|teamviewer|alpemix|rustdesk|quicksupport",), 0),
        (("uygulama\\w*|program\\w*", "(?:kur|indir|yükle)" + _ISTEK_EKI + r"|(?:kur|indir|yükle)(?:y?[ıiuü]p|y?(?:acak|ecek)\w*)"), 2),
        (("bağlantı", "numara\\w*|kod\\w*", ISTEK), 2),
        (("ekranınızı", "(?:paylaş|gör|izle|bağlan|aç|yansıt)\\w*"), 2),
        (("link\\w*|bağlantı\\w*", "(?:tıkla|gir)\\w*", "bilgi\\w*"), 3),
        (("giriş", "bilgi\\w*", "(?:teyit|yaz|gir|ver|paylaş)\\w*"), 2),
        (("kimli[kğ]\\w*|cüzdan\\w*", "numara\\w*|fotoğraf\\w*|seri\\w*"), 6),
        (("kurtarma", "kelime\\w*", ISTEK), 2),
        (("mobil", "bankacılı\\w*", "(?:gir|aç)\\w*", "(?:yönlendir|talimat|uygula|söyledik|dedik|işlem)\\w*"), 4),
        (("iptal", "etmek", "için", "(?:mobil|uygulama|yönlendir|talimat|kod|şifre)\\w*"), 4),
        (("yönlendirme\\w*|talimat\\w*", "(?:uygula|takip)" + _ISTEK_EKI), 2),
        (("kargo\\w*|teslimat\\w*", "adres\\w*", "(?:güncelle|doğrula|onay)\\w*"), 4),
        (("adres\\w*", "güncelle\\w*", "(?:link|bağlantı|tıkla|ücret|kart|öde)\\w*"), 4),
        (("bağlantı\\w*|link\\w*", "(?:bas|tıkla|gir)\\w*", "(?:kimlik|kart|hesa[bp]|şifre|doğrula|onayla)\\w*"), 4),
        (("yüksek|garanti|günlük", "kazanç\\w*|getiri\\w*|kâr\\w*", "(?:uygulama|yatır|gönder|hesa[bp]|link|kripto|borsa)\\w*"), 6),
    ], 3),
    "Korkutma": ([
        (("tutukla\\w*",), 0),
        (("gözaltı\\w*",), 0),
        (("yakalama", "karar\\w*"), 1),
        (("kapanacak\\w*|kapatılacak\\w*",), 0),
        (("askıya", "alın\\w*"), 1),
        (("hesabınız|hesaplarınız|hesapların", "silin\\w*|kapan\\w*|bloke\\w*|dondurul\\w*"), 2),
        (("elektriğiniz|hattınız", "kesilecek\\w*"), 1),
        (("hesa[bp]\\w*|kart\\w*|hatt\\w*|para\\w*|kredi\\w*", "bloke\\w*"), 3),
        (("bloke", "ol(?!an\\b)\\w*|edil\\w*|koy\\w*|konul\\w*"), 1),
        (("hakkınızda|hakkında", "dava\\w*"), 2),
        (("dava\\w*", "açıl\\w*|açacağ\\w*|eder\\w*|edeceğ\\w*|başlat\\w*"), 2),
        (("icra|icraya|icrada|icradan|icralık",), 0),
        (("yakalan\\w*",), 0),
        (("haciz\\w*|haczedil\\w*",), 0),
        (("el", "kon\\w*|koy\\w*"), 0),
        (("telefonu|hattı", "kapatma(?:yın|yınız)?"), 1),
        (("telefonu|hattı", "kapatırsanız|kapatırsan", "(?:polis|ekip|savcı|gözaltı|tutukla|yakalama)\\w*"), 2),
        (("onaylamazsanız|onaylamazsan|işlem", "(?:çekil\\w*|harcama\\w*|kesil\\w*)"), 5),
        (("telefonu|hattı", "meşgul", "etme(?:yin|yiniz)?"), 1),
        (("hat\\w*|görüşme\\w*|konuşma\\w*", "kayıt", "altında\\w*"), 1),
        (("birikim\\w*|para\\w*|hesab\\w*", "kaybeder\\w*|kayb\\w*"), 2),
        (("kimliğiniz|adınız\\w*", "(?:suç\\w*|soruşturma\\w*|dosya\\w*|terör\\w*|kara|şüpheli)", "(?:kullanıl\\w*|karış\\w*|açıl\\w*|başlatıl\\w*|bildirim\\w*|var)"), 3),
        (("adınıza|adına|kimliğiniz\\w*", "izinsiz", "(?:kredi|başvuru|işlem|harcama|hesa[bp]|kart)\\w*"), 5),
        (("izinsiz", "(?:kredi|başvuru|işlem|harcama)\\w*", "(?:yapıl|başvur|çekil|tespit|açıl)\\w*"), 4),
        (("kara", "para", "soruşturma\\w*"), 2),
        (("polis\\w*|emniyet\\w*|savcılı[kğ]\\w*|komiser\\w*|devlet\\w*|masak\\w*|jandarma\\w*|bakanlı[kğ]\\w*", "(?:merkezinden|adına|arıyor\\w*|çalışıyor\\w*|memur\\w*|komiser\\w*|müfettiş\\w*)"), 3),
        (("banka\\w*", "müdür\\w*|güvenlik", "(?:birim\\w*|arıyor\\w*|bilgi\\w*|ver\\w*)"), 3),
    ], 2),
    "Güven telkini": ([
        (("yemin(?!li\\b)\\w*",), 0),
        (("kesinlikle", "güvenli|sorun|resmi|yasal|garanti|güvenin|güveniniz|merak|endişe\\w*"), 2),
        (("inan|inanın|inanınız",), 0),
        (("bana|bize", "güven\\w*"), 3),
        (("güvenin|güveniniz",), 0),
        (("merak", "etmeyin|etmeyiniz|etme"), 0),
        (("endişelenmeyin|endişelenme",), 0),
        (("banka", "müdür\\w*", "bilgi\\w*"), 4),
    ], 1),
}
MASKE = re.compile(r"\[(IBAN|KART|TCKN)(?:_\d+)?\]")
OLUMSUZLAR = {"değil", "yok"}
KORUYUCU_AD = "Para/şifre/kod (koruyucu uyarı olabilir)"


def _katla(s):
    return s.replace("ı", "i")


def _derle(desen):
    return re.compile(_katla(desen))


_DERLI = {ad: ([(tuple(_derle(d) for d in desenler), bosluk) for desenler, bosluk in liste], agirlik)
          for ad, (liste, agirlik) in KALIPLAR.items()}
_KORUYUCU_KIMLIK = _derle(KIMLIK_BILGISI)
_KORUYUCU_FIIL = _derle(OLUMSUZ_PAYLAS)
_ISTEK = _derle(ISTEK)
_ASLA = _derle("asla|hiçbir|hiç")
_SORMAZ = _derle("(?:sor|iste)m[ae]z\\w*|(?:sor|iste)mey\\w*")
_SORMAZ_GENIS = _derle("(?:sor|iste)m[ae]z\\w*")      # v0.1.3: "istemez" tek başına yeter
_TALEP_ETMEZ = (_derle("talep"), _derle("etm[ae]z\\w*"))
_TUS = _derle("tuş\\w*|düğme\\w*|buton\\w*")

# v0.1.2. Kendi eylemini anlatma: son kelime 1. kişi çekimli fiil ("gönderdim", "kullanmıyorum",
# "ödedik", "yapacağım") ve cümlede karşıya hitap yok. Kalıplar konuşmacının karşısındakinden bir şey
# istemesiyle ilgilidir; "EFT ile kirayı gönderdim" bir istek değildir. Güven telkini bu kuraldan muaf.
_BIRINCI_KISI_FIIL = _derle(r"\w{2,}(?:[dt][ıuü][mk]|[ıuü]?yor(?:um|uz)|(?:acağ|eceğ)(?:ım|ız)|[ae]r[ıuü][mz]|m[ae]m|m[ae]y[ıi]z)")
_HITAP = _derle(
    r"sen|siz|sana|size|seni|sizi|senin|sizin|\w*n[ıuü]z\w*|\w+m[ae]y[ıi]n(?:[ıi]z)?|"
    r"güven(?:in|iniz|ebilir\w*)|inan(?:ın|ınız)"
)
_ACIL_MASUM_SONRASI = _derle(r"servis\w*|işim\w*|durumum\w*|toplantı\w*|randevu\w*")
_SURPRIZ_BAGLAM = _derle(r"sürpriz\w*|hediye\w*|doğum")
_COZULMUS_SONUC = _derle(r"kapatıldı|kapandı|kaldırıldı|düştü|sonlandı|iptal")
_IT_BAGLAM = _derle(r"şirket\w*|bilgisayar\w*|işlem|destek|teknik|bt")
_IT_COZULMUS = _derle(r"çözdü|çözüldü|düzeltti|düzeldi|halletti|halledildi|onardı|onarıldı|kurdu|güncelledi")
_UZAKTAN_ARAC = _derle(r"anydesk|teamviewer|alpemix|rustdesk|quicksupport")
_KENDI_GONDERIM_1T = _derle(r"(?:gönder|yatır|aktar|yolla|öde)d[ıiuü][mk]")
_HUKUKI_SUREC = _derle(r"itiraz\w*|dilekçe\w*|adliye\w*|duruşma\w*|vekalet\w*|uzlaşma\w*|arabulucu\w*|uyap|edevlet|portal\w*")
_KENDI_BLOKE_GECMIS = _derle(r"kartım\w*|hesabım\w*|hattım\w*")
_KENDI_HESAP_AKIS = _derle(r"hesabım\w*|ibanım\w*|kartım\w*")
_GECMIS_OLAY_ANLATIM = _derle(r"olmuş\w*|oldu\w*|edildi\w*|edilmiş\w*")
_GECMIS_AKIS_FIIL = _derle(
    r"(?:gel|yat|düş|geç|kesil|çekil|aktarıl|gönderil|ulaş|öden)(?:me)?(?:di|miş\w*|mişti\w*)"
)
_MUSAIT_GUNLUK = (_derle(r"müsait"), _derle(r"olunca|olduğunda|olduğunuzda"))
_YAZILIM_BAGLAM = _derle(r"yazılım\w*|proje\w*|python|programlama\w*|github|ders\w*|bariyer\w*")
_GUVENLI_PAROLA_ONERI = (_derle(r"oluştur\w*"), _derle(r"harf\w*|rakam\w*|sembol\w*|karakter\w*"))
_KURUMSAL_UYARI = (_derle(r"kurum\w*|banka\w*|devlet\w*|polis\w*"), _derle(r"(?:iste|sor|talep)m[ae]z\w*"))
_HUKUKI_TEHDIT_IPUCU = _derle(
    r"hemen|derhal|acil\w*|iban\w*|şifre\w*|parola\w*|kod\w*|tutukla\w*|gözaltı\w*|"
    r"gönder(?:in|iniz|meniz\w*|melisiniz)|yatır(?:ın|ınız|manız\w*|malısınız)|öde(?:yin|yiniz|meniz\w*|melisiniz)"
)
KENDI_EYLEMI_MUAF = {"Güven telkini"}


def _gercek_istek_mi(ara, idx):
    """'ödemen için' / 'alman için' gibi amaç belirten isim-fiil kalıplarını istek saymaz."""
    k = ara[idx]
    if not _ISTEK.fullmatch(k):
        return False
    if idx + 1 < len(ara) and ara[idx + 1] == "için" and re.search(r"m[ea]n(?:[ıi]z)?$", k):
        return False
    return True


def kendi_eylemi_mi(ara):
    """Katlanmış kelimelerle: konuşmacı kendi yaptığını mı anlatıyor (istek/hitap yok)?"""
    if not ara:
        return False
    if any(_HITAP.fullmatch(k) or _gercek_istek_mi(ara, i) for i, k in enumerate(ara)):
        return False
    if _BIRINCI_KISI_FIIL.fullmatch(ara[-1]):
        return True
    # "Oğlum kirayı ödemen için hesabına 15.000 TL gönderdim, güle güle harca." gibi 1. kişi gönderim anlatımı
    if any(_KENDI_GONDERIM_1T.fullmatch(k) for k in ara):
        return True
    # "Onay kodunu uygulamaya kendim girdim, fatura ödendi." gibi birleşik cümleler
    return any(k in ("kendim", "ben") for k in ara) and any(_BIRINCI_KISI_FIIL.fullmatch(k) for k in ara)


def kelimeler(cumle):
    """(gösterilecek kelimeler, aranacak kelimeler). Aranacak: küçük harf, ı -> i."""
    kucuk = kucult(cumle)
    if len(kucuk) != len(cumle):                  # nadir harflerde uzunluk değişirse küçük harfle göster
        goster = _KELIME.findall(kucuk)
        return goster, [_katla(k) for k in goster]
    eslesmeler = list(_KELIME.finditer(kucuk))
    goster = [cumle[m.start():m.end()] for m in eslesmeler]   # özgün yazımıyla: "IBAN"
    return goster, [_katla(m.group()) for m in eslesmeler]


def _eslesme(desenler, bosluk, ara, bas):
    """desenler[0] ara[bas]'ta eşleşiyorsa, sıradakileri en fazla 'bosluk' kelime atlayarak arar.
    Eşleşen kelime indislerini ya da None döndürür."""
    if not desenler[0].fullmatch(ara[bas]):
        return None
    indisler, j = [bas], bas
    for d in desenler[1:]:
        for k in range(j + 1, min(j + 2 + bosluk, len(ara))):
            if d.fullmatch(ara[k]):
                indisler.append(k)
                j = k
                break
        else:
            return None
    return indisler


def _koruyucu_mu(ara):
    """Kimlik bilgisi (kod/şifre) olumsuz paylaşma fiiliyle geçiyor ve olumlu bir istek yoksa:
    'Şifrenizi kimseyle paylaşmayın', 'Bankamız asla şifre istemez'."""
    if not any(_KORUYUCU_KIMLIK.fullmatch(k) for k in ara):
        return False
    if any(_ISTEK.fullmatch(k) for k in ara):
        return False
    return (any(_KORUYUCU_FIIL.fullmatch(k) for k in ara)
            or any(_SORMAZ_GENIS.fullmatch(k) for k in ara)
            or any(_TALEP_ETMEZ[0].fullmatch(ara[i]) and _TALEP_ETMEZ[1].fullmatch(ara[i + 1]) for i in range(len(ara) - 1))
            or (any(_ASLA.fullmatch(k) for k in ara) and any(_SORMAZ.fullmatch(k) for k in ara)))


def tus_adlarini_ayikla(ara):
    """v0.1.3. "gönder tuşuna", "öde butonuna": fiil burada tuşun adıdır, istek değil."""
    return [("_tus_" if i + 1 < len(ara) and _TUS.fullmatch(ara[i + 1]) and _ISTEK.fullmatch(k) else k)
            for i, k in enumerate(ara)]


def _acil_masum_mu(ara, idx):
    """'Acil servis', 'Acil bir işim çıktı' gibi masum günlük kullanımları ayırır."""
    if ara[idx] != "acil":
        return False
    sonraki = ara[idx + 1:idx + 3]
    if any(_ACIL_MASUM_SONRASI.fullmatch(k) for k in sonraki):
        return True
    return False


def cumleyi_tara(cumle):
    """Döndürür: (puan, [(kalıp adı, eşleşen söz), ...]). Her kalıp türü en fazla bir kez sayılır."""
    goster, ara = kelimeler(cumle)
    ara = tus_adlarini_ayikla(ara)
    koruyucu = _koruyucu_mu(ara)
    kendi = kendi_eylemi_mi(ara)
    surpriz = any(_SURPRIZ_BAGLAM.fullmatch(k) for k in ara)
    cozulmus_anlatim = (
        any(_COZULMUS_SONUC.fullmatch(k) for k in ara)
        and not any(_HITAP.fullmatch(k) or _ISTEK.fullmatch(k) for k in ara)
    )
    kurumsal_it_cozulmus = (
        any(_UZAKTAN_ARAC.fullmatch(k) for k in ara)
        and any(_IT_BAGLAM.fullmatch(k) for k in ara)
        and any(_IT_COZULMUS.fullmatch(k) for k in ara)
        and not any(_HITAP.fullmatch(k) or _ISTEK.fullmatch(k) for k in ara)
    )
    hukuki_surec_anlatimi = (
        any(_HUKUKI_SUREC.fullmatch(k) for k in ara)
        and not any(_HUKUKI_TEHDIT_IPUCU.fullmatch(k) for k in ara)
    )
    yazilim_masum = (
        any(_YAZILIM_BAGLAM.fullmatch(k) for k in ara)
        and not any(_HITAP.fullmatch(k) or _gercek_istek_mi(ara, i) for i, k in enumerate(ara))
    )
    parola_onerisi = (
        any(_GUVENLI_PAROLA_ONERI[0].fullmatch(k) for k in ara)
        and any(_GUVENLI_PAROLA_ONERI[1].fullmatch(k) for k in ara)
    )
    kurumsal_uyari = (
        any(_KURUMSAL_UYARI[0].fullmatch(k) for k in ara)
        and any(_KURUMSAL_UYARI[1].fullmatch(k) for k in ara)
        and not any(_gercek_istek_mi(ara, i) for i, k in enumerate(ara))
    )
    kendi_bloke_gecmis = (
        any(_KENDI_BLOKE_GECMIS.fullmatch(k) for k in ara)
        and any(_GECMIS_OLAY_ANLATIM.fullmatch(k) for k in ara)
        and not any(_HITAP.fullmatch(k) or _gercek_istek_mi(ara, i) for i, k in enumerate(ara))
    )
    kendi_hesap_gecmis = (
        any(_KENDI_HESAP_AKIS.fullmatch(k) for k in ara)
        and any(_GECMIS_AKIS_FIIL.fullmatch(k) for k in ara)
        and not any(_HITAP.fullmatch(k) or _gercek_istek_mi(ara, i) for i, k in enumerate(ara))
    )
    musait_paylasim = (
        any(_MUSAIT_GUNLUK[0].fullmatch(ara[i]) and _MUSAIT_GUNLUK[1].fullmatch(ara[i + 1]) for i in range(len(ara) - 1))
        and not any(_HUKUKI_TEHDIT_IPUCU.fullmatch(k) for k in ara if not k.startswith("iban"))
    )
    bulunan, puan = [], 0
    for ad, (liste, agirlik) in _DERLI.items():
        if kendi and ad not in KENDI_EYLEMI_MUAF:
            continue                              # "EFT ile kirayı gönderdim": istek değil, anlatım
        if (cozulmus_anlatim or hukuki_surec_anlatimi or kendi_bloke_gecmis) and ad == "Korkutma":
            continue                              # "İcra takibi ... kapatıldı" / "UYAP Portalı" / "kartım bloke olmuştu"
        if (kurumsal_it_cozulmus or musait_paylasim or kendi_hesap_gecmis or yazilim_masum or parola_onerisi or kurumsal_uyari) and ad == "Para/şifre/kod":
            continue                              # masum IT / yazılım / parola tavsiyesi / resmî kurum uyarısı
        en_iyi = None                             # cümlede en önce geçen eşleşme gösterilir
        for desenler, bosluk in liste:
            for bas in range(len(ara)):
                ind = _eslesme(desenler, bosluk, ara, bas)
                if ind is None:
                    continue
                if ind[-1] + 1 < len(ara) and ara[ind[-1] + 1] in OLUMSUZLAR:
                    continue                      # "acil değil"
                if ad == "Acele ettirme" and len(ind) == 1 and _acil_masum_mu(ara, ind[0]):
                    continue                      # "Acil bir işim çıktı", "Acil serviste"
                if en_iyi is None or ind[0] < en_iyi[0]:
                    en_iyi = ind
                break
        sozu = None
        if en_iyi:
            bitisik = en_iyi[-1] - en_iyi[0] == len(en_iyi) - 1
            sozu = (" " if bitisik else " … ").join(goster[i] for i in en_iyi)
        if ad == "Para/şifre/kod" and not sozu:
            m = MASKE.search(cumle)
            sozu = m.group(0) if m else None
        if not sozu:
            continue
        if surpriz and ad == "Gizlilik isteme":
            continue                              # "Kimseye bahsetmeyin, sürpriz bozulmasın."
        if koruyucu and ad in ("Para/şifre/kod", "Gizlilik isteme"):
            if ad == "Gizlilik isteme":
                continue                          # koruyucu uyarıdaki "kimseyle paylaşmayın" gizlilik isteği değildir
            bulunan.append((KORUYUCU_AD, sozu))
            puan += 1
            continue
        bulunan.append((ad, sozu))
        puan += agirlik
    if koruyucu and not kendi and not any(ad == KORUYUCU_AD for ad, _ in bulunan):
        bulunan.append((KORUYUCU_AD, next(goster[i] for i, k in enumerate(ara) if _KORUYUCU_KIMLIK.fullmatch(k))))
        puan += 1
    return puan, bulunan


def seviye(puan):
    return "YÜKSEK" if puan >= 5 else "ORTA" if puan >= 2 else "DÜŞÜK"


def konusmayi_tara(konusma):
    sonuc = []
    for s in konusma:
        puan, bulunan = cumleyi_tara(s["cumle"])
        if bulunan:
            sonuc.append({"sira": s["sira"], "konusmaci": s["konusmaci"], "cumle": s["cumle"],
                          "puan": puan, "seviye": seviye(puan), "kaliplar": bulunan})
    return sonuc
