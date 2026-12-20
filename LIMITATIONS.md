# Sınırlar (LIMITATIONS — v2.1 + Çevrimdışı Yerel LLM & NLI)

Bu araç bir **soruşturma inceleme yardımcısıdır**. Ne yapamadığını bilmek, ne yaptığını bilmek kadar önemlidir.

## Ne değildir

- **Yalan dedektörü değildir.** Olası tutarsızlık yalan anlamına gelmez. İnsanlar yanlış
  hatırlar, sözünü düzeltir, aynı şeyi farklı anlatır. Dürüst insanlar da çelişir.
- **Dolandırıcılık tespit aracı değildir.** Riskli kalıp listesi yalnızca sık görülen sözleri
  arar. Kalıp bulunmaması güvenli olduğu anlamına gelmez. Kalıp bulunması da suç veya
  dolandırıcılık olduğu anlamına gelmez.
- **Delil üretmez.** Çıktı bir insanın neye bakması gerektiğini gösterir. Nihai değerlendirme
  her zaman soruşturmacıya aittir.
- **"Eşleşme gücü" bir olasılık değildir.** YÜKSEK, ORTA ve DÜŞÜK yalnız kuralın kaç koşulunun
  tuttuğunu gösterir. Kalibre edilmemiştir; yüzde olarak okunmamalıdır.

## Teknik sınırlar (v2.1 + Çevrimdışı Yerel LLM & NLI)

- **Serbest anlamı (açık dünya bilgisi) kural motoru sınırlı görür.** Kural motoru eş anlamlı
  fiil/durum listeleri, `anlam_kurallari.py` ve `bilgi_tabani.json` sembolik ön koşul tablosuyla
  güçlendirilmiştir; ancak tamamen farklı ifadelerle kurulan örtük çelişkiler yalnızca kural
  motoruyla kaçabilir.
- **İsteğe bağlı çevrimdışı yerel LLM katmanı (`--ai-yerel`) sınırları:**
  * Yalnızca bu bilgisayarda çalışan yerel sunuculara (`127.0.0.1`, `localhost`, `::1` — Ollama
    veya LM Studio / llama-server) bağlanır; bulut sağlayıcılar gizlilik sınırı gereği kapalıdır.
  * Küçük yerel modeller (ör. 4B parametre) zaman zaman zorlama bağlantılar veya yanlış alarmlar
    üretebilir; bu nedenle varsayılan güç eşiği `min_guc="orta"` tutulur ve çıktılar insan
    denetimine sunulur.
  * Uzun tutanaklar örtüşmeli parçalara (`60` satır / `9000` karakter) bölünerek işlenir; çok uzak
    iki parça arasındaki örtük çelişkiler (ör. 1. satır ile 150. satır arası) yerel LLM
    parçalamasında kaçabilir (kural motoru tüm tutanağı birlikte taramaya devam eder).
- **İsteğe bağlı çevrimdışı NLI cross-encoder katmanı (`--ai-nli`) sınırları:**
  * Opsiyonel `torch`, `transformers`, `sentencepiece` ve `protobuf` paketlerini gerektirir; saf Python
    çekirdeğine dış bağımlılık eklemez.
  * Varsayılan model (`MoritzLaurer/mDeBERTa-v3-base-mnli-xnli`) yerel önbelleğe bir kez indirildikten
    sonra tamamen çevrimdışı (CPU/GPU) çalışır; metinler hiçbir zaman dış ağa gönderilmez.
  * Simetrik puanlama ve deterministik kalkanlara rağmen açık dünya bilgisi veya çok adımlı çıkarım
    gerektiren bazı örtük çelişkileri (ör. *"İngilizce bilmem"* ↔ *"İngilizce pazarlık yaptım"*,
    *"Dosyayı görmedim"* ↔ *"Dosyanın son sayfasını inceledim"*) kaçırabilir.
  * `boru_hatti.py`, `calistir.py --ai-nli` ve web arayüzü varsayılan olarak aynı konuşmacı içi
    çiftleri tarar (`capraz_dahil=False`); `--ai-nli-capraz` (veya web arayüzündeki *Çapraz NLI*
    seçeneği) ile kontrollü çapraz konuşmacı taraması açılabilir. 500+ satırlık tutanaklarda
    ters-indeks aday seçici ve mini-batch çıkarım ile $O(N^2)$ patlama önlenir; ancak aday tavanı
    dışında kalan çok uzak ve ortak terimi olmayan cümle çiftleri NLI'ye girmeyebilir.
- **Morfolojik çözümleyici sözlüksüzdür.** Geniş zaman, tek başına `-mış`, geçmiş, şimdiki,
  gelecek, `-malı/-meli` gereklilik, yeterlilik, `-madan/-meden` ve `-(y)ıp/-(y)ip` ulaçları,
  edilgen-etken eşleşmesi ve ettirgen farkındalığı (`ettirgen_mi`) desteklenir; ancak düzensiz
  birleşik deyimler ve çok nadir çekim istisnaları hâlâ sınırlıdır.
- **Özne / zamir çözümleme 2 cümlelik pencereyle sınırlıdır (v2.1).** Aynı konuşmacının son iki
  cümlesinde tekil kişi adı (`O / Onu / Ona / Onun / Kendisi`), iki kişi adı sonrası çoğul
  (`İkisini de / Onları`), sıralı (`İlki / İkincisi / Diğeri`) ve kısmi eleme zamirleri çözümlenir.
  Gerçekten belirsiz tekil zamirler yanlış eşlemeyi önlemek için otomatik bağlanmaz; web arayüzünde
  ve HTML raporda **Belirsiz Zamir Uyarıları** olarak şeffaf biçimde raporlanır.
- **Zaman devri, satırlar arası miras ve göreli tarihler:** `# Tarih: YYYY-AA-GG` başlığı
  verilmezse `"dün"` ile `"pazartesi"` gibi göreli ve mutlak tarihler eşleştirilemez. Aynı
  konuşmacının ardışık satırlarında `"ertesi sabah"`, `"aynı gece"`, `"bir önceki gün"` gibi
  göreli bağlantılar önceki satırdan zaman mirası alır; ancak çok kopuk/tarihsiz metinlerde
  zaman bağı kurulamaz.
- **Belge biçimleri:** `.txt`, `.docx` (Word), UYAP `.udf` ve **metin katmanlı `.pdf`** doğrudan
  saf Python ile okunur (varsa opsiyonel `pypdf` kullanılır). **Taranmış görüntü (OCR gerektiren)
  PDF dosyaları** doğrudan okunmaz; açık uyarı verir ve önce metne/OCR'a çevrilmeleri gerekir.
  Metin içindeki temel OCR rakam/mojibake/ASCII Türkçe bozulmaları (`ocr_ve_ascii_norm`) analiz
  sırasında otomatik onarılır ve raporda şeffaf biçimde listelenir.
- **Kişisel veri maskeleme sınırları:** IBAN, kart no (Luhn), TCKN (kontrol haneli), telefon,
  e-posta, plaka, açık adres ve kullanıcı tarafından verilen kişi adları (`[KİŞİ]`) maskelenir.
  Yazıyla söylenen numaralar ("sıfır beş yüz elli beş…") ve serbest biçimli lakaplar otomatik
  maskelenmez.
- **Risk modülü (`risk.py`):** Bağlamı sınırlı görür; genel dolandırıcılık/baskı kalıplarına dayanır
  ve soruşturma çelişki motorunun ikincil bir çıktısıdır. Kurgusal v1–v6 setlerinde yüksek kesinlik
  gösterse de gerçek arama dökümlerindeki yeni veya dolaylı ifadeleri kaçırabilir.
- **Opsiyonel çevrimdışı BERTurk ve BİLGE katmanları (`--berturk`, `--bilge`):**
  * Yalnızca karşılaştırma ve konu benzerliği yardımı sunar; benzerlik farkı bir olasılık, risk
    kararı veya delil değildir.
  * İlk model indirmesi için hazırlık ortamında internet gerekir (`BERTurk.cmd` / `berturk_kur.py`);
    kapalı ağ dağıtımında indirilen önbellek klasörlerinin taşınması gerekir (bkz. `KURUMSAL_DAGITIM.md`).
- **Ödeme tutarı bağlamı (`odeme.py`):** Belirsiz/yaklaşık tutarlar (`yaklaşık 5000 TL`, `5-6 bin TL`)
  veya farklı amaç/alıcı/taksit bağlamları yanlış alarmı önlemek için bilinçli olarak elenir.

## Ölçümün sınırları

- Kural tabanlı çelişki motoru v1–v8 kurgusal veri setlerinin tamamında **%100,0 kesinlik
  (0 yanlış alarm)** korumaktadır (`v1` F1 %100,0, `v2` F1 %77,4, `v3` F1 %84,8, `v4` F1 %81,8,
  `v5` F1 %84,1, `v6` F1 %91,3, `v7` F1 %91,3, `v8` F1 %95,8).
- Hibrit kural + çevrimdışı NLI cross-encoder (`--ai-nli`, deterministik kalkanlar açık):
  `v5`–`v8` setlerinde **%100,0 kesinlik (0 yanlış alarm)** ile F1 **%92,5 – %95,8+** bandındadır.
- Risk modülü (`risk.py`, eşik puan ≥ 2): `v1` F1 **%95,8**, `v2` F1 **%98,0**, `v3`–`v6` F1
  **%100,0** (tümünde %100,0 kesinlik / 0 y.alarm).
- Çevrimdışı yerel LLM (`--ai-yerel`) katmanının farklı boyutlardaki Türkçe modellerle geniş kapsamlı
  canlı karşılaştırması henüz tamamlanmamıştır; küçük 4B modellerde deterministik kalkanlar olmadan
  yanlış alarm riski yüksektir.
- Bütün ölçüm verileri kurgusaldır ve `v1`–`v8` çelişki ile `v1`–`v6` risk setlerinin tamamı
  geliştirme sürecinde **görülmüş** setlerdir. **Gerçek soruşturma dosyalarındaki başarı ve ikinci
  insan etiketleyici uyumu (`kappa.py`) henüz bağımsız sahada ölçülmemiştir.**

## Gizlilik

- Depoda gerçek ifade, ad, IBAN, plaka veya telefon yoktur; eklenmemelidir.
- Yerel web arayüzü (`arayuz.py`) yalnızca `127.0.0.1` üzerinde çalışır ve dış ağ bağlantısı kurmaz.
- Anlamsal yapay zekâ katmanı (`anlamsal.py`) yalnızca yerel geri döngü adreslerine (`127.0.0.1`,
  `localhost`, `::1`) izin verir; dış ağ adresleri ve bulut sağlayıcılar kod düzeyinde reddedilir.
  Vaka `.json` dosyaları ve HTML raporlar yalnızca kullanıcının kendi bilgisayarına kaydedilir.

## Bilinçli olarak eklenmeyenler

- **Ses ve yüz ifadesi analizi.** Bunlardan yalan anlaşılabileceği iddiası bilimsel olarak
  tartışmalıdır. Araç böyle bir iddiada bulunmaz.
- **Bulut / herkese açık web barındırma.** Soruşturma metinleri hassas veri içerdiğinden araç
  yalnızca çevrimdışı yerel kullanım için tasarlanmıştır.
