"""Anlamsal yapay zekâ katmanı (Gemini REST API — ek kütüphane gerektirmez).

Kural motorunun göremediği anlam düzeyindeki olası tutarsızlıkları (ör. "okula gittim / bu esnada
internet kafedeydim", "kola içiyordum / gazozun tadı güzeldi", "dışarıdaydım / dışarı çıkmadım")
ve dolaylı riskli ifadeleri bulmak için isteğe bağlı 2. katman olarak çalışır.

Güvenlik ve gizlilik:
  * API anahtarı koda yazılmaz; GEMINI_API_KEY ortam değişkeninden ya da proje klasöründeki
    .env dosyasından (.gitignore'da) okunur.
  * calistir.py --ai kullanıldığında metin gönderilmeden önce maskeleme.py'den geçer.
  * Çıktı delil değildir; "yalancı / dolandırıcı" hükmü vermez, insan incelemesine yardım eder.
"""
import json
import os
import urllib.error
import urllib.request

from celiski import konusmaci_rolu

VARSAYILAN_MODEL = "gemini-3.5-flash-lite"
API_TABAN = "https://generativelanguage.googleapis.com/v1beta/models"

SISTEM_TALIMATI = """\
Sen Türkçe konuşma dökümlerini inceleyen titiz, tarafsız bir analiz yardımcısısın.
Görevin, verilen numaralı konuşma satırlarında iki şeyi tespit etmektir:

1. OLASI TUTARSIZLIKLAR VE ÇAPRAZ İFADE FARKLARI:
   - KENDİ-İÇİ: Aynı konuşmacının ifadeleri arasında mantıksal, zamansal, mekânsal veya anlamsal
     çelişki varsa işaretle (ör. aynı anda iki farklı yerde olmak, "dışarı çıkmadım" deyip
     "kafedeydim" demek, "kola içiyordum" deyip aynı içecek için "gazozun tadı" demek).
     İkinci cümlede "aslında, pardon, yanlış söyledim" gibi kendi sözünü düzeltme işareti varsa
     etiketi "olası düzeltme", yoksa "olası tutarsızlık" yap.
   - DELİL / BULGU ↔ İFADE: Bir taraf maddi delil/bulgu (Kamera, PTS, HTS, Kriminal, Olay Yeri,
     Rapor) ve diğer taraf şüpheli veya tanık ise konum/alibi, eşkal, araç, silah ve kişi sayısı
     çelişkilerini özellikle tespit et ve etiketi "delil-ifade çelişkisi" yap.
   - GÖRGÜ TANIĞI ↔ ŞÜPHELİ: Bir konuşmacı tanık/görgü tanığı/mağdur/müşteki, diğeri
     şüpheli/sanık/zanlı ise şunları özellikle karşılaştır ve etiketi "tanık-şüpheli çelişkisi" yap:
       * Alibi / yer-zaman çelişkisi (tanık şüpheliyi saat X'te olay yerinde gördüğünü söylerken
         şüphelinin o saatte başka yerde olduğunu veya dışarı çıkmadığını söylemesi),
       * Eylem çelişkisi (tanığın anlattığı eylemi şüphelinin inkâr etmesi),
       * Eşkal / araç / silah / refakat çelişkisi (maske, silah/bıçak, araç, yalnızlık vs grup).
   - DUYUM UYARISI: "duyduğuma göre / bana söylediler / söylentilere göre" gibi ikinci el duyum
     ifadelerini yüksek güçlü çelişki sayma (en fazla "düşük").
   - ÇAPRAZ (TANIKLAR ARASI): İki farklı tanık (ör. tanık1 ve tanık2) AYNI olay, aynı kişi,
     aynı araç veya aynı an hakkında doğrudan çelişen olgusal detaylar veriyorsa (ör. kişi sayısı
     4 vs 2, araç türü araba vs motor, renk mavi vs siyah, maske/silah var vs yok) bunu da
     işaretle ve etiketi "çapraz beyan farkı" yap.
   - İki farklı konuşmacının KENDİ kişisel durumları farklı olabilir (ör. Ali "Evdeydim", Veli
     "Evde değildim / okuldaydım"). Bunlar farklı kişilerin kendi hâlleridir; KESİNLİKLE çelişki
     sayma. Yalnızca aynı ortak olay, kişi veya nesneye dair çelişen beyanları işaretle.
   - İki cümle mantıken BİRLİKTE DOĞRU olabiliyorsa (ör. sadece konu değiştirmek, farklı olaylar
     anlatmak, bir konuda başarılı olup başka bir konuda başarısız olmak) KESİNLİKLE çelişki sayma.
   - Emin değilsen veya zayıf/zorlama bir bağ kurman gerekiyorsa sus ve listeye ekleme.
   - Çelişki yoksa ASLA uydurma; boş liste döndür.
   - "Yalancı", "yalan söylüyor" gibi kesin yargı ifadeleri KULLANMA; yalnızca olgusal gerekçe yaz.

2. RİSKLİ KALIPLAR (dolandırıcılık / baskı / manipülasyon):
   - Otorite taklidi (polis/savcı/banka), acele ettirme, korkutma/tehdit, gizlilik isteme,
     şifre/kod/para/uzaktan erişim talebi, hattı kapatmama baskısı gibi riskli cümleleri işaretle.
   - "Bankamız asla şifre istemez" gibi koruyucu uyarıları ya da masum günlük cümleleri riskli
     sayma. Riskli cümle yoksa boş liste döndür.

Yanıtı YALNIZCA geçerli bir JSON nesnesi olarak, tam olarak şu şemada ver:
{
  "tutarsizliklar": [
    {
      "sira_a": 1,
      "sira_b": 2,
      "konusmaci": "Konuşmacı adı (çaprazsa 'Konuşmacı1 ↔ Konuşmacı2')",
      "etiket": "olası tutarsızlık | olası düzeltme | çapraz beyan farkı | tanık-şüpheli çelişkisi | delil-ifade çelişkisi",
      "guc": "yüksek | orta | düşük",
      "gerekce": "Kısa, nötr, somut Türkçe açıklama"
    }
  ],
  "riskler": [
    {
      "sira": 1,
      "konusmaci": "Konuşmacı adı",
      "seviye": "YÜKSEK | ORTA | DÜŞÜK",
      "kategori": "Kısa kalıp türü (ör. Otorite taklidi, Para/şifre/kod)",
      "neden": "Kısa, nötr, somut Türkçe açıklama"
    }
  ]
}
"""


def _env_dosyasindan_oku(anahtar, klasor=None):
    """Proje klasöründeki .env dosyasından basit ANAHTAR=DEGER satırını okur."""
    klasor = klasor or os.path.dirname(os.path.abspath(__file__))
    yol = os.path.join(klasor, ".env")
    if not os.path.isfile(yol):
        return None
    try:
        with open(yol, "r", encoding="utf-8") as f:
            for satir in f:
                satir = satir.strip()
                if not satir or satir.startswith("#") or "=" not in satir:
                    continue
                k, v = satir.split("=", 1)
                if k.strip() == anahtar:
                    return v.strip().strip('"').strip("'")
    except OSError:
        return None
    return None


def api_anahtari_bul(klasor=None):
    """Önce GEMINI_API_KEY ortam değişkenine, yoksa proje .env dosyasına bakar."""
    return os.environ.get("GEMINI_API_KEY") or _env_dosyasindan_oku("GEMINI_API_KEY", klasor)


def konusma_metni_hazirla(konusma):
    """konusma listesini modele gönderilecek numaralı metne çevirir."""
    return "\n".join(f"#{s['sira']} [{s['konusmaci']}]: {s['cumle']}" for s in konusma)


def _gemini_cagir(metin, api_anahtari, model=VARSAYILAN_MODEL, zaman_asimi=30):
    """Gemini REST API'sine tek bir generateContent isteği gönderir ve ham metni döndürür."""
    url = f"{API_TABAN}/{model}:generateContent?key={api_anahtari}"
    govde = {
        "system_instruction": {"parts": [{"text": SISTEM_TALIMATI}]},
        "contents": [{"role": "user", "parts": [{"text": metin}]}],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }
    veri = json.dumps(govde, ensure_ascii=False).encode("utf-8")
    istek = urllib.request.Request(
        url,
        data=veri,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            cevap = json.loads(yanit.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detay = ""
        try:
            detay = e.read().decode("utf-8", errors="ignore")[:240]
        except Exception:
            pass
        raise RuntimeError(f"Gemini API HTTP {e.code} hatası: {detay}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Gemini API bağlantı hatası: {e.reason}") from e

    adaylar = cevap.get("candidates") or []
    if not adaylar:
        raise RuntimeError("Gemini API boş yanıt döndürdü.")
    parcalar = (adaylar[0].get("content") or {}).get("parts") or []
    if not parcalar or "text" not in parcalar[0]:
        raise RuntimeError("Gemini API metin içeriği döndürmedi.")
    return parcalar[0]["text"]


def _json_coz(ham_metin):
    """Model yanıtından (varsa ```json ... ``` bloğunu soyarak) JSON sözlüğü çıkarır."""
    s = ham_metin.strip()
    if s.startswith("```"):
        satirlar = s.splitlines()
        if satirlar and satirlar[0].startswith("```"):
            satirlar = satirlar[1:]
        if satirlar and satirlar[-1].strip() == "```":
            satirlar = satirlar[:-1]
        s = "\n".join(satirlar).strip()
    veri = json.loads(s)
    if not isinstance(veri, dict):
        raise ValueError("Model yanıtı JSON nesnesi değil.")
    return veri


_GUC_SIRASI = {"düşük": 1, "orta": 2, "yüksek": 3}


def _gecerli_sonuca_cevir(veri, konusma, min_guc="orta", capraz_dahil=True):
    """Model JSON'unu güvenli, satır numaraları doğrulanmış proje biçimine çevirir."""
    esik = _GUC_SIRASI.get(min_guc, 2)
    satir_haritasi = {s["sira"]: s for s in konusma}
    tutarsizliklar = []
    gorulen_kayitlar = set()

    for t in veri.get("tutarsizliklar") or []:
        if not isinstance(t, dict):
            continue
        sa, sb = t.get("sira_a"), t.get("sira_b")
        if sa not in satir_haritasi or sb not in satir_haritasi or sa == sb:
            continue
        if sa > sb:
            sa, sb = sb, sa
        ifade_a, ifade_b = satir_haritasi[sa], satir_haritasi[sb]
        farkli_konusmaci = ifade_a["konusmaci"] != ifade_b["konusmaci"]
        if farkli_konusmaci and not capraz_dahil:
            continue
        if farkli_konusmaci:
            roller = {konusmaci_rolu(ifade_a["konusmaci"]), konusmaci_rolu(ifade_b["konusmaci"])}
            if "delil" in roller:
                etiket = "delil-ifade çelişkisi"
            elif roller == {"tanık", "şüpheli"}:
                etiket = "tanık-şüpheli çelişkisi"
            else:
                etiket = "çapraz beyan farkı"
            konusmaci = f"{ifade_a['konusmaci']} ↔ {ifade_b['konusmaci']}"
        else:
            etiket = str(t.get("etiket") or "olası tutarsızlık").strip().lower()
            if etiket not in ("olası tutarsızlık", "olası düzeltme"):
                etiket = "olası tutarsızlık"
            konusmaci = ifade_a["konusmaci"]
        guc = str(t.get("guc") or "orta").strip().lower()
        if guc not in ("yüksek", "orta", "düşük"):
            guc = "orta"
        if _GUC_SIRASI[guc] < esik:
            continue
        gerekce = str(t.get("gerekce") or "").strip()
        if not gerekce:
            continue
        anahtar = (sa, sb, gerekce.lower())
        if anahtar in gorulen_kayitlar:
            continue
        gorulen_kayitlar.add(anahtar)
        tutarsizliklar.append({
            "konusmaci": konusmaci,
            "ifade_a": ifade_a,
            "ifade_b": ifade_b,
            "etiket": etiket,
            "guc": guc,
            "gerekce": gerekce,
            "kaynak": "yapay_zeka",
        })

    riskler = []
    gorulen_risk = set()
    for r in veri.get("riskler") or []:
        if not isinstance(r, dict):
            continue
        sira = r.get("sira")
        if sira not in satir_haritasi or sira in gorulen_risk:
            continue
        gorulen_risk.add(sira)
        satir = satir_haritasi[sira]
        seviye = str(r.get("seviye") or "ORTA").strip().upper()
        if seviye not in ("YÜKSEK", "ORTA", "DÜŞÜK"):
            seviye = "ORTA"
        kategori = str(r.get("kategori") or "Anlamsal risk").strip()
        neden = str(r.get("neden") or "").strip()
        if not neden:
            continue
        riskler.append({
            "sira": sira,
            "konusmaci": satir["konusmaci"],
            "cumle": satir["cumle"],
            "seviye": seviye,
            "kategori": kategori,
            "neden": neden,
            "kaynak": "yapay_zeka",
        })

    return {"tutarsizliklar": tutarsizliklar, "riskler": riskler}


def anlamsal_analiz(konusma, api_anahtari=None, model=None, cagirici=None, min_guc="orta", capraz_dahil=True):
    """Konuşmayı Gemini API ile anlamsal olarak analiz eder.

    Dönüş: {'tutarsizliklar': [...], 'riskler': [...], 'model': '...'}
    min_guc: varsayılan 'orta' — 'düşük' güçteki zayıf/zorlama eşleşmeleri eler.
    capraz_dahil: varsayılan True — farklı konuşmacılar arası çapraz beyan farklarını kabul eder.
    cagirici: testlerde ağ çağrısı olmadan sahte yanıt vermek için isteğe bağlı fonksiyon.
    """
    if not konusma:
        return {"tutarsizliklar": [], "riskler": [], "model": model or VARSAYILAN_MODEL}

    secilen_model = model or os.environ.get("GEMINI_MODEL") or VARSAYILAN_MODEL
    if cagirici is None:
        anahtar = api_anahtari or api_anahtari_bul()
        if not anahtar:
            raise RuntimeError(
                "GEMINI_API_KEY bulunamadı. Yapay zekâ katmanını kullanmak için:\n"
                "  1) https://aistudio.google.com/apikey adresinden ücretsiz API anahtarı alın.\n"
                "  2) Proje klasöründe '.env' dosyası oluşturup içine şunu yazın:\n"
                "     GEMINI_API_KEY=buraya_anahtariniz"
            )
        ham = _gemini_cagir(konusma_metni_hazirla(konusma), anahtar, model=secilen_model)
    else:
        ham = cagirici(konusma_metni_hazirla(konusma))

    veri = _json_coz(ham)
    sonuc = _gecerli_sonuca_cevir(veri, konusma, min_guc=min_guc, capraz_dahil=capraz_dahil)
    sonuc["model"] = secilen_model
    return sonuc
