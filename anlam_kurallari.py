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

from on_isleme import kucult
from zaman import zaman_anahtari, zaman_kelimelerden

_ERKEN_CIKIS = re.compile(r"\b(?:işten|ofisten|okuldan|toplantıdan)\s+erken\s+(?:çıktım|ayrıldım)\b")
_SONUNA_KADAR = re.compile(r"\b(?:mesai\s+bitene|kapanışa|sonuna)\s+kadar\s+(?:işteydim|ofisteydim|oradaydım|okuldaydım)\b")

_BEN_SURUCU = re.compile(r"\b(?:arabayı|aracı)\s+ben\s+(?:kullanıyordum|sürüyordum|kullandım|sürdüm)\b|\bdireksiyonda\s+ben\s+vardım\b")
_BASKASI_SURUCU = re.compile(
    r"\bdireksiyonda\s+(?!ben\b)([a-zçğıöşü]{2,})\s+(?:vardı|oturuyordu)\b"
    r"|\b(?:arabayı|aracı)\s+(?!ben\b)([a-zçğıöşü]{2,})\s+(?:kullanıyordu|sürüyordu|kullandı|sürdü)\b"
)

_KURUM_ARIYORUM = re.compile(r"\b(banka\w*|emniyet\w*|polis\w*|savcılı\w*|kargo\w*|operatör\w*)\s+(?:genel\s+müdürlüğünden\s+)?arıyor(?:um|uz)\b|\b(banka)dan\s+arıyor(?:um|uz)\b")
_KURUM_ILGI_YOK = re.compile(r"\b(banka|emniyet|polis|savcılık|kargo)\w*\s+(?:bir\s+)?ilgim\s+yok\b|\bhangi\s+(banka)\w*\s+çalıştığınızı\s+bilmiyorum\b")

_ACIL_ISLEM = re.compile(r"\b(?:bugün\s+içinde|hemen|derhal|acil\s+olarak)\s+(?:işlem\s+)?yapmalısınız\b|\bhemen\s+işlem\s+yapmanız\s+(?:lazım|gerekiyor)\b")
_ACELESI_YOK = re.compile(r"\bacelesi\s+yok\b|\bne\s+zaman\s+isterseniz\b")

_PARA_GUVENDE = re.compile(r"\bparanız\s+(?:tamamen\s+)?güvende\b")
_BASKA_HESABA_AKTAR = re.compile(r"\bparanız[ıi]\s+(?:hemen\s+)?başka\s+hesaba\s+aktarmanız\s+(?:lazım|gerekiyor|gerekir)\b")

# Bilgi / şifre / kod istememe beyanı <-> soru veya istek biçiminde aynı veriyi isteme
_ISTEME_INKAR = [
    ("bilgi", re.compile(r"\bhiçbir\s+(?:bilgi|kişisel\s+bilgi)\s+(?:istemiyoruz|istemeyiz|sormuyoruz|sormayız)\b")),
    ("şifre", re.compile(r"\bşifrenizi\s+(?:asla\s+|hiçbir\s+zaman\s+)?(?:sormayız|sormuyoruz|istemeyiz|istemiyoruz)\b")),
    ("kod", re.compile(r"\bkodu\s+(?:bana\s+|kimseye\s+)?(?:söylemeyin|paylaşmayın|vermeyin|okumayın)\b")),
]
_ISTEME_TALEP = [
    ("bilgi", re.compile(r"\b(?:kart\s+numaranızı|kimlik\s+bilgilerinizi|şifrenizi|kodu)\s+(?:.{0,30})?(?:söyler\s+misiniz|verir\s+misiniz|paylaşır\s+mısınız|okur\s+musunuz|iletir\s+misiniz)\b")),
    ("şifre", re.compile(r"\bşifrenizi\s+(?:.{0,35})?(?:söyler\s+misiniz|verir\s+misiniz|paylaşır\s+mısınız|girer\s+misiniz|okur\s+musunuz)\b")),
    ("kod", re.compile(r"\bkodu\s+(?:.{0,25})?(?:okur\s+musunuz|söyler\s+misiniz|verir\s+misiniz|iletir\s+misiniz)\b")),
]


def _zaman_celismiyor(c1, c2):
    z1 = zaman_anahtari(zaman_kelimelerden(re.findall(r"[a-zçğıöşü0-9]+", c1)))
    z2 = zaman_anahtari(zaman_kelimelerden(re.findall(r"[a-zçğıöşü0-9]+", c2)))
    return z1 is None or z2 is None or z1 == z2


def _konusmaci_anahtari(ad):
    return " ".join(kucult(ad or "").split())


def ek_celiskileri_bul(konusma, iddia_cikarilmaz_fn=None):
    """Aynı konuşmacı içinde yüksek kesinlikli anlamsal çelişkileri döndürür."""
    gruplar = {}
    adlar = {}
    for s in konusma:
        k = _konusmaci_anahtari(s["konusmaci"])
        adlar.setdefault(k, s["konusmaci"])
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
            ca = kucult(sa["cumle"])
            cb = kucult(sb["cumle"])
            if not _zaman_celismiyor(ca, cb):
                continue

            # Soru dışı anlamsal kurallar (tahmin/soru/tırnak korumasına uyar)
            a_dis = iddia_cikarilmaz_fn(sa["cumle"]) if iddia_cikarilmaz_fn else False
            b_dis = iddia_cikarilmaz_fn(sb["cumle"]) if iddia_cikarilmaz_fn else False

            if not a_dis and not b_dis:
                # 1. Erken çıkış <-> sonuna kadar kalma
                if (_ERKEN_CIKIS.search(ca) and _SONUNA_KADAR.search(cb)) or (
                        _ERKEN_CIKIS.search(cb) and _SONUNA_KADAR.search(ca)):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "erken ayrılma beyanı ile mesai/süreç sonuna kadar kalma beyanı çelişiyor")
                    continue

                # 2. Sürücü / direksiyon çakışması
                if (_BEN_SURUCU.search(ca) and _BASKASI_SURUCU.search(cb)) or (
                        _BEN_SURUCU.search(cb) and _BASKASI_SURUCU.search(ca)):
                    ekle(k_anahtar, sa, sb, "durum", "yüksek",
                         "aracı kendisinin kullandığı beyanı ile direksiyonda başka birinin olduğu beyanı çelişiyor")
                    continue

                # 3. Kurum aidiyeti çelişkisi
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
