"""Anlamsal yapay zekâ katmanı (%100 Çevrimdışı Yerel LLM — ağa çıkmaz).

Saf Python standart kütüphanesiyle çalışır; ek Python paketi (`pip`) gerektirmez.

Çalışma ilkesi (`saglayici="yerel"`, `"ollama"` veya `"openai_uyumlu"`):
  * Yalnız yerel geri döngü adreslerine (`127.0.0.1`, `localhost`, `::1`) bağlanır;
    metin asla bilgisayarın dışına çıkmaz, bulut sağlayıcılar kapalıdır ve internet gerekmez.
  * Ollama (`/api/chat`) ve OpenAI-uyumlu yerel sunucularla (LM Studio, llama-server,
    vLLM vb. `/v1/chat/completions`) doğrudan çalışır.
  * Türkçe dil yapısını anlayan açık kaynaklı modeller önerilir: `gemma3:4b`, `qwen2.5:7b`,
    `qwen3:8b`, `llama3.1:8b`.

Çıktı delil değildir; "yalancı / dolandırıcı" hükmü vermez, insan incelemesine yardım eder.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from celiski import konusmaci_rolu
from morfoloji import cozumle as fiil_cozumle
from on_isleme import kelimelere_ayir, kucult
from zaman import KISIM_GUNLERI, goreliyi_sabitle, gun_esit, zaman_bul

VARSAYILAN_YEREL_MODEL = "gemma3:4b"
VARSAYILAN_OLLAMA_URL = "http://127.0.0.1:11434"
VARSAYILAN_NUM_CTX = 8192
MAKS_NUM_CTX = 16384
PARCA_MAKS_SATIR = 60
PARCA_ORTUSME = 12
PARCA_MAKS_KARAKTER = 9000
YEREL_HOSTLAR = frozenset({"127.0.0.1", "localhost", "::1"})
YEREL_SAGLAYICILAR = frozenset({"yerel", "ollama", "openai_uyumlu", "nli"})
TURKCE_MODEL_ONCELIGI = (
    "gemma3",
    "qwen3",
    "qwen2.5",
    "trendyol",
    "turkcell",
    "llama3.1",
    "llama3",
    "mistral",
    "gemma2",
)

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
     anlatmak, farklı zaman dilimlerinden bahsetmek, bir konuda başarılı olup başka bir konuda
     başarısız olmak) KESİNLİKLE çelişki sayma.
   - ÖRTÜK ANLAMSAL ÇELİŞKİLER: Sözcükler birebir zıt olmasa bile fiziksel veya mantıksal olarak
     birlikte doğru olamayan eylem/durum çelişkilerini yakala (ör. bir kabı/zarfı hiç açmadığını
     veya klasörü hiç görmediğini söyleyip içindekini incelemek; hiç yurt dışına çıkmadığını
     söyleyip yabancı bir şehirde bulunmak; bir dili/beceriyi hiç bilmediğini söyleyip o dilde
     görüşme yapmak; eşyanın bütün gün cebinde olduğunu söyleyip sabah başka yerde unutmak;
     biriyle hiç yüz yüze gelmediğini söyleyip aynı kafede karşılıklı oturmak).
   - TÜRKÇE DİL YAPISI DİKKAT NOKTALARI:
     * Koşul/varsayım kiplerini ("gitseydim, görseydim, eğer, şayet") gerçek olgu iddiası sanma.
     * Edilgen/etken çatı ve dolaylı anlatım farkını gözet ("imzalandı / tarafımdan imzalandı" vs
       "imzalamadım"; "duyduğuma göre" vs doğrudan görgü).
     * Devrik cümle, gizli özne ("Gittim, gördüm"), iyelik/yönelme/yokluk ekleri ("imzasız" vs
       "imzalayıp", "ofise" ≠ koşul "-se") ve göreli zaman zarflarına ("evvelsi gün", "üç gün önce",
       "gece yarısı" = 00:00, "öğlen" = 12:00, "geçen hafta sonu ⊇ geçen cumartesi") dikkat et.
     * Pekiştirici deyimleri ("tek kuruş almadım" = 0 TL) sayısal 1 birim sanma.
   - GÜÇ KALİBRASYONU: Yalnızca somut, kesin ve doğrudan mantıksal/fiziksel çelişkilerde "yüksek"
     veya "orta" ver. Yoruma dayalı, zayıf veya zorlama bağlantıları "orta"/"yüksek" yapma;
     emin değilsen HİÇ EKLEME.
   - KESİN ELEME KONTROLÜ (Aşağıdakilerin HİÇBİRİ çelişki DEĞİLDİR — boş liste döndür):
     1. FARKLI ZAMAN: Dün vs bugün, sabah vs akşam, geçen hafta vs bu hafta, geçen yıl vs bu yıl,
        eskiden yapılan alışkanlık vs şimdi bırakmış olmak ("eskiden içerdim" + "artık içmiyorum"),
        gelecek planı vs geçmiş/şimdi ("yapacağım" + "henüz yapmadım").
     2. FARKLI ÖZNE / KİŞİ / YÖN: Konuşmacı vs başka biri ("ben yaptım" + "babam yapmadı"),
        veya eylemin yönü farklı ("o beni aradı" + "ben onu aramadım").
     3. FARKLI NESNE / KONU / EYLEM: İki farklı nesne veya iki uyumlu eylem ("kapıyı kilitledim"
        + "pencereyi kilitlemedim", "buluşmadım" + "mesaj attım", "yardım ettim" + "para vermedim",
        "pişirmedim" + "servis ettim", "kızmadım" + "sitem ettim", "çay içerim" + "kahve içmem").
     4. KISMİ / BÜTÜN FARKI: Bir işin tamamını yapmamış olmak ama bir kısmını yapmış olmak
        ("ödevi bitirmedim" + "ilk sayfasını bitirdim", "romanın tamamını okumadım" + "özetine baktım").
     5. BELİRSİZ BAĞLAM / TAHMİN: "Galiba / sanırım" gibi tahminler, geniş zaman diliminde olumlu
        + dar dilimde olumsuz ("dün görüştüm" + "dün akşam görüşmedim"), ya da iki cümlenin birlikte
        doğru olabileceği makul bir açıklama varsa çelişki SAYMA.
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

DOGRULAMA_TALIMATI = """\
Sen Türkçe ifade çiftlerini tarafsız biçimde sınıflandıran bir mantık denetçisisin.
Verilen İfade A ve İfade B'yi şu üç sınıftan TAM OLARAK BİRİNE ayır:
- "celiski": A ve B aynı zaman, aynı kişi/özne ve aynı nesne/olay hakkında birbirini mantıken
  veya fiziksel olarak KESİN dışlıyor; ikisi aynı anda doğru olamaz.
  Dikkat: Sözcükler birebir zıt olmasa bile gerçek dünya / fiziksel kapsama çelişkileri "celiski"dir:
    * Bir kabı/nesneyi hiç açmadığını veya görmediğini söyleyip içindekini incelemek/kullanmak
    * Bir beceri/dili hiç bilmediğini veya yıllardır yapmadığını söyleyip aktif olarak yapmak
    * Hiç yurt dışına çıkmadığını söyleyip yabancı bir ülkede/şehirde bulunmuş olmak
    * Bir eşyanın bütün gün yanında/cebinde olduğunu söyleyip aynı gün başka yerde unutmuş olmak
    * Biriyle hiç yüz yüze gelmediğini söyleyip aynı mekânda karşılıklı oturmak
    * Bir olayın hiç olmadığını söyleyip aynı olayın gerçekleştiğini söylemek
- "tutarli": A ve B aynı anda doğru olabilir:
    * Farklı zaman dilimleri (dün vs bugün, geçen yıl vs bu yıl, eskiden vs artık, gelecek planı vs şimdi)
    * Farklı kişi/özne veya ters yön ("o beni aradı" vs "ben onu aramadım", "borç vermedim" vs "borç aldım")
    * Farklı nesne veya alt-nesne ("elektrik faturası" vs "su faturası", "ön kapı" vs "balkon kapısı")
    * Alternatif / uyumlu farklı eylem ("silmedim" + "arşive taşıdım", "satmadım" + "kiraya verdim", "kapatmadım" + "sessize aldım", "buluşmadım" + "telefonda konuştum")
    * Kısmi–bütün farkı ("tamamını yapmadım" + "ilk kısmını yaptım")
    * Genel alışkanlık vs tekil istisna ("normalde yapmam" + "dün yaptım")
- "belirsiz": Kesin çelişki demek için bağlam yetersiz:
    * Tahmin/olasılık ("galiba", "sanırım"), belirsiz özne ("O ...")
    * Geniş zaman diliminde iki farklı yer (saat belirtilmeden "öğleden sonra X'teydim / Y'deydim")
    * Bir mekânın alt bölümü olabilir ("ofisteydim" + "toplantı odasındaydım")
    * Makul bir ara senaryo mümkün ("kimseyle konuşmadım" + "sesli mesaj bırakmış"; "sinemaya gitmedim" + "evde/arkadaşlarla film izledik")

Örnekler:
1) A: "Kutu hiç açılmadı." | B: "Kutunun içindeki kabloları tek tek saydım."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Kutu açılmadan içindekiler sayılamaz; fiziksel olarak dışlayıcı.", "sinif": "celiski"}
2) A: "Hayatımda hiç ülke dışına çıkmadım." | B: "Üç yıl önce Berlin'de seminere katıldım."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Berlin yurt dışındadır; hiç yurt dışına çıkmamakla çelişir.", "sinif": "celiski"}
3) A: "Almanca tek kelime bilmem." | B: "Müşteriyle Almanca sözleşme görüşmesi yaptım."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Hiç bilmediği dilde görüşme yapmak mantıken çelişkilidir.", "sinif": "celiski"}
4) A: "Saat bütün gün kolumdaydı." | B: "Saatimi sabah banyoda bırakmışım."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Aynı eşya hem bütün gün kolunda hem sabah banyoda bırakılmış olamaz.", "sinif": "celiski"}
5) A: "Dosyayı silmedim." | B: "Dosyayı yedek klasörüne taşıdım."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Silmemek ile başka klasöre taşımak uyumlu farklı eylemlerdir.", "sinif": "tutarli"}
6) A: "Ödevi bitirmedim." | B: "Ödevin ilk iki sorusunu bitirdim."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Bütünün bitmemesi ile bir kısmının bitmesi uyumludur.", "sinif": "tutarli"}
7) A: "Elektrik faturasını ödemedim." | B: "Su faturasını ödedim."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": true, "neden": "Farklı nesneler (elektrik faturası vs su faturası).", "sinif": "tutarli"}
8) A: "Kardeşim sinemaya gitmedi." | B: "Ben sinemaya gittim."
   -> {"farkli_kisi_mi": true, "farkli_nesne_mi": false, "neden": "Farklı özneler (kardeşim vs ben).", "sinif": "tutarli"}
9) A: "Dün öğleden sonra bankadaydım." | B: "Dün öğleden sonra postanedeydim."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Saat verilmemiş; öğleden sonra iki farklı yere sırayla gidilmiş olabilir.", "sinif": "belirsiz"}
10) A: "Bu ay tiyatroya gitmedim." | B: "Geçen hafta arkadaşlarla oyun izledik."
   -> {"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Evde veya dijital platformda izlemiş olabilirler; bağlam yetersiz.", "sinif": "belirsiz"}

Yanıtı YALNIZCA şu JSON biçiminde ver (önce alanları doldur, sonra sınıfı seç):
{"farkli_kisi_mi": false, "farkli_nesne_mi": false, "neden": "Tek cümlelik net gerekçe", "sinif": "celiski | tutarli | belirsiz"}
"""

_KAPSAMLI_ZAMAN_RE = re.compile(
    r"\b(?:hiç|hiçbir|asla|hayatımda|hayatım\s+boyunca|ömrümde|henüz|hâlâ|hala|"
    r"şimdiye\s+kadar|bugüne\s+kadar|bütün\s+gün|tüm\s+gün|gün\s+boyu|"
    r"her\s+gün|her\s+akşam|her\s+sabah|her\s+zaman|hep|sürekli|aralıksız|"
    r"bir\s+kez\s+bile|tek\s+bir\s+kez)\b",
    re.IGNORECASE,
)
_TUM_GECMIS_ZAMAN_RE = re.compile(
    r"\b(?:hayatımda|hayatım\s+boyunca|ömrümde|şimdiye\s+kadar|bugüne\s+kadar|"
    r"hiçbir\s+zaman|yıllardır|aylardır|haftalardır|henüz|hâlâ|hala)\b",
    re.IGNORECASE,
)
_BUTUNLUK_RE = re.compile(
    r"\b(?:tamamını|tamamına|tamamından|hepsini|hepsine|tümünü|tümüne|"
    r"bütününü|bütününe|sonuna\s+kadar|bitirmedim|tamamlamadım|kapatmadım)\b",
    re.IGNORECASE,
)
_KISMILIK_RE = re.compile(
    r"\b(?:ilk\s+(?:[a-zçğıöşü]+|\d+)|giriş\s+bölüm\w*|yarısını|yarısına|"
    r"bir\s+kısmını|bir\s+bölümünü|birkaç|bazı|özet\w*|dakikasında|"
    r"taksit\w*|sayfasını|sorusunu|bölümünü|parçasını|"
    r"(?:arka|ön)\s+kapağ\w*|kapağ\w*|önsöz\w*|başlığ\w*|fragman\w*)\b",
    re.IGNORECASE,
)
# Yalın bütün olumsuz + kısmi nesne olumlusu (açık 'tamamını' olmadan) yalnızca kademeli
# tüketim/inceleme fiillerinde uyumludur. 'imzala', 'onayla', 'yırt', 'sil' gibi fiillerde
# ilk sayfayı yapmak bile yalın inkârla soruşturma açısından çelişebilir.
_KISMI_UYUMLU_FIIL_ANAHTARLARI = frozenset({
    "ok", "izl", "dinl", "incel", "bak", "yaz", "çöz", "gez", "temizl", "boy", "y", "iç",
})
_ALISKANLIK_RE = re.compile(
    r"\b(?:normalde|genellikle|genelde|çoğunlukla|çoğu\s+zaman|normal\s+şartlarda|kural\s+olarak)\b",
    re.IGNORECASE,
)
_TEKIL_OLAY_RE = re.compile(
    r"\b(?:dün|dünkü|geçen|o\s+(?:gün|gece|akşam|sabah)|bugün|"
    r"bu\s+(?:sabah|akşam|gece|sefer)|bir\s+kez|tek\s+sefer)\b",
    re.IGNORECASE,
)
_TAHMIN_BELIRSIZ_RE = re.compile(
    r"\b(?:sanırım|sanıyorum|sanırsam|galiba|belki|herhalde|zannedersem|zannediyorum|"
    r"muhtemelen|tahminen|tahminimce|olasılıkla|yanılmıyorsam|"
    r"hatırladığım\s+kadarıyla|emin\s+değilim|tam\s+hatırlamıyorum)\b",
    re.IGNORECASE,
)
_SIFIR_INKAR_RE = re.compile(
    r"\b(?:hiç|hiçbir|asla|kimse\w*|tek\s+(?:satır\w*|kelime\w*|kuruş\w*|harf\w*|bir))\b",
    re.IGNORECASE,
)
_PLAN_KARAR_RE = re.compile(
    r"\b(?:planla\w*|düşün(?:düm|üyordum|üyorum)|niyetlen\w*|karar\s+ver\w*|önce\s+.{0,40}söyledim)\b",
    re.IGNORECASE,
)
_VAZGECME_RE = re.compile(
    r"\b(?:vazgeç\w*|iptal\s+et\w*|fikrimi\s+değiştir\w*|caydım|caymış)\b",
    re.IGNORECASE,
)
_LOKATIF_EK_RE = re.compile(r"(?:da|de|ta|te)$")

# Farklı finansal kaynak koruması (hesaptan ≠ karttan)
_HESAPTAN_RE = re.compile(r"\bhesab(?:ınız|ımız|ım|ın)?(?:dan|den)\b", re.IGNORECASE)
_KARTTAN_RE = re.compile(r"\bkart(?:ınız|ımız|ım|ın)?(?:dan|den|tan|ten)\b", re.IGNORECASE)
_HESAP_KELIME_RE = re.compile(r"\bhesa[bp]\w*\b", re.IGNORECASE)
_KART_KELIME_RE = re.compile(r"\bkart\w*\b", re.IGNORECASE)

# Uyumlu farklı eylem / ters yön / derece nüansı çiftleri (biri diğerini mantıken dışlamaz)
_UYUMLU_EYLEM_CIFTLERI = (
    # Ters yönlü borç/ödünç: borç vermedim <-> borç aldım
    (
        re.compile(r"\b(?:bor[cç]|ödün[cç])\s+verme\w*\b", re.IGNORECASE),
        re.compile(r"\b(?:bor[cç]|ödün[cç])\s+al(?:dım|dık|dı|mış\w*)\b", re.IGNORECASE),
    ),
    (
        re.compile(r"\b(?:bor[cç]|ödün[cç])\s+alma\w*\b", re.IGNORECASE),
        re.compile(r"\b(?:bor[cç]|ödün[cç])\s+ver(?:dim|dik|di|miş\w*)\b", re.IGNORECASE),
    ),
    # Mülkiyet vs kullanım: satmadım / satın almadım <-> kiraya verdim / kiraladım
    (
        re.compile(r"\b(?:satın\s+alma\w*|satma(?:dım|dık|dı|mış\w*))\b", re.IGNORECASE),
        re.compile(r"\b(?:kiraya\s+ver(?:dim|dik|di|miş\w*)|kirala(?:dım|dık|dı|mış\w*))\b", re.IGNORECASE),
    ),
    # Cihazı kapatmama vs düşük-güç/sessiz/uyku modu
    (
        re.compile(r"\bkapatma(?:dım|dık|dı|mış\w*)\b", re.IGNORECASE),
        re.compile(r"\b(?:sessize|uyku\s+moduna|titreşime|bekleme\s+moduna|kısık\s+sese)\s+al(?:dım|dık|dı|mış\w*)\b", re.IGNORECASE),
    ),
    # Hazırlama/pişirme vs servis/dağıtım
    (
        re.compile(r"\bpişirme(?:dim|dik|di|miş\w*)\b", re.IGNORECASE),
        re.compile(r"\b(?:servis\s+et(?:tim|tik|ti)|dağıt(?:tım|tık|tı))\b", re.IGNORECASE),
    ),
    # Şiddet/derece nüansı: kızmadım / kavga etmedim / tartışmadım <-> sitem ettim / fikir ayrılığı / anlaşmazlık
    (
        re.compile(r"\b(?:kızma(?:dım|dık|dı)|kavga\s+etme(?:dim|dik|di)|tartışma(?:dım|dık|dı)|bağırma(?:dım|dık|dı))\b", re.IGNORECASE),
        re.compile(r"\b(?:sitem\s+et(?:tim|tik|ti)|fikir\s+ayrılığı\s+yaşa\w*|anlaşmazlık\s+yaşa\w*)\b", re.IGNORECASE),
    ),
    # Genel yardım/destek vs maddi/para vermeme (yardım yalnız para değildir)
    (
        re.compile(r"\b(?:yardım\s+et(?:tim|tik|ti|miş\w*)|destek\s+ol(?:dum|duk|du|muş\w*))\b", re.IGNORECASE),
        re.compile(r"\b(?:para|nakit|ücret|ödeme)\s+(?:verme|yapma|gönderme)\w*\b", re.IGNORECASE),
    ),
    # Olumlu tanıma vs güncel iletişim/görüşmeme ("X'i tanıyorum" + "X'le uzun zamandır görüşmüyorum")
    (
        re.compile(r"\btanı(?:yorum|rım|yordum|yoruz|rız)\b", re.IGNORECASE),
        re.compile(r"\b(?:görüş|konuş|buluş|haberleş|yazış)m(?:üyorum|uyorum|uyoruz|üyoruz|edim|adım|edik|adık)\b", re.IGNORECASE),
    ),
    # Farklı finansal mecra/varlık: evde/yanında nakit tutmama <-> bankada vadeli/vadesiz/mevduat hesabı olması
    (
        re.compile(r"\b(?:evde|evimde|yanımda|cebimde|üzerimde)\b.{0,35}\bnakit\b.{0,25}\b(?:tutmam|tutmu\w*|bulundurmam|bulundurmu\w*|taşımam|taşımu\w*|yok\w*)\b", re.IGNORECASE),
        re.compile(r"\b(?:bankada|vadeli|vadesiz|mevduat|yatırım)\b.{0,30}\bhesa[bp]\w*\b", re.IGNORECASE),
    ),
)

_DISLAYICI_DURUM_RE = re.compile(
    r"\b(?:yok\w*|değil\w*|hiç\w*|kimse\w*|asla|yalnız\w*|tek\s+başı\w*|kapalı\w*|bozuk\w*|küs\w*)\b",
    re.IGNORECASE,
)

_AYRIK_DILIMLER = frozenset({
    frozenset({"sabah", "öğlen"}),
    frozenset({"sabah", "öğle"}),
    frozenset({"sabah", "öğleden sonra"}),
    frozenset({"sabah", "akşamüstü"}),
    frozenset({"sabah", "akşam"}),
    frozenset({"sabah", "gece"}),
    frozenset({"öğlen", "akşam"}),
    frozenset({"öğle", "akşam"}),
    frozenset({"öğlen", "gece"}),
    frozenset({"öğle", "gece"}),
    frozenset({"öğleden sonra", "gece"}),
})


_ESKIDENVS_RE = re.compile(r"\b(?:eskiden|önceden|geçmişte|bir\s+zamanlar|evvelce)\b", re.IGNORECASE)
_ARTIK_RE = re.compile(r"\b(?:artık|bıraktım|bırakmıştım|şimdi|şu\s+an|bundan\s+sonra)\b", re.IGNORECASE)
_NIYET_RE = re.compile(r"\b(?:düşünüyorum|planlıyorum|niyetindeyim|istiyorum|hedefliyorum)\b", re.IGNORECASE)
_GELECEK_IPUCU_RE = re.compile(r"\b(?:yarın|gelecek\s+(?:hafta|ay|yıl)|[a-zçğıöşü]+(?:acak|ecek)(?:mış|miş)?)\b", re.IGNORECASE)
_GECMIS_IPUCU_RE = re.compile(r"\b(?:dün|dünkü|geçen|önceki|evvelsi)\b", re.IGNORECASE)
_BU_DILIM_RE = re.compile(r"\bbu\s+(?:sabah|öğlen|öğle|akşam|gece)\b", re.IGNORECASE)
_DOGRUDAN_ALINTI_RE = re.compile(r'["“”\'‘’][^"“”\'‘’]{2,}["“”\'‘’]\s*(?:dedi|demiş|söyledi|söylemiş|diye)\b', re.IGNORECASE)
_DOLAYLI_AKTARMA_NLI_RE = re.compile(
    r"\b[a-zçğıöşü]{3,}(?:[dt][ıiuü][gğ]|[ae]c[ae][gğ])(?:ım|im|um|üm|ın|in|un|ün|ı|i|u|ü|ımız|imiz|ınız|iniz|ları|leri)(?:n?[ıiuü])?\s+"
    r"(?:.{0,35}\s+)?(?:raporla(?:dı|mış|yor)|iddia\s+et(?:ti|miş|mekte)|iddia\s+ediyor|"
    r"öne\s+sür(?:dü|müş|üyor)|ileri\s+sür(?:dü|müş|üyor)|"
    r"söyle(?:di|miş|yor)|yaz(?:dı|mış|ıyor)|belirt(?:ti|miş|iyor)|bildir(?:di|miş|iyor)|"
    r"ifade\s+et(?:ti|miş)|aktar(?:dı|mış|ıyor)|kaydet(?:ti|miş)|anlat(?:tı|mış|ıyor)|"
    r"dedi|demiş|diyor)(?:lar|ler)?\b",
    re.IGNORECASE,
)

_DURAK_KELIMELER = frozenset({
    "ben", "sen", "o", "biz", "siz", "onlar", "beni", "seni", "onu", "bana", "sana", "ona",
    "benim", "senin", "onun", "bizim", "kendi", "kendim", "ve", "veya", "ya", "da", "de",
    "ama", "fakat", "ancak", "ile", "için", "gibi", "kadar", "çok", "az", "bir", "bu", "şu",
    "dün", "dünkü", "bugün", "yarın", "sabah", "öğlen", "öğle", "akşam", "gece", "geçen",
    "önceki", "hafta", "ay", "yıl", "sene", "gün", "saat", "hiç", "asla", "hep", "her",
    "bütün", "tüm", "henüz", "artık", "hala", "hâlâ", "yine", "tekrar", "biraz", "tam",
    "kez", "kere", "defa", "iki", "üç", "dört", "beş",
})


def _ana_fiil_bul(cumle):
    """Cümledeki son çekimli fiili (ana yüklem) morfoloji.cozumle ile döndürür."""
    kelimeler = kelimelere_ayir(cumle or "")
    for i in range(len(kelimeler) - 1, -1, -1):
        coz = fiil_cozumle(kelimeler[i])
        if coz:
            return coz, i, kelimeler
    return None, -1, kelimeler


def _zamanlar_kesin_ayrik_mi(cumle_a, cumle_b, ifade_tarihi_a=None, ifade_tarihi_b=None):
    """İki cümlenin kesinlikle örtüşmeyen farklı zaman dilimlerinden bahsedip bahsetmediğini denetler.

    Evrensel/kapsayıcı zaman belirteci ('hiç', 'asla', 'bütün gün', 'henüz' vb.) varsa False döner;
    ancak 'eskiden ↔ artık' alışkanlık değişimi ve 'gelecek planı ↔ geçmiş/henüz değil' çiftleri
    ayrı kurallarla güvenli biçimde elenir. ifade_tarihi verilirse göreli günler takvim gününe sabitlenir.
    """
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    # 1. Geçmiş alışkanlık vs şimdiki durum ("eskiden içerdim" + "artık içmiyorum")
    if (_ESKIDENVS_RE.search(ka) and _ARTIK_RE.search(kb)) or (_ESKIDENVS_RE.search(kb) and _ARTIK_RE.search(ka)):
        return True

    # 2. Gelecek planı/niyet/yarın vs geçmiş veya "henüz yapmadım"
    fa, _, _ = _ana_fiil_bul(cumle_a)
    fb, _, _ = _ana_fiil_bul(cumle_b)
    niyet_a = bool(_NIYET_RE.search(ka) or _GELECEK_IPUCU_RE.search(ka)) or (fa is not None and fa.get("zaman") == "gelecek")
    niyet_b = bool(_NIYET_RE.search(kb) or _GELECEK_IPUCU_RE.search(kb)) or (fb is not None and fb.get("zaman") == "gelecek")
    if niyet_a != niyet_b:
        diger_k = kb if niyet_a else ka
        diger_f = fb if niyet_a else fa
        niyet_k = ka if niyet_a else kb
        if ("henüz" in diger_k and diger_f and not diger_f.get("olumlu")) or (
            _GECMIS_IPUCU_RE.search(diger_k) and not _GECMIS_IPUCU_RE.search(niyet_k)
        ):
            return True

    tum_gecmis = bool(_TUM_GECMIS_ZAMAN_RE.search(ka) or _TUM_GECMIS_ZAMAN_RE.search(kb))

    za, zb = zaman_bul(cumle_a or ""), zaman_bul(cumle_b or "")
    ga, gb = za.get("gun"), zb.get("gun")
    if ga is None and _BU_DILIM_RE.search(ka):
        ga = ("göreli", 0)
    if gb is None and _BU_DILIM_RE.search(kb):
        gb = ("göreli", 0)
    if ga is not None and ifade_tarihi_a:
        ga = goreliyi_sabitle((ga, None, None), ifade_tarihi_a)[0]
    if gb is not None and ifade_tarihi_b:
        gb = goreliyi_sabitle((gb, None, None), ifade_tarihi_b)[0]

    if ga and gb and not tum_gecmis:
        if ga[0] == gb[0] and ga[1] != gb[1]:
            if ga[0] in ("göreli", "hafta", "ay", "yıl", "gün adı", "takvim", "tarih"):
                return True
        if {ga[0], gb[0]} == {"takvim", "tarih"} and not gun_esit(ga, gb):
            return True
        # "dün/bugün" vs "geçen hafta/ay/yıl"
        if {ga[0], gb[0]} <= {"göreli", "hafta", "ay", "yıl"} and ga[0] != gb[0]:
            gecen_var = (ga[0] in ("hafta", "ay", "yıl") and ga[1] < 0) or (gb[0] in ("hafta", "ay", "yıl") and gb[1] < 0)
            if gecen_var:
                return True
        # "hafta sonu / hafta içi" vs gün adı (ör. hafta sonu ≠ cuma, hafta içi ≠ pazar)
        if {ga[0], gb[0]} <= {"hafta kısmı", "gün adı", "hafta günü"} and "hafta kısmı" in (ga[0], gb[0]):
            kisim_g = ga if ga[0] == "hafta kısmı" else gb
            gun_g = gb if ga[0] == "hafta kısmı" else ga
            kisim_ad = kisim_g[1][0]
            if gun_g[0] == "gün adı":
                gun_idx = gun_g[1]
            elif gun_g[0] == "hafta günü":
                gun_idx = gun_g[1][1]
            else:
                gun_idx = None
            if gun_idx is not None and gun_idx not in KISIM_GUNLERI.get(kisim_ad, set()):
                return True

    if _KAPSAMLI_ZAMAN_RE.search(ka) or _KAPSAMLI_ZAMAN_RE.search(kb):
        return False

    # Aynı gün veya en az bir cümlede gün belirtilmemişse saat / gün dilimi ayrıklığına bak
    if ga == gb or ga is None or gb is None:
        sa, sb = za.get("saat"), zb.get("saat")
        ara_a = za.get("aralik")
        ara_b = zb.get("aralik")
        if sa is not None and sb is not None and not ara_a and not ara_b:
            if abs(sa - sb) > 0.25 + 1e-6:  # 15 dk'dan fazla fark
                return True
        da = za["dilim"][0] if za.get("dilim") else None
        db = zb["dilim"][0] if zb.get("dilim") else None
        if da and db and frozenset({da, db}) in _AYRIK_DILIMLER:
            return True
    return False


def _parca_butun_uyumlu_mu(cumle_a, cumle_b):
    """'Tamamını ...-madım' + 'ilk kısmını ...-dım' veya yalın olumsuz + aynı fiilin kısmi nesnesi."""
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    fa, _, _ = _ana_fiil_bul(cumle_a)
    fb, _, _ = _ana_fiil_bul(cumle_b)

    def _kontrol(butun_k, butun_f, parca_k, parca_f):
        if not _KISMILIK_RE.search(parca_k):
            return False
        if _BUTUNLUK_RE.search(parca_k):
            return False
        if _SIFIR_INKAR_RE.search(butun_k):
            return False
        butun_olumsuz = (butun_f is not None and not butun_f.get("olumlu")) or bool(
            re.search(r"\b(?:değil\w*|yok\w*)\b", butun_k)
        )
        parca_olumlu = parca_f is None or bool(parca_f.get("olumlu"))
        if not (butun_olumsuz and parca_olumlu):
            return False
        # Açık bütünlük belirteci ("tamamını", "bitirmedim"...) varsa doğrudan uyumlu
        if _BUTUNLUK_RE.search(butun_k):
            return True
        # Yalın bütün olumsuz + aynı fiille açık kısım olumlusu yalnız kademeli tüketim/inceleme fiillerinde
        # ("Kitabı okumadım" + "Kitabın arka kapağını okudum"); 'imzalamadım/ilk sayfasını imzaladım' elenmez.
        if (
            butun_f is not None
            and parca_f is not None
            and butun_f.get("anahtar") == parca_f.get("anahtar")
            and butun_f.get("anahtar") in _KISMI_UYUMLU_FIIL_ANAHTARLARI
            and not _KISMILIK_RE.search(butun_k)
        ):
            return True
        return False

    return _kontrol(ka, fa, kb, fb) or _kontrol(kb, fb, ka, fa)


def _aliskanlik_vs_istisna_mi(cumle_a, cumle_b):
    """'Normalde gece geç yatmam' + 'Dün gece geç yattım' gibi genel alışkanlık vs tekil istisna."""
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")

    def _kontrol(alis_k, tekil_k):
        if not _ALISKANLIK_RE.search(alis_k) or _SIFIR_INKAR_RE.search(alis_k):
            return False
        return bool(_TEKIL_OLAY_RE.search(tekil_k))

    return _kontrol(ka, kb) or _kontrol(kb, ka)


def _baglam_yetersiz_mi(cumle_a, cumle_b, ifade_tarihi_a=None, ifade_tarihi_b=None):
    """Tahmin/belirsizlik, belirsiz 'O' zamiri öznesi veya olumlu-geniş/olumsuz-dar zaman çiftini eler."""
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    if _TAHMIN_BELIRSIZ_RE.search(ka) or _TAHMIN_BELIRSIZ_RE.search(kb):
        return True
    fa, _, kela = _ana_fiil_bul(cumle_a)
    fb, _, kelb = _ana_fiil_bul(cumle_b)
    if fa and fb:
        # Belirsiz 3. kişi zamiri özne: "O dün ... getirmedi." / "O dün ... getirdi."
        if (
            fa.get("kisi", "").startswith("3")
            and fb.get("kisi", "").startswith("3")
            and kela and kelb
            and kela[0] in ("o", "onlar")
            and kelb[0] in ("o", "onlar")
        ):
            return True
        # Olumlu geniş zaman + olumsuz dar zaman ("Dün Mert'le görüştüm" / "Dün akşam Mert'le görüşmedim")
        if fa["anahtar"] == fb["anahtar"] and fa["olumlu"] != fb["olumlu"]:
            za, zb = zaman_bul(cumle_a or ""), zaman_bul(cumle_b or "")
            ga, gb = za.get("gun"), zb.get("gun")
            if ga is not None and ifade_tarihi_a:
                ga = goreliyi_sabitle((ga, None, None), ifade_tarihi_a)[0]
            if gb is not None and ifade_tarihi_b:
                gb = goreliyi_sabitle((gb, None, None), ifade_tarihi_b)[0]
            if ga and gun_esit(ga, gb):
                ol_z, om_z, om_k = (za, zb, kb) if fa["olumlu"] else (zb, za, ka)
                if (
                    ol_z.get("dilim") is None
                    and ol_z.get("saat") is None
                    and (om_z.get("dilim") is not None or om_z.get("saat") is not None)
                    and not _KAPSAMLI_ZAMAN_RE.search(om_k)
                ):
                    return True
    return False


def _plan_ve_vazgecme_mi(cumle_a, cumle_b):
    """'Evden çıkmayı planladım' + 'Yağmur başlayınca vazgeçip evde kaldım' gibi plan/vazgeçme çiftleri."""
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    return bool(
        (_PLAN_KARAR_RE.search(ka) and _VAZGECME_RE.search(kb))
        or (_PLAN_KARAR_RE.search(kb) and _VAZGECME_RE.search(ka))
    )


def _uyumlu_farkli_eylem_veya_kaynak_mi(cumle_a, cumle_b):
    """Ters yönlü alma-verme, satma-kiralama, kapatmama-uyku/sessiz mod, derece nüansı ve hesap≠kart farkını eler."""
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    # 1. Farklı finansal kaynak: biri yalnız hesaptan, diğeri yalnız karttan bahsediyor
    if (_HESAPTAN_RE.search(ka) and not _KART_KELIME_RE.search(ka) and _KARTTAN_RE.search(kb) and not _HESAP_KELIME_RE.search(kb)) or (
        _HESAPTAN_RE.search(kb) and not _KART_KELIME_RE.search(kb) and _KARTTAN_RE.search(ka) and not _HESAP_KELIME_RE.search(ka)
    ):
        return True
    # 2. Birbirini dışlamayan uyumlu eylem / yön / derece çiftleri
    for re_a, re_b in _UYUMLU_EYLEM_CIFTLERI:
        if (re_a.search(ka) and re_b.search(kb)) or (re_a.search(kb) and re_b.search(ka)):
            return True
    return False


def _ilgisiz_farkli_ozne_cifti_mi(cumle_a, cumle_b):
    """Biri 1. kişi diğeri 3. kişi (ek-fiil olmayan eylem) olumlu, dışlayıcı belirteçsiz ve ortak içerik kelimesi olmayan ilgisiz çiftleri eler."""
    fa, ia, kela = _ana_fiil_bul(cumle_a)
    fb, ib, kelb = _ana_fiil_bul(cumle_b)
    if not fa or not fb:
        return False
    if not (fa.get("olumlu") and fb.get("olumlu")):
        return False
    kisi_a, kisi_b = fa.get("kisi", ""), fb.get("kisi", "")
    if kisi_a.startswith("1") and kisi_b.startswith("3"):
        ucuncu_f = fb
    elif kisi_b.startswith("1") and kisi_a.startswith("3"):
        ucuncu_f = fa
    else:
        return False
    # Ek-fiilli ad/sıfat yüklemlerini ("güzeldi", "sıcaktı") 3. kişi ayrı eylem sanma
    if ucuncu_f.get("zaman") == "geçmiş":
        return False
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    if _DISLAYICI_DURUM_RE.search(ka) or _DISLAYICI_DURUM_RE.search(kb):
        return False
    icerik_a = {w[:4] for idx, w in enumerate(kela) if idx != ia and len(w) >= 3 and w not in _DURAK_KELIMELER}
    icerik_b = {w[:4] for idx, w in enumerate(kelb) if idx != ib and len(w) >= 3 and w not in _DURAK_KELIMELER}
    return bool(icerik_a and icerik_b and icerik_a.isdisjoint(icerik_b))


_IRONI_MECAZ_RE = re.compile(
    r"\b(?:tabii\s+canım|güya|sözde|mecazen|şaka\s+yap\w*|şakasına|"
    r"yorgunluktan\s+öld\w*|gülmekten\s+öld\w*|meraktan\s+öld\w*|açlıktan\s+öld\w*|"
    r"bin\s+kere|milyon\s+kere|dünyalar\s+kadar|kafayı\s+yed\w*|gözüm\s+döndü|"
    r"elini\s+sallasan|taş\s+gibi|ağzım\s+açık\s+kaldı)\b",
    re.IGNORECASE,
)

_FINANSAL_HUKUKI_MECRALAR = (
    ("vergi", re.compile(r"\bvergi\w*\b")),
    ("kredi_karti", re.compile(r"\bkredi\s+kart\w*\b")),
    ("kira", re.compile(r"\bkira\w*\b")),
    ("icra", re.compile(r"\bicra\w*\b")),
    ("ceza_davasi", re.compile(r"\bceza\s+dava\w*\b")),
    ("hukuk_davasi", re.compile(r"\b(?:hukuk|boşanma|tazminat|iş)\s+dava\w*\b")),
    ("elden_nakit", re.compile(r"\b(?:elden|nakit)\b")),
    ("banka_havale", re.compile(r"\b(?:havale|eft|fast|iban|banka\s+transfer\w*)\b")),
    ("cek_senet", re.compile(r"\b(?:çek|senet|sened)\w*\b")),
    ("on_protokol", re.compile(r"\b(?:ön\s+protokol|teklif\s+mektub\w*|niyet\s+mektub\w*|taslak)\b")),
    ("resmi_sozlesme", re.compile(r"\b(?:resm[iî]\s+sözleşme|noter\s+sözleşme\w*|kesin\s+sözleşme)\b")),
)

_BIRINCI_TEKIL_SAHIS_RE = re.compile(
    r"\b(?:ben|benim|bana|bende|benden)\b|\b\w+(?:yd[ıiuü]m|[dt][ıiuü]m|yorum|mıyorum|miyorum|muyorum|müyorum|madım|medim)\b"
)
_ORTAK_OLAY_IPUCU_RE = re.compile(
    r"\b(?:şüpheli|sanık|fail|kamera|kayıt|hts|pts|rapor|bıçak|silah|tabanca|maske|plaka|kasa|araç|araba|motosiklet|kapı|tutar|lira|tl|dolar|euro|kişi)\w*\b"
)


def _ironi_veya_mecaz_mi(cumle_a, cumle_b):
    """İroni, abartı veya deyimsel/mecaz ifadeleri olgusal NLI çelişkisi sanmaktan korur."""
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    return bool(_IRONI_MECAZ_RE.search(ka) or _IRONI_MECAZ_RE.search(kb))


def _farkli_finansal_hukuki_mecra_mi(cumle_a, cumle_b):
    """İki cümle açıkça farklı hukuki/finansal mecralardan bahsediyorsa (ör. vergi borcu vs kredi kartı borcu,
    elden ödeme vs havale/EFT, ön protokol vs resmî sözleşme) False Positive'i eler."""
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    if _GENEL_KISI_RE.search(ka) or _GENEL_KISI_RE.search(kb):
        return False
    ma = {ad for ad, rx in _FINANSAL_HUKUKI_MECRALAR if rx.search(ka)}
    mb = {ad for ad, rx in _FINANSAL_HUKUKI_MECRALAR if rx.search(kb)}
    if ma and mb and ma.isdisjoint(mb):
        return True
    return False


_GOZLEM_VEYA_UCUNCU_NESNE_RE = re.compile(
    r"\b(?:onu|ona|onun|ondan|onları|kendisini|şahsı|adamı|kadını|gördüm|görmedim|tanıdım|duydum|yakaladım)\b"
)


def _capraz_kisisel_durum_mu(cumle_a, cumle_b):
    """Farklı konuşmacılar arasında iki taraf da sadece 1. tekil şahısla kendi kişisel durumunu
    anlatıyorsa ('Ben evdeydim' vs 'Ben okuldaydım') ve 3. kişi gözlemi ya da ortak olay/kişi/nesne yoksa eler."""
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    if not (_BIRINCI_TEKIL_SAHIS_RE.search(ka) and _BIRINCI_TEKIL_SAHIS_RE.search(kb)):
        return False
    # Bir taraf başkasını gördüğünü / tanıdığını anlatıyorsa (Tanık ↔ Şüpheli alibi) eleme
    if _GOZLEM_VEYA_UCUNCU_NESNE_RE.search(ka) or _GOZLEM_VEYA_UCUNCU_NESNE_RE.search(kb):
        return False
    # İki tarafta da ortak özel ad veya ortak olay/delil unsuru varsa eleme
    oz_a, oz_b = _ozel_isim_nesneleri(cumle_a), _ozel_isim_nesneleri(cumle_b)
    if oz_a and oz_b and (oz_a & oz_b):
        return False
    if _ORTAK_OLAY_IPUCU_RE.search(ka) and _ORTAK_OLAY_IPUCU_RE.search(kb):
        return False
    return True


def _deterministik_elensin_mi(cumle_a, cumle_b, farkli_konusmaci=False, ifade_tarihi_a=None, ifade_tarihi_b=None):
    """Soru, alıntı, ayrık zaman, farklı özne/nesne, parça-bütün, alışkanlık-istisna, plan-vazgeçme,
    uyumlu eylem, ironi/mecaz, farklı finansal/hukuki mecra, ilgisiz çift ve bağlam yetersizliğini eler."""
    if (cumle_a or "").rstrip().endswith("?") or (cumle_b or "").rstrip().endswith("?"):
        return True
    if _DOGRUDAN_ALINTI_RE.search(cumle_a or "") or _DOGRUDAN_ALINTI_RE.search(cumle_b or ""):
        return True
    if _DOLAYLI_AKTARMA_NLI_RE.search(kucult(cumle_a or "")) or _DOLAYLI_AKTARMA_NLI_RE.search(kucult(cumle_b or "")):
        return True
    if _ironi_veya_mecaz_mi(cumle_a, cumle_b):
        return True
    if _farkli_finansal_hukuki_mecra_mi(cumle_a, cumle_b):
        return True
    if _zamanlar_kesin_ayrik_mi(cumle_a, cumle_b, ifade_tarihi_a=ifade_tarihi_a, ifade_tarihi_b=ifade_tarihi_b):
        return True
    if farkli_konusmaci:
        if _capraz_kisisel_durum_mu(cumle_a, cumle_b):
            return True
    else:
        if _ayni_fiil_farkli_ozne_veya_nesne_mi(cumle_a, cumle_b):
            return True
        if _parca_butun_uyumlu_mu(cumle_a, cumle_b):
            return True
        if _aliskanlik_vs_istisna_mi(cumle_a, cumle_b):
            return True
        if _plan_ve_vazgecme_mi(cumle_a, cumle_b):
            return True
        if _uyumlu_farkli_eylem_veya_kaynak_mi(cumle_a, cumle_b):
            return True
        if _ilgisiz_farkli_ozne_cifti_mi(cumle_a, cumle_b):
            return True
        if _baglam_yetersiz_mi(cumle_a, cumle_b, ifade_tarihi_a=ifade_tarihi_a, ifade_tarihi_b=ifade_tarihi_b):
            return True
    return False


_OZEL_ISIM_NESNE_RE = re.compile(
    r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})['’](?:y?[ıiuü]|y?[ae]|l[ae]|n?[ıiuü]n)\b"
)
_GENEL_KISI_RE = re.compile(r"\b(?:kimse\w*|herkes\w*|hiçbir\s+kişi\w*)\b", re.IGNORECASE)


def _ozel_isim_nesneleri(cumle):
    """Cümledeki yer/yön (lokatif/ablatif) olmayan kesme işaretli özel ad köklerini çıkarır (ör. Ahmet'i -> ahmet)."""
    return {kucult(m.group(1)) for m in _OZEL_ISIM_NESNE_RE.finditer(cumle or "")}


def _ayni_fiil_farkli_ozne_veya_nesne_mi(cumle_a, cumle_b):
    """Aynı fiil köküne ve zıt kutba sahip iki cümlede açık özne (kişi) veya nesne farkını yakalar."""
    fa, ia, kela = _ana_fiil_bul(cumle_a)
    fb, ib, kelb = _ana_fiil_bul(cumle_b)
    if not fa or not fb:
        return False
    if fa["anahtar"] != fb["anahtar"] or fa["olumlu"] == fb["olumlu"]:
        return False
    # 1. Dilbilgisel kişi uyumsuzluğu (1. kişi vs 3. kişi -> farklı özneler)
    kisi_a, kisi_b = fa.get("kisi", ""), fb.get("kisi", "")
    if (kisi_a.startswith("1") and kisi_b.startswith("3")) or (kisi_b.startswith("1") and kisi_a.startswith("3")):
        return True
    # 1b. İki cümlede de ayrık özel isim nesnesi varsa ("Ahmet'i tanıyorum" vs "Mehmet'i hiç tanımıyorum")
    ka, kb = kucult(cumle_a or ""), kucult(cumle_b or "")
    oz_a, oz_b = _ozel_isim_nesneleri(cumle_a), _ozel_isim_nesneleri(cumle_b)
    if oz_a and oz_b and oz_a.isdisjoint(oz_b) and not _GENEL_KISI_RE.search(ka) and not _GENEL_KISI_RE.search(kb):
        return True
    # 2. Aynı kişi, aynı fiil, zıt kutup, evrensel inkâr yok -> içerik/nesne kelimeleri tamamen ayrık mı?
    if _KAPSAMLI_ZAMAN_RE.search(ka) or _KAPSAMLI_ZAMAN_RE.search(kb):
        return False
    icerik_a = {w[:4] for idx, w in enumerate(kela) if idx != ia and len(w) >= 3 and w not in _DURAK_KELIMELER}
    icerik_b = {w[:4] for idx, w in enumerate(kelb) if idx != ib and len(w) >= 3 and w not in _DURAK_KELIMELER}
    if icerik_a and icerik_b and icerik_a.isdisjoint(icerik_b):
        return True
    # Ortak lokatif zarf ("kahvaltıda", "parkta", "toplantıda") dışında kalan nesneler tamamen ayrık mı?
    nesne_a = {w[:4] for idx, w in enumerate(kela) if idx != ia and len(w) >= 3 and w not in _DURAK_KELIMELER and not _LOKATIF_EK_RE.search(w)}
    nesne_b = {w[:4] for idx, w in enumerate(kelb) if idx != ib and len(w) >= 3 and w not in _DURAK_KELIMELER and not _LOKATIF_EK_RE.search(w)}
    if nesne_a and nesne_b and nesne_a.isdisjoint(nesne_b):
        return True
    # Aynı baş-isim ama farklı tamlayan/niteleyici ("dış kapıyı" vs "balkon kapısını", "elektrik faturası" vs "su faturası")
    ortak = icerik_a & icerik_b
    if ortak:
        for idx_a, wa in enumerate(kela):
            if idx_a == ia or idx_a == 0 or wa in _DURAK_KELIMELER or wa[:4] not in ortak:
                continue
            nit_a = kela[idx_a - 1]
            if len(nit_a) < 2 or nit_a in _DURAK_KELIMELER or nit_a.isdigit():
                continue
            for idx_b, wb in enumerate(kelb):
                if idx_b == ib or idx_b == 0 or wb in _DURAK_KELIMELER or wb[:4] != wa[:4]:
                    continue
                nit_b = kelb[idx_b - 1]
                if len(nit_b) < 2 or nit_b in _DURAK_KELIMELER or nit_b.isdigit():
                    continue
                if nit_a[:4] != nit_b[:4]:
                    return True
        # 3. kişi öznede yalın unvan/isim ("Müdür ...") vs tamlamalı unvan ("Muhasebe müdürü ...")
        if kisi_a.startswith("3") and kisi_b.startswith("3") and kela and kelb:
            if (
                kela[0] not in _DURAK_KELIMELER
                and len(kelb) >= 2
                and kelb[1][:4] == kela[0][:4]
                and kelb[0] not in _DURAK_KELIMELER
                and len(kelb[0]) >= 3
            ) or (
                kelb[0] not in _DURAK_KELIMELER
                and len(kela) >= 2
                and kela[1][:4] == kelb[0][:4]
                and kela[0] not in _DURAK_KELIMELER
                and len(kela[0]) >= 3
            ):
                return True
    return False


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


def _ayar_bul(adlar, klasor=None):
    """Verilen ortam değişkeni / .env anahtarlarından ilk dolu değeri döndürür."""
    for ad in adlar:
        deger = os.environ.get(ad) or _env_dosyasindan_oku(ad, klasor)
        if deger:
            return deger.strip()
    return None


def _yerel_adres_dogrula(url):
    """Çevrimdışı yerel LLM adresinin yalnızca bu bilgisayara (loopback) işaret ettiğini doğrular."""
    temiz = (url or VARSAYILAN_OLLAMA_URL).strip().rstrip("/")
    if not temiz.startswith(("http://", "https://")):
        if "://" in temiz:
            raise ValueError(
                f"Çevrimdışı yerel LLM güvenlik sınırı: yalnız http:// veya https:// şemasına izin verilir: '{url}'"
            )
        temiz = "http://" + temiz
    parca = urllib.parse.urlparse(temiz)
    if parca.scheme not in ("http", "https"):
        raise ValueError(
            f"Çevrimdışı yerel LLM güvenlik sınırı: yalnız http:// veya https:// şemasına izin verilir: '{url}'"
        )
    if parca.username is not None or parca.password is not None:
        raise ValueError(
            f"Çevrimdışı yerel LLM güvenlik sınırı: adres içinde kullanıcı bilgisi kabul edilmez: '{url}'"
        )
    host = (parca.hostname or "").lower()
    if host not in YEREL_HOSTLAR:
        raise ValueError(
            f"Çevrimdışı yerel LLM güvenlik sınırı: yalnız yerel adreslere (127.0.0.1, localhost, ::1) "
            f"izin verilir; verilen adres reddedildi: '{url}'"
        )
    try:
        port = parca.port
    except ValueError as e:
        raise ValueError(f"Çevrimdışı yerel LLM güvenlik sınırı: geçersiz port numarası: '{url}'") from e
    if port is not None and not (1 <= port <= 65535):
        raise ValueError(f"Çevrimdışı yerel LLM güvenlik sınırı: geçersiz port numarası: '{url}'")
    return temiz


def _openai_uyumlu_mu(url, saglayici=None):
    """Verilen yerel adres/sağlayıcının OpenAI `/v1/chat/completions` protokolü kullanıp kullanmadığı."""
    if saglayici == "openai_uyumlu":
        return True
    if saglayici == "ollama":
        return False
    parca = urllib.parse.urlparse(url)
    yol = (parca.path or "").rstrip("/")
    return yol.endswith("/v1") or "/v1/" in (yol + "/")


def _turkce_model_sec(modeller):
    """Yüklü yerel modeller arasından Türkçe dil yapısında en güçlü adayı seçer."""
    if not modeller:
        return None
    for on_ek in TURKCE_MODEL_ONCELIGI:
        for ad in modeller:
            if on_ek in ad.lower():
                return ad
    return modeller[0]


def yerel_modelleri_listele(yerel_url=None, zaman_asimi=2):
    """Yerel çevrimdışı LLM sunucusundaki yüklü modelleri listeler (ağa çıkmaz).

    Dönüş: {'hazir': bool, 'url': str, 'protokol': 'ollama'|'openai_uyumlu',
            'modeller': [...], 'onerilen_model': str|None, 'hata': str|None}
    """
    ham_url = yerel_url or _ayar_bul(("YEREL_LLM_URL", "OLLAMA_HOST")) or VARSAYILAN_OLLAMA_URL
    try:
        taban = _yerel_adres_dogrula(ham_url)
    except ValueError as e:
        return {
            "hazir": False,
            "url": ham_url,
            "protokol": "ollama",
            "modeller": [],
            "onerilen_model": None,
            "hata": str(e),
        }

    openai_modu = _openai_uyumlu_mu(taban)
    uc = f"{taban}/models" if openai_modu and taban.endswith("/v1") else (
        f"{taban}/v1/models" if openai_modu else f"{taban}/api/tags"
    )
    istek = urllib.request.Request(uc, method="GET")
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            veri = json.loads(yanit.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as e:
        return {
            "hazir": False,
            "url": taban,
            "protokol": "openai_uyumlu" if openai_modu else "ollama",
            "modeller": [],
            "onerilen_model": None,
            "hata": str(e),
        }

    if openai_modu:
        modeller = [m["id"] for m in (veri.get("data") or []) if isinstance(m, dict) and m.get("id")]
    else:
        modeller = [m["name"] for m in (veri.get("models") or []) if isinstance(m, dict) and m.get("name")]

    return {
        "hazir": True,
        "url": taban,
        "protokol": "openai_uyumlu" if openai_modu else "ollama",
        "modeller": modeller,
        "onerilen_model": _turkce_model_sec(modeller),
        "hata": None,
    }


def _num_ctx_hesapla(metin, num_ctx=None):
    """Ollama bağlam penceresini (options.num_ctx) metin uzunluğuna göre güvenli biçimde belirler."""
    if num_ctx is not None:
        return max(2048, int(num_ctx))
    # Türkçe metinde ~2.2 karakter ≈ 1 token; sistem talimatı + girdi + JSON yanıt payı
    tahmini_token = int((len(SISTEM_TALIMATI) + len(metin)) / 2.2) + 1536
    if tahmini_token <= VARSAYILAN_NUM_CTX:
        return VARSAYILAN_NUM_CTX
    return min(MAKS_NUM_CTX, max(VARSAYILAN_NUM_CTX, ((tahmini_token + 1023) // 1024) * 1024))


def _ollama_cagir(
    metin,
    model=VARSAYILAN_YEREL_MODEL,
    yerel_url=None,
    zaman_asimi=120,
    num_ctx=None,
    sistem_talimati=SISTEM_TALIMATI,
    num_predict=1024,
):
    """Yerel Ollama sunucusunun `/api/chat` ucunu saf Python ile çevrimdışı çağırır."""
    taban = _yerel_adres_dogrula(yerel_url or VARSAYILAN_OLLAMA_URL)
    url = f"{taban}/api/chat"
    govde = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.0,
            "repeat_penalty": 1.1,
            "num_predict": num_predict,
            "num_ctx": _num_ctx_hesapla(metin, num_ctx=num_ctx),
        },
        "messages": [
            {"role": "system", "content": sistem_talimati},
            {"role": "user", "content": metin},
        ],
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
        if e.code == 404:
            raise RuntimeError(
                f"Yerel Ollama modeli bulunamadı: '{model}'. İndirmek için terminalde çalıştırın:\n"
                f"  ollama pull {model}"
            ) from e
        raise RuntimeError(f"Yerel Ollama HTTP {e.code} hatası: {detay}") from e
    except (urllib.error.URLError, OSError) as e:
        raise RuntimeError(
            f"Çevrimdışı yerel LLM sunucusuna ({taban}) bağlanılamadı.\n"
            f"  1) Ollama kurulu değilse: https://ollama.com adresinden kurun.\n"
            f"  2) Türkçe model indirin: ollama pull {model}\n"
            f"  3) Ollama servisinin açık olduğundan emin olun (ollama serve)."
        ) from e

    icerik = (cevap.get("message") or {}).get("content")
    if not icerik:
        raise RuntimeError("Yerel Ollama boş yanıt döndürdü.")
    return icerik


def _openai_uyumlu_yerel_cagir(
    metin,
    model=VARSAYILAN_YEREL_MODEL,
    yerel_url=None,
    zaman_asimi=120,
    sistem_talimati=SISTEM_TALIMATI,
):
    """OpenAI-uyumlu yerel sunucuyu (LM Studio, llama-server vb.) saf Python ile çevrimdışı çağırır."""
    taban = _yerel_adres_dogrula(yerel_url or "http://127.0.0.1:1234/v1")
    url = f"{taban}/chat/completions" if taban.endswith("/v1") else f"{taban}/v1/chat/completions"
    govde = {
        "model": model,
        "temperature": 0.0,
        "messages": [
            {"role": "system", "content": sistem_talimati},
            {"role": "user", "content": metin},
        ],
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
        raise RuntimeError(f"Yerel LLM HTTP {e.code} hatası: {detay}") from e
    except (urllib.error.URLError, OSError) as e:
        raise RuntimeError(
            f"Çevrimdışı yerel LLM sunucusuna ({taban}) bağlanılamadı ({e}). "
            f"LM Studio / llama-server sunucusunun yerel portta açık olduğundan emin olun."
        ) from e

    secenekler = cevap.get("choices") or []
    if not secenekler:
        raise RuntimeError("Yerel LLM boş yanıt döndürdü.")
    icerik = (secenekler[0].get("message") or {}).get("content")
    if not icerik:
        raise RuntimeError("Yerel LLM metin içeriği döndürmedi.")
    return icerik


def konusma_metni_hazirla(konusma):
    """konusma listesini modele gönderilecek numaralı metne çevirir."""
    return "\n".join(f"#{s['sira']} [{s['konusmaci']}]: {s['cumle']}" for s in konusma)


def konusma_parcala(
    konusma,
    maks_satir=PARCA_MAKS_SATIR,
    ortusme=PARCA_ORTUSME,
    maks_karakter=PARCA_MAKS_KARAKTER,
):
    """Uzun tutanakları satır ve karakter sınırına göre örtüşmeli (overlap) parçalara böler.

    Kısa konuşmalar tek parça halinde döner; her parça orijinal `#sira` numaralarını korur.
    """
    if not konusma:
        return []
    if len(konusma) <= maks_satir and len(konusma_metni_hazirla(konusma)) <= maks_karakter:
        return [list(konusma)]

    satir_uzunluk = [
        len(f"#{s['sira']} [{s['konusmaci']}]: {s['cumle']}") + 1
        for s in konusma
    ]
    parcalar = []
    bas = 0
    n = len(konusma)
    etkin_ortusme = max(0, min(ortusme, max(0, maks_satir - 1)))

    while bas < n:
        son = bas
        karakter = 0
        while son < n and (son - bas) < maks_satir:
            ek = satir_uzunluk[son]
            if son > bas and (karakter + ek) > maks_karakter:
                break
            karakter += ek
            son += 1
        if son == bas:
            son = bas + 1
        parcalar.append(konusma[bas:son])
        if son >= n:
            break
        yeni_bas = max(bas + 1, son - etkin_ortusme)
        bas = yeni_bas
    return parcalar


_RISK_SIRASI = {"DÜŞÜK": 1, "ORTA": 2, "YÜKSEK": 3}


def _parca_sonuclarini_birlestir(parca_sonuclari):
    """Birden fazla parçadan dönen AI bulgularını satır çiftine / satıra göre tekilleştirip birleştirir."""
    tut_harita = {}
    tut_sirasi = []
    risk_harita = {}
    risk_sirasi = []

    for ps in parca_sonuclari:
        for t in ps.get("tutarsizliklar") or []:
            sa = t["ifade_a"]["sira"]
            sb = t["ifade_b"]["sira"]
            anahtar = (min(sa, sb), max(sa, sb), t["etiket"])
            if anahtar not in tut_harita:
                tut_harita[anahtar] = t
                tut_sirasi.append(anahtar)
            else:
                mevcut = tut_harita[anahtar]
                if (_GUC_SIRASI.get(t["guc"], 0), len(t["gerekce"])) > (
                    _GUC_SIRASI.get(mevcut["guc"], 0),
                    len(mevcut["gerekce"]),
                ):
                    tut_harita[anahtar] = t

        for r in ps.get("riskler") or []:
            sira = r["sira"]
            if sira not in risk_harita:
                risk_harita[sira] = r
                risk_sirasi.append(sira)
            else:
                mevcut = risk_harita[sira]
                if (_RISK_SIRASI.get(r["seviye"], 0), len(r["neden"])) > (
                    _RISK_SIRASI.get(mevcut["seviye"], 0),
                    len(mevcut["neden"]),
                ):
                    risk_harita[sira] = r

    return {
        "tutarsizliklar": [tut_harita[k] for k in tut_sirasi],
        "riskler": [risk_harita[k] for k in risk_sirasi],
    }


def _json_coz(ham_metin):
    """Model yanıtından (<think> blokları, ```json``` çitleri veya ön/son metni soyarak) JSON sözlüğü çıkarır."""
    s = re.sub(r"<think>.*?</think>", "", ham_metin or "", flags=re.DOTALL | re.IGNORECASE).strip()
    if s.startswith("```"):
        satirlar = s.splitlines()
        if satirlar and satirlar[0].startswith("```"):
            satirlar = satirlar[1:]
        if satirlar and satirlar[-1].strip() == "```":
            satirlar = satirlar[:-1]
        s = "\n".join(satirlar).strip()
    try:
        veri = json.loads(s)
    except json.JSONDecodeError:
        bas = s.find("{")
        son = s.rfind("}")
        if bas == -1 or son == -1 or son <= bas:
            raise
        veri = json.loads(s[bas:son + 1])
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
        if _deterministik_elensin_mi(
            ifade_a["cumle"],
            ifade_b["cumle"],
            farkli_konusmaci=farkli_konusmaci,
            ifade_tarihi_a=ifade_a.get("ifade_tarihi"),
            ifade_tarihi_b=ifade_b.get("ifade_tarihi"),
        ):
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


def _adayi_dogrula(aday, dogrulama_fn):
    """2. aşama tarafsız NLI doğrulaması: yalnız 'celiski' sınıfını onaylar, tutarlı/belirsizi eler."""
    ia, ib = aday["ifade_a"], aday["ifade_b"]
    sorgu = (
        f"İfade A (#{ia['sira']} [{ia['konusmaci']}]): {ia['cumle']}\n"
        f"İfade B (#{ib['sira']} [{ib['konusmaci']}]): {ib['cumle']}\n\n"
        "Bu iki ifadeyi sınıflandır: celiski, tutarli veya belirsiz."
    )
    try:
        ham = dogrulama_fn(sorgu)
        veri = _json_coz(ham)
    except Exception:
        return True
    # Statik test sunucusu doğrulama şeması döndürmediyse mevcut adayı koru
    if "sinif" not in veri and "karar" not in veri and "birlikte_dogru_olabilir" not in veri:
        return True
    if "sinif" in veri:
        if veri.get("farkli_kisi_mi") is True or veri.get("farkli_nesne_mi") is True:
            return False
        sinif = kucult(str(veri.get("sinif") or "").strip())
        return sinif in ("celiski", "çelişki")
    birlikte_dogru = veri.get("birlikte_dogru_olabilir")
    karar = kucult(str(veri.get("karar") or "").strip())
    if isinstance(birlikte_dogru, bool) and birlikte_dogru:
        return False
    if karar in ("reddet", "hayir", "hayır", "celiski_degil", "çelişki değil"):
        return False
    return karar == "onayla" or birlikte_dogru is False


def anlamsal_analiz(
    konusma,
    model=None,
    cagirici=None,
    min_guc="orta",
    capraz_dahil=None,
    saglayici=None,
    yerel_url=None,
    num_ctx=None,
    parca_maks_satir=PARCA_MAKS_SATIR,
    parca_ortusme=PARCA_ORTUSME,
    parca_maks_karakter=PARCA_MAKS_KARAKTER,
    dogrula=None,
    dogrulama_cagirici=None,
    nli_esik=None,
    nli_min_yon=None,
):
    """Konuşmayı %100 çevrimdışı yerel LLM (Ollama / OpenAI-uyumlu localhost) veya NLI cross-encoder ile analiz eder.

    saglayici:
      - 'yerel' (varsayılan) / 'ollama' / 'openai_uyumlu': Tamamen çevrimdışı, yalnız localhost.
      - 'nli': Çevrimdışı NLI cross-encoder (`nli_katmani.py`).
      - Bulut veya dış ağ sağlayıcıları gizlilik sınırı gereği reddedilir.

    Uzun tutanaklar `konusma_parcala` ile örtüşmeli parçalara bölünür ve sonuçlar tekilleştirilir.

    Dönüş: {'tutarsizliklar': [...], 'riskler': [...], 'model': '...', 'saglayici': '...',
            'cevrimdisi': True, 'parca_sayisi': int}
    """
    secilen_saglayici = (
        saglayici
        or _ayar_bul(("YEREL_LLM_SAGLAYICI", "LLM_SAGLAYICI"))
        or "yerel"
    ).strip().lower()
    if secilen_saglayici not in YEREL_SAGLAYICILAR:
        raise ValueError(
            f"Çevrimdışı güvenlik sınırı: yalnızca yerel sağlayıcılar "
            f"('yerel', 'ollama', 'openai_uyumlu', 'nli') desteklenir; '{secilen_saglayici}' reddedildi."
        )

    if secilen_saglayici == "nli":
        from nli_katmani import VARSAYILAN_ESIK_ORTA, VARSAYILAN_MIN_YON_ESIK, nli_analiz

        return nli_analiz(
            konusma,
            model=model,
            min_guc=min_guc,
            capraz_dahil=False if capraz_dahil is None else bool(capraz_dahil),
            esik_orta=VARSAYILAN_ESIK_ORTA if nli_esik is None else float(nli_esik),
            min_yon_esik=VARSAYILAN_MIN_YON_ESIK if nli_min_yon is None else float(nli_min_yon),
            puanlayici=cagirici,
        )

    if capraz_dahil is None:
        capraz_dahil = True

    if not konusma:
        return {
            "tutarsizliklar": [],
            "riskler": [],
            "model": model or VARSAYILAN_YEREL_MODEL,
            "saglayici": secilen_saglayici,
            "cevrimdisi": True,
            "parca_sayisi": 0,
        }

    parcalar = konusma_parcala(
        konusma,
        maks_satir=parca_maks_satir,
        ortusme=parca_ortusme,
        maks_karakter=parca_maks_karakter,
    )

    dogrulama_fn = None
    if cagirici is not None:
        secilen_model = model or VARSAYILAN_YEREL_MODEL
        istek_fn = cagirici
        if dogrulama_cagirici is not None:
            dogrulama_fn = dogrulama_cagirici
        elif dogrula is True:
            dogrulama_fn = cagirici
    else:
        hedef_url = yerel_url or _ayar_bul(("YEREL_LLM_URL", "OLLAMA_HOST")) or VARSAYILAN_OLLAMA_URL
        secilen_model = model or _ayar_bul(("YEREL_LLM_MODEL", "OLLAMA_MODEL"))
        if not secilen_model:
            bilgi = yerel_modelleri_listele(hedef_url)
            secilen_model = bilgi.get("onerilen_model") or VARSAYILAN_YEREL_MODEL
        if _openai_uyumlu_mu(hedef_url, secilen_saglayici):
            istek_fn = lambda m: _openai_uyumlu_yerel_cagir(m, model=secilen_model, yerel_url=hedef_url)
            if dogrula is not False:
                dogrulama_fn = dogrulama_cagirici or (
                    lambda m: _openai_uyumlu_yerel_cagir(
                        m, model=secilen_model, yerel_url=hedef_url, sistem_talimati=DOGRULAMA_TALIMATI
                    )
                )
        else:
            istek_fn = lambda m: _ollama_cagir(m, model=secilen_model, yerel_url=hedef_url, num_ctx=num_ctx)
            if dogrula is not False:
                dogrulama_fn = dogrulama_cagirici or (
                    lambda m: _ollama_cagir(
                        m,
                        model=secilen_model,
                        yerel_url=hedef_url,
                        num_ctx=num_ctx,
                        sistem_talimati=DOGRULAMA_TALIMATI,
                        num_predict=384,
                    )
                )

    # Odaklı ikili çift modu: tek konuşmacılı 2 cümlede (capraz_dahil=False) önce deterministik
    # kalkanlar çalışır; elenmezse 4B modelin dikkati çok-görevli tutanak şemasına dağılmadan
    # doğrudan 3-sınıflı (celiski / tutarli / belirsiz) mantık denetçisiyle sınıflandırılır.
    if (
        cagirici is None
        and dogrulama_fn is not None
        and not capraz_dahil
        and len(parcalar) == 1
        and len(parcalar[0]) == 2
        and parcalar[0][0]["konusmaci"] == parcalar[0][1]["konusmaci"]
    ):
        ia, ib = parcalar[0][0], parcalar[0][1]
        tutarsizliklar = []
        if not _deterministik_elensin_mi(
            ia["cumle"],
            ib["cumle"],
            farkli_konusmaci=False,
            ifade_tarihi_a=ia.get("ifade_tarihi"),
            ifade_tarihi_b=ib.get("ifade_tarihi"),
        ):
            sorgu = (
                f"İfade A (#{ia['sira']} [{ia['konusmaci']}]): {ia['cumle']}\n"
                f"İfade B (#{ib['sira']} [{ib['konusmaci']}]): {ib['cumle']}\n\n"
                "Bu iki ifadeyi sınıflandır: celiski, tutarli veya belirsiz."
            )
            ham = dogrulama_fn(sorgu)
            veri = _json_coz(ham)
            sinif = kucult(str(veri.get("sinif") or "").strip())
            farkli_kisi = veri.get("farkli_kisi_mi") is True
            farkli_nesne = veri.get("farkli_nesne_mi") is True
            if sinif in ("celiski", "çelişki") and not farkli_kisi and not farkli_nesne:
                gerekce = str(veri.get("neden") or "İki ifade mantıken veya fiziksel olarak çelişiyor.").strip()
                tutarsizliklar.append({
                    "konusmaci": ia["konusmaci"],
                    "ifade_a": ia,
                    "ifade_b": ib,
                    "etiket": "olası tutarsızlık",
                    "guc": "yüksek",
                    "gerekce": gerekce,
                    "kaynak": "yapay_zeka",
                })
        return {
            "tutarsizliklar": tutarsizliklar,
            "riskler": [],
            "model": secilen_model,
            "saglayici": secilen_saglayici,
            "cevrimdisi": True,
            "parca_sayisi": 1,
        }

    parca_sonuclari = []
    for parca in parcalar:
        ham = istek_fn(konusma_metni_hazirla(parca))
        veri = _json_coz(ham)
        parca_sonuclari.append(
            _gecerli_sonuca_cevir(veri, parca, min_guc=min_guc, capraz_dahil=capraz_dahil)
        )

    if len(parca_sonuclari) == 1:
        sonuc = parca_sonuclari[0]
    else:
        sonuc = _parca_sonuclarini_birlestir(parca_sonuclari)

    if dogrulama_fn is not None and sonuc.get("tutarsizliklar"):
        sonuc["tutarsizliklar"] = [
            aday for aday in sonuc["tutarsizliklar"] if _adayi_dogrula(aday, dogrulama_fn)
        ]

    sonuc["model"] = secilen_model
    sonuc["saglayici"] = secilen_saglayici
    sonuc["cevrimdisi"] = True
    sonuc["parca_sayisi"] = len(parcalar)
    return sonuc
