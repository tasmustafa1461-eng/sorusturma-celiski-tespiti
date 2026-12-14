# Sınırlar (LIMITATIONS — v1.3)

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

## Teknik sınırlar (v1.3)

- **Serbest anlamı (açık dünya bilgisi) sınırlı görür.** Kural motoru eş anlamlı fiil/durum
  listeleri ve `bilgi_tabani.json` sembolik ön koşul tablosuyla güçlendirilmiştir; ancak bu
  listelerde olmayan tamamen farklı ifadelerle kurulan örtük çelişkiler çevrimdışı modda
  kaçabilir. İsteğe bağlı `--ai` katmanı yalnızca kurgusal testler içindir; gerçek dosyalarda
  kapalı tutulmalıdır.
- **Morfolojik çözümleyici sözlüksüzdür.** Geniş zaman olumsuz, tek başına `-mış`, geçmiş,
  şimdiki, gelecek ve yeterlilik ekleri desteklenir; ancak `-malı` gereklilik kipi, ulaçlar
  ("okuyup") ve ettirgen/edilgen dönüşümler ("yıkadım" / "yıkattım") hâlâ sınırlıdır.
- **Özne / zamir çözümleme tekil ve bir önceki cümleyle sınırlıdır (v1.3).** Aynı konuşmacının
  hemen önceki cümlesinde tek bir özel kişi adı geçiyorsa sonraki cümledeki `O / Onu / Ona / Onun`
  zamiri o kişiye bağlanır; ancak birden fazla kişi adının geçtiği karmaşık paragraflarda yanlış
  eşlemeyi önlemek için zamir çözümlenmez.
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
  korumaktadır (`v1` %82,7, `v2` %50,9, `v3` %64,9, `v4` %61,5, `v5` %64,7 duyarlılık).
- Ancak bütün ölçüm verileri kurgusaldır ve veri setleriyle kuralların önemli bölümü aynı
  geliştirme sürecinde üretilmiştir. **Gerçek soruşturma dosyalarındaki başarı henüz bağımsız
  olarak ölçülmemiştir.**

## Gizlilik

- Depoda gerçek ifade, ad, IBAN, plaka veya telefon yoktur; eklenmemelidir.
- Yerel web arayüzü (`arayuz.py`) yalnızca `127.0.0.1` üzerinde çalışır ve ağ bağlantısı kurmaz.
  İsteğe bağlı yapay zekâ kutucuğu işaretlenmediği sürece hiçbir metin bilgisayarın dışına çıkmaz.
  Vaka `.json` dosyaları ve HTML raporlar yalnızca kullanıcının kendi bilgisayarına kaydedilir.

## Bilinçli olarak eklenmeyenler

- **Ses ve yüz ifadesi analizi.** Bunlardan yalan anlaşılabileceği iddiası bilimsel olarak
  tartışmalıdır. Araç böyle bir iddiada bulunmaz.
- **Bulut / herkese açık web barındırma.** Soruşturma metinleri hassas veri içerdiğinden araç
  yalnızca çevrimdışı yerel kullanım için tasarlanmıştır.
