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

# İstek/emir biçimleri: söyleyin, söyler misiniz, söylemeniz (gerekiyor), göndermelisiniz ...
# Olumsuz biçimler (söyleme, söylemeyin) bilerek DIŞARIDA: (?!m[ea](?:y|$))
_ISTEK_EKI = r"(?!m[ea](?:y|$))(?:|y?in|y?iniz|y?un|y?unuz|y?in|r|ir|ur|er|ar|m[ea]n\w*|m[ea]li\w*|m[ea]m[iu]z|sene|sana)"
_ISTEK_FIIL = r"(?:soyle|söyle|paylas|paylaş|ver|gonder|gönder|ilet|oku|yaz|gir|yolla|ode|öde|yatir|aktar|tikla|tıkla)"
ISTEK = _ISTEK_FIIL + _ISTEK_EKI
OLUMSUZ_PAYLAS = r"(?:söyle|paylaş|ver|gönder|ilet|oku|anlat|bahset|yaz)m[ea]\w*"
KIMLIK_BILGISI = r"(?:kod\w*|şifre\w*|parola\w*|pin\w*|kart\w*|cvv)"

# Her kalıp: (kelime desenleri, araya girebilecek en fazla kelime sayısı). Desenler katlanmış metinde
# (küçük harf, ı -> i) TAM kelime olarak eşleşir. Desenlerdeki ı harfleri de katlanır.
KALIPLAR = {
    "Acele ettirme": ([
        (("acil|acilen",), 0),
        (("derhal",), 0),
        (("son", "dakika"), 0),
        (("vakit|zaman", "yok"), 0),
        (("bugün", "içinde"), 0),
        (("acele", "et|edin|ediniz|etmeniz\\w*|etmelisiniz|etmeli\\w*|eder misiniz"), 0),
        (("hemen|şimdi|çabuk|hızla|derhal", ISTEK), 2),
        (("hemen|şimdi|çabuk", "işlem", "yap\\w*"), 0),
    ], 2),
    "Gizlilik isteme": ([
        (("kimseye|kimseyle", "(?:söyle|anlat|bahset)m[ea]\\w*"), 2),
        (("aramızda", "kalsın|kalmalı\\w*"), 0),
        (("sadece", "sen|siz", "bil\\w*"), 0),
        (("kimse", "duymasın|bilmesin|bilmemeli\\w*"), 0),
        (("aile\\w*|eşin\\w*|eşiniz\\w*|banka\\w*|polis\\w*|çocuk\\w*", "(?:söyle|anlat|bahset)m[ea]\\w*"), 1),
    ], 3),
    "Para/şifre/kod": ([
        (("iban|ibanı|ibanını|ibanınızı|ibanınız|ibanın",), 0),
        (("şifre\\w*",), 0),
        (("parola\\w*",), 0),
        (("doğrulama|onay|güvenlik|sms|aktivasyon|tek", "kod\\w*"), 2),
        (("kod\\w*", ISTEK + "|" + OLUMSUZ_PAYLAS), 2),
        (("havale\\w*",), 0),
        (("eft",), 0),
        (("kart\\w*", "numara\\w*|bilgi\\w*|şifre\\w*"), 0),
        (("cvv",), 0),
        (("para\\w*", "(?:gönder|yatır|aktar|yolla)(?!m[ea])\\w*"), 2),
        (("\\d+", "lira|tl|dolar|euro|avro", "(?:gönder|yatır|aktar|yolla|öde)(?!m[ea])\\w*"), 1),
    ], 3),
    "Korkutma": ([
        (("tutukla\\w*",), 0),
        (("kapanacak\\w*|kapatılacak\\w*",), 0),
        (("bloke\\w*",), 0),
        (("dava\\w*",), 0),
        (("icra|icraya|icrada|icradan|icralık",), 0),
        (("yakalan\\w*",), 0),
        (("haciz\\w*|haczedil\\w*",), 0),
        (("el", "kon\\w*|koy\\w*"), 0),
    ], 2),
    "Güven telkini": ([
        (("yemin\\w*",), 0),
        (("kesinlikle",), 0),
        (("inan|inanın|inanınız",), 0),
        (("bana", "güven\\w*"), 0),
        (("güvenin|güveniniz",), 0),
        (("merak", "etmeyin|etmeyiniz|etme"), 0),
        (("endişelenmeyin|endişelenme",), 0),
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
_TUS = _derle("tuş\\w*|düğme\\w*|buton\\w*")

# v0.1.2. Kendi eylemini anlatma: son kelime 1. kişi çekimli fiil ("gönderdim", "kullanmıyorum",
# "ödedik", "yapacağım") ve cümlede karşıya hitap yok. Kalıplar konuşmacının karşısındakinden bir şey
# istemesiyle ilgilidir; "EFT ile kirayı gönderdim" bir istek değildir. Güven telkini bu kuraldan muaf.
_BIRINCI_KISI_FIIL = _derle(r"\w{2,}(?:[dt][ıuü][mk]|[ıuü]?yor(?:um|uz)|(?:acağ|eceğ)(?:ım|ız)|[ae]r[ıuü][mz]|m[ae]m|m[ae]y[ıi]z)")
_HITAP = _derle(r"sen|siz|sana|size|seni|sizi|senin|sizin|\w*n[ıuü]z\w*|\w*m[ae]y[ıi]n\w*")
KENDI_EYLEMI_MUAF = {"Güven telkini"}


def kendi_eylemi_mi(ara):
    """Katlanmış kelimelerle: konuşmacı kendi yaptığını mı anlatıyor (istek/hitap yok)?"""
    if not ara or not _BIRINCI_KISI_FIIL.fullmatch(ara[-1]):
        return False
    return not any(_HITAP.fullmatch(k) or _ISTEK.fullmatch(k) for k in ara)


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
            or (any(_ASLA.fullmatch(k) for k in ara) and any(_SORMAZ.fullmatch(k) for k in ara)))


def tus_adlarini_ayikla(ara):
    """v0.1.3. "gönder tuşuna", "öde butonuna": fiil burada tuşun adıdır, istek değil."""
    return [("_tus_" if i + 1 < len(ara) and _TUS.fullmatch(ara[i + 1]) and _ISTEK.fullmatch(k) else k)
            for i, k in enumerate(ara)]


def cumleyi_tara(cumle):
    """Döndürür: (puan, [(kalıp adı, eşleşen söz), ...]). Her kalıp türü en fazla bir kez sayılır."""
    goster, ara = kelimeler(cumle)
    ara = tus_adlarini_ayikla(ara)
    koruyucu = _koruyucu_mu(ara)
    kendi = kendi_eylemi_mi(ara)
    bulunan, puan = [], 0
    for ad, (liste, agirlik) in _DERLI.items():
        if kendi and ad not in KENDI_EYLEMI_MUAF:
            continue                              # "EFT ile kirayı gönderdim": istek değil, anlatım
        en_iyi = None                             # cümlede en önce geçen eşleşme gösterilir
        for desenler, bosluk in liste:
            for bas in range(len(ara)):
                ind = _eslesme(desenler, bosluk, ara, bas)
                if ind is None:
                    continue
                if ind[-1] + 1 < len(ara) and ara[ind[-1] + 1] in OLUMSUZLAR:
                    continue                      # "acil değil"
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
