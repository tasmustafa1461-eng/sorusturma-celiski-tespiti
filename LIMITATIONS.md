# Sınırlar (LIMITATIONS — v2.0.6 + Çevrimdışı Yerel LLM)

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

## Teknik sınırlar (v2.0.6 + Çevrimdışı Yerel LLM)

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
- **Morfolojik çözümleyici sözlüksüzdür.** Geniş zaman olumsuz, tek başına `-mış`, geçmiş,
  şimdiki, gelecek, `-malı/-meli` gereklilik ve yeterlilik ekleri desteklenir; ancak ulaçlar
  ("okuyup") ve ettirgen/edilgen dönüşümler ("yıkadım" / "yıkattım") hâlâ sınırlıdır.
- **Özne / zamir çözümleme tekil ve 2 cümlelik pencereyle sınırlıdır (v2.0).** Aynı konuşmacının
  son iki cümlesinde tek bir özel kişi adı geçiyorsa ve araya başka özel ad girmediyse sonraki
  cümledeki `O / Onu / Ona / Onun / Kendisi` zamiri o kişiye bağlanır; ancak birden fazla kişi
  adının geçtiği karmaşık paragraflarda yanlış eşlemeyi önlemek için zamir çözümlenmez.
- **Zaman devri ve göreli tarihler:** `# Tarih: YYYY-AA-GG` başlığı verilmezse `"dün"` ile
  `"pazartesi"` gibi göreli ve mutlak tarihler eşleştirilemez. Tarih başlığı verildiğinde göreli
  günler mutlak tarihe sabitlenir.
- **Belge biçimleri:** `.txt`, `.docx` (Word) ve UYAP `.udf` doğrudan saf Python ile okunur.
  Taranmış görüntü (OCR gerektiren) PDF dosyaları desteklenmez; önce metne çevrilmeleri gerekir.
- **Kişisel veri maskeleme sınırları:** IBAN, kart no (Luhn), TCKN (kontrol haneli), telefon,
  e-posta, plaka, açık adres ve kullanıcı tarafından verilen kişi adları (`[KİŞİ]`) maskelenir.
  Yazıyla söylenen numaralar ("sıfır beş yüz elli beş…") ve serbest biçimli lakaplar otomatik
  maskelenmez.
- **Risk modülü:** Bağlamı sınırlı görür; genel dolandırıcılık kalıplarına dayanır ve soruşturma
  çelişki motorunun ikincil bir çıktısıdır.

## Ölçümün sınırları

- Kural tabanlı çelişki motoru v1–v5 kurgusal veri setlerinde **%100 kesinlik (0 yanlış alarm)**
  korumaktadır (`v1` %100.0, `v2` %54.4, `v3` %70.2, `v4` %69.2, `v5` %70.6 duyarlılık; v2–v5
  geliştirme sürecinde **görülmüş** setlerdir).
- Çevrimdışı yerel LLM hibrit katmanının (`degerlendir.py --ai-yerel`) gerçek Türkçe modellerle
  canlı kesinlik/duyarlılık ölçümü henüz tamamlanmamıştır; bu katman için doğrulanmış bir başarı
  yüzdesi iddia edilmez.
- Bütün ölçüm verileri kurgusaldır ve veri setleriyle kuralların önemli bölümü aynı geliştirme
  sürecinde üretilmiştir. **Gerçek soruşturma dosyalarındaki başarı ve bağımsız görülmemiş yeni
  veri seti (`v6`) henüz ölçülmemiştir.**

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
