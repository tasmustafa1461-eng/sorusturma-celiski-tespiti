"""Yönlü anlam ilişkileri. Aynı konuşmacı içindeki inceleme adaylarını çıkarır."""
import re
from collections import defaultdict
from typing import NamedTuple

from on_isleme import kelimeler_ekli, kucult
from zaman import zaman_anahtari, zaman_kelimelerden


class Iliski(NamedTuple):
    ret: re.Pattern
    dayanak: re.Pattern
    aciklama: str


def iliski(ret, dayanak, aciklama):
    return Iliski(re.compile(r"\b(?:" + ret + r")\b"),
                  re.compile(r"\b(?:" + dayanak + r")\b"), aciklama)


# İkinci ifade ilkinin kapsamına giriyorsa karşılaştır. Tersi çıkarım geçerli değil.
_ARAC = r"(?P<nesne>uça|otobüs|tren|vapur|metro|taksi)"
_SEFER = r"(?P<nesne>otobüs|tren|vapur|minibüs|metro|servis)"
_MESAJ = r"(?P<nesne>mesaj\w*|ileti\w*|e-posta\w*|mail\w*)"
_ARA = r"(?:\s+(?:hiç|asla|bile|de|da|henüz|kesinlikle|tek\s+kez|bir\s+kez))*\s+"
KURALLAR = (
    iliski(r"(?:evden|dışarı|dışarıya)" + _ARA + r"çıkmadım",
           r"(?:markete|okula|işe|parka|bankaya|eczaneye|hastaneye|çarşıya|ofise|sokağa|dışarı(?:ya)?|kafeye|sinemaya|fırına|bakkala)"
           r"\s+(?:gittim|uğradım|gidip\s+(?:geri\s+)?(?:döndüm|geldim|aldım|alışveriş yaptım)|çıktım|yürüdüm)",
           "Evden çıkmama beyanı ile dışarıya gitme anlatımı"),
    iliski(r"(?:kimseden gelen|hiçbir)\s+mesajı\s+görmedim",
           r"mesajı\s+(?:gördüm|okudum)",
           "Hiçbir mesaj görmeme beyanı ile belirli bir mesajın görülmesi"),
    iliski(_MESAJ + _ARA + r"(?:görmedim|okumadım)",
           _MESAJ + r"(?:\s+(?:dikkatle|baştan sona|birkaç kez|iki kez|tekrar|oturup))*\s+(?:okudum|okuyup\s+(?:hemen\s+)?(?:cevap verdim|yanıtladım|sildim|döndüm))",
           "Aynı mesajdan söz ediliyorsa okuma ve görmeme beyanları uyuşmayabilir"),
    iliski(_ARAC + r"(?:ğa|[ae]|ya)" + _ARA + r"binmedim",
           _ARAC + r"(?:kla|la|le|yla|yle|\s+ile)(?:\s+[\w'’]+){0,4}\s+(?:gittim|geldim|döndüm|uçtum|seyahat ettim|yolculuk yaptım)",
           "Araca binmeme beyanı ile o araçla yolculuk anlatımı"),
    iliski(r"kahvaltı(?:mı|yı)?" + _ARA + r"(?:etmedim|yapmadım)",
           r"kahvaltı(?:mı|yı)?\s+(?:ettim|yaptım)",
           "Kahvaltı etmek ve kahvaltı yapmak aynı öğünü anlatabilir"),
    iliski(r"(?:yalnızdım|tek başımaydım|tek başıma geçirdim|yanımda kimse yoktu)",
           r"(?:birlikteydim|beraberdim|beraberdik|birlikteydik|yanımda\s+\w+\s+vardı|"
           r"(?:arkadaş|annem|babam|eşim|kardeşim)\w*(?:la|le)(?:\s+\w+){0,3}\s+"
           r"(?:oturdum|buluştum|yemek yedim|izledik|oturduk|gittik|yedik))",
           "Yalnızlık ve birlikte olma anlatımlarının aynı ana ait olup olmadığını kontrol edin"),
    iliski(_SEFER + r"(?:ü|i|u|yü|yu|ı|ünü|ini|unu)" + _ARA + r"(?:kaçırdım|kaçırdığım için)",
           _SEFER + r"(?:e|a|ya|ye|üne|ine|una|ü|i|u|yü|yu)"
           r"\s+(?:(?:son anda|zar zor|tam zamanında)\s+)?(?:yetiştim|bindim|kaçırmadım)",
           "Aynı sefer kastediliyorsa kaçırma ve yetişme anlatımları uyuşmayabilir"),
    iliski(r"kimseyle\s+(?:görüşmedim|buluşmadım)",
           r"(?:arkadaş|annem|babam|eşim|kardeşim)\w*(?:la|le)(?:\s+\w+){0,3}\s+"
           r"(?:buluştum|buluştuk|gittik|oturduk|görüştük)",
           "Kimseyle görüşmeme beyanı ile birlikte yapılan etkinlik"),
    iliski(r"(?:hiçbir şey yemeden|aç karnına)\s+evden çıktım",
           r"evden çıkmadan önce(?:\s+\w+){0,5}\s+(?:yedim|kahvaltı yaptım)",
           "Evden çıkmadan önce yemek yenip yenmediği"),
    iliski(r"evde\s+(?:hiç\s+)?kimse yoktu",
           r"(?:eşim|annem|babam|kardeşim|arkadaşım|oğlum|kızım)\s+evde\s+(?:uyuyordu|oturuyordu|çalışıyordu|vardı)",
           "Evin boş olduğu ve evde birinin bulunduğu anlatımları"),
)

_AKTARIM = re.compile(r'\b(?:dedi\w*|diye|söyledi\w*|sanıyordum|rüyamda|sanki|güya|başka|farklı|sonraki|önceki|sonra|sonradan|online|sanal|çevrimiçi)\b|["“”«»]')
_BOLUM = re.compile(r"[,;]|\b(?:ama|ancak|fakat|oysa)\b")
_SAHIP = re.compile(r"\b(?:\w+['’](?:n?in|n?ın|n?un|n?ün)|(?:anne|baba|kardeş|arkadaş|eş)(?:m|im|ım)(?:in|ın))\b")
_OMUR = re.compile(r"\b(?:hayatımda|ömrümde|hiçbir zaman)\b")


def _adaylar(cumle, saat_bul):
    metin = " ".join(kucult(cumle).split())
    if _AKTARIM.search(metin) or re.search(r"\b(?:değil|değildi|değilim)\b", metin):
        return
    onceki_gun = None
    for parca in _BOLUM.split(metin):
        kel = [k for k, _ in kelimeler_ekli(parca)]
        zaman = zaman_anahtari(zaman_kelimelerden(kel))
        # Gün bağlamı taşınabilir. Bir önceki yan cümlenin saatini devralma.
        if zaman and zaman[0]:
            onceki_gun = zaman[0]
        elif onceki_gun:
            zaman = (onceki_gun, zaman[1], zaman[2]) if zaman else (onceki_gun, None, None)
        saat = saat_bul(parca)
        if saat is not None:
            zaman = (zaman[:2] if zaman else (None, None)) + (saat,)
        for kural in KURALLAR:
            for ret, desen in ((True, kural.ret), (False, kural.dayanak)):
                m = desen.search(parca)
                if m:
                    nesne = m.groupdict().get("nesne")
                    sahip = tuple(_SAHIP.findall(parca.replace("’", "'"))) if nesne else ()
                    yield (kural.aciklama, nesne, sahip), ret, zaman, bool(_OMUR.search(parca))


def anlam_farklari(konusma, engel, kisi_anahtari, zaman_iliskisi, saat_bul, kapsanan):
    gruplar = defaultdict(lambda: ([], []))
    for satir in konusma:
        if engel(satir["cumle"]):
            continue
        for anahtar, ret, zaman, omur in _adaylar(satir["cumle"], saat_bul):
            grup = gruplar[kisi_anahtari(satir["konusmaci"]), anahtar]
            grup[int(ret)].append((satir, zaman, omur))

    for (_, (neden, _, _)), (olumlular, retler) in gruplar.items():
        for a, za, _ in olumlular:
            for b, zb, omur in retler:
                ilk, son = sorted((a, b), key=lambda s: s["sira"])
                cift = ilk["sira"], son["sira"]
                if cift[0] == cift[1] or cift in kapsanan:
                    continue
                uyum = zaman_iliskisi(za, zb)
                if not omur and (not uyum or (uyum == "belirsiz" and za != zb)):
                    continue
                kapsanan.add(cift)
                yield {"konusmaci": ilk["konusmaci"], "tur": "anlam",
                       "guc": "orta" if omur or uyum in ("eşit", "kapsar") else "düşük",
                       "gerekce": neden + (". Zaman belirtilmedi." if not omur and not za else "."),
                       "ifade_a": dict(ilk), "ifade_b": dict(son)}
