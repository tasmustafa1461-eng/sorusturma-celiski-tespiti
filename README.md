# sorusturma-celiski-tespiti (v2.1)

Polis soruşturmalarında **delil, görgü tanığı, şüpheli ifadeleri ve tutanak bulgularını**
özel kişisel veri sızdırmadan ve tamamen **çevrimdışı (saf Python)** olarak karşılaştıran,
olası tutarsızlıkları gerekçeleriyle ve doğrulama sorusu önerileriyle işaretleyen insan incelemesine yardımcı çalışma tezgâhı.

Bu araç yalan tespit etmez. Çıktısı delil değildir; nihai değerlendirme soruşturmacıya aittir.
Sınırlar için [LIMITATIONS.md](LIMITATIONS.md) dosyasına bakın.

## Çalıştırma (Windows)

Python 3.9 veya üstü yeterlidir. Ek kütüphane gerekmez.
Terminal açmadan başlatmak için klasördeki **`Baslat.bat`** dosyasına çift tıklayabilirsiniz; veya terminalden:

```
py -3 arayuz.py                                                 # yerel web arayüzü (127.0.0.1:8765, doluysa otomatik boş port)
py -3 calistir.py                                               # örnek ifade
py -3 calistir.py delil.txt tanik.docx ifade.udf rapor.pdf      # çoklu .txt/.docx/.udf/.pdf tutanak/delil karşılaştırma
py -3 calistir.py dosyam.txt --kisi "Ahmet,Mehmet"              # belirtilen kişi adlarını [KİŞİ] olarak maskeler
py -3 calistir.py dosyam.txt --html rapor.html --json out.json  # yazdırılabilir HTML rapor ve yapılandırılmış JSON çıktısı
py -3 calistir.py dosyam.txt --maskesiz                         # kişisel veri maskelemesini kapatır
py -3 calistir.py dosyam.txt --ai-yerel                         # çevrimdışı yerel LLM (Ollama / localhost — ağa çıkmaz)
py -3 calistir.py dosyam.txt --ai-nli                           # çevrimdışı NLI cross-encoder (mDeBERTa-v3 — opsiyonel torch/transformers)
py -3 calistir.py dosyam.txt --ai-nli-capraz                    # NLI'da kontrollü çapraz konuşmacı (Delil/Tanık ↔ Şüpheli) taraması
py -3 calistir.py dosyam.txt --berturk                          # çevrimdışı BERTurk risk karşılaştırması (kurulum: BERTurk.cmd)
py -3 calistir.py dosyam.txt --bilge                            # çevrimdışı BİLGE Embedding 1B konu benzerliği
py -3 cizelge.py dosyam.txt                                     # konuşmacı zaman çizelgesi (inceleme yardımı)
py -3 maskeleme.py girdi.txt cikti.txt                          # yalnız maskeleme
py -3 degerlendir.py                                            # etiketli veri setlerinde kural + risk ölçümü
py -3 degerlendir.py veri/celiski_test_v8.csv --ai-nli          # kural + çevrimdışı NLI hibrit ölçümü
py -3 -m unittest discover -p "testler*.py"                     # tüm birim ve entegrasyon testleri
paketle_exe.bat                                                  # tek dosya taşınabilir Windows .exe üretimi (PyInstaller)
```

## v2.1 Yenilikleri

- **Çevrimdışı BERTurk, BİLGE & Ödeme Bağlamı (`berturk.py`, `yerel_nlp.py`, `odeme.py`, `BERTurk.cmd`):**
  - Opsiyonel `torch`/`transformers` kurulu ortamlarda `--berturk` (en yakın riskli/masum referans karşılaştırması) ve `--bilge` (konu benzerliği) tamamen çevrimdışı çalışır; kurulu olmayan ortamlarda web arayüzü ilgili seçenekleri otomatik olarak pasif gösterir.
  - `odeme.py` ile ödeme tutarlarında alıcı/amaç/taksit/toplam bağlamı ayrıştırılır; kart kullanımı ön koşulu ve aynı zaman diliminde mekândan ayrılma ↔ içeride kalma kuralları eklendi.

- **UYAP `SORULDU / CEVABEN` Format Desteği, Modüler Çekirdek & Taşınabilir `.exe` (`on_isleme.py`, `capraz_analiz.py`, `sorusturma_celiski.spec`, `paketle_exe.bat`):**
  - Resmî UYAP ifade tutanaklarındaki `ŞÜPHELİ/TANIK İFADE TUTANAĞI`, `İfade Tarihi:`, `Adı Soyadı:`, `Sıfatı:`, `SORULDU:` ve `CEVABEN:` blokları otomatik ayrıştırılır; cevaplar doğrudan ilgili ifade sahibine bağlanır.
  - Çapraz ifade, Tanık↔Şüpheli, Delil↔İfade ve zaman çizelgesi katmanı `capraz_analiz.py` modülüne ayrıştırıldı (`celiski.py` geriye dönük uyumlu dışa aktarır).
  - Tüm kaynak yolları (`web/index.html`, `bilgi_tabani.json`) PyInstaller `_MEIPASS` uyumlu hâle getirildi; `paketle_exe.bat` ile Python kurulu olmayan Windows bilgisayarlarda çalışan tek dosya `SorusturmaCeliskiTespiti.exe` üretilebilir.
- **Satırlar Arası Zaman Mirası & 3+ Cümle Multi-Hop Zincirleme Çıkarım (`zaman.py`, `mantik.py`, `celiski.py`):**
  - Ardışık satırlarda `"ertesi sabah"`, `"aynı gece"`, `"bir önceki gün"` gibi göreli zaman bağlantıları önceki satırdan miras alınır.
  - 3+ cümlelik dolaylı zincirleme çelişkiler (ulaşım/araç, ödeme kaynağı, tekil anahtar/erişim, geçişli konum) `mantik_zincir` kartlarıyla web arayüzünde ve HTML raporda adım adım (`ZİNCİR (N İFADE)`) gösterilir.
- **OCR / Mojibake / ASCII Türkçe Normalizasyonu & Gelişmiş Zamir Çözümleme (`on_isleme.py`, `sorusturma_ek.py`):**
  - Bozuk OCR rakamları, UTF-8/cp1254 mojibake ve ASCII Türkçe yazımları analiz sırasında otomatik onarılır; yapılan düzeltmeler web arayüzünde ve HTML raporda şeffaf biçimde listelenir.
  - Çoklu kişi zamir çözümleme (çoğul `İkisini de/Onları`, sıralı `İlki/İkincisi`, kısmi eleme) ve yanlış eşlemeyi önleyen şeffaf **Belirsiz Zamir Uyarıları** eklendi.
- **Saf Python Metin Katmanlı `.pdf` Okuma & Çoklu Dosya Çapraz Karşılaştırma (`on_isleme.py`, `arayuz.py`, `web/index.html`, `calistir.py`):**
  - `.txt`, `.docx` ve `.udf` yanında metin katmanlı `.pdf` dosyaları da ek bağımlılık gerekmeden (FlateDecode + UTF-16BE / opsiyonel `pypdf`) okunur; taranmış görüntü PDF'lerde açık uyarı verilir.
  - Web arayüzünde çoklu dosya yüklerken `Konuşmacı:` öneki olmayan düz metin dosyaları dosya adıyla otomatik etiketlenir; CLI'da çoklu dosya dağılımı özetlenir.
- **Çapraz NLI Arayüz Entegrasyonu & Ölçeklenebilir Aday Seçici (`nli_katmani.py`, `arayuz.py`, `web/index.html`):**
  - 500+ satırlık tutanaklarda ters-indeks aday seçici ve mini-batch çıkarım; CLI `--ai-nli-capraz` ve web arayüzü *Çapraz NLI* seçeneği ile kontrollü Delil/Tanık ↔ Şüpheli taraması.
- **Genişletilmiş Morfoloji & Genel Dünya Bilgisi (`morfoloji.py`, `bilgi_tabani.json`, `anlam_kurallari.py`):**
  - Ettirgen-etken ayrımı (`ettirgen_mi`, `ettirgen_etken_farkli_mi`), yabancı dil / müzik aleti yetkinlik çelişkileri, ücretsiz ↔ zorunlu ücret, yalnızlık ↔ birliktelik, açılmamış kap, banka hesabı ve kapalı cihaz (telefon/tablet/bilgisayar) ön koşul kuralları eklendi.

## v2.0.10 Yenilikleri (v2.0.6–v2.0.10)

- **Çevrimdışı NLI Cross-Encoder Katmanı (`nli_katmani.py`, `--ai-nli`):**
  - Saf Python çekirdeğini bozmadan opsiyonel `torch` + `transformers` ile `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` modelini tamamen çevrimdışı çalıştırır; simetrik `(A, B)` / `(B, A)` puanlama ve deterministik kalkanlarla `boru_hatti.py` ve `calistir.py --ai-nli` üzerinden uçtan uca entegredir (`--nli-esik`, `--nli-min-yon`).
  - Genel deterministik yanlış alarm kalkanları (`anlamsal.py`): `hesap ≠ kart`, ters yönlü borç alma–verme, satma vs kiralama, kapatmama vs sessiz/uyku modu, pişirme vs servis, derece nüansı, 3. kişi yalın vs tamlamalı unvan, yardım vs para vermeme, olumlu tanıma vs güncel görüşmeme, yalın olumsuz + aynı fiilin kısmi nesnesi ve farklı özneli olumlu ilgisiz çift koruması.
- **Risk Motoru (`risk.py`) İyileştirmeleri ve Birim Testleri (`testler_risk.py`):**
  - `şifreli` / `yeminli` sıfatları, masum `acil` tamlamaları (`acil servis`, `acil bir işim`), trafik/genel `bloke` ve `dava süreci`, sürpriz bağlamı yanlış alarmları giderildi; `kendi_eylemi_mi` otorite taklidi koruması (`devlet adına çalışıyoruz`, `banka güvenlik biriminden arıyorum`) ve ücret/uzaktan erişim/kimlik/gizlilik desenleri eklendi.
  - Risk v1–v4 setlerinde (eşik puan ≥ 2): **%100,0 kesinlik (0 yanlış alarm)**, F1 **%95,8 – %100,0**.
- **3 Sınıflı UI ve HTML Rapor Çıktısı (`sorusturma_ek.py`, `boru_hatti.py`, `web/index.html`, `rapor_html.py`):**
  - Her bulgu `Güçlü Çelişki` (`celiski`) veya `İnceleme Gerekli / Belirsiz` (`belirsiz`: orta/düşük güç, duyum ifadesi veya olası düzeltme) olarak sınıflandırılır; çelişki bulunmayan cümleler ve elenen kartlar `Tutarlı / Çelişki Yok` (`tutarli`) sınıfında özetlenir. Web arayüzünde 3 sınıflı üst özet bandı, 3 sınıflı filtre ve numaralı kaynak metinde cümle bazlı sınıf rozeti yer alır.
- **Genişletilmiş Kural Motoru ve Yeni Test Setleri (`veri/celiski_test_v6.csv`, `veri/celiski_test_v7.csv`, `veri/celiski_test_v8.csv`, `veri/risk_test_v6.csv`):**
  - Edilgen finansal çıkış kuralı (kaynak türü + iyelik korumalı), farklı belge imza koruması, kredi/banka kartı vs elden nakit, genel iyelikli varlık ve zamir çözümleme iyileştirmeleri eklendi. Kural motoru v1–v7'nin tamamında **%100,0 kesinlik / 0 yanlış alarm** korur.

## v2.0 Yenilikleri ve Mimari İyileştirmeler

- **Modüler Mimari & Tek Ortak Boru Hattı (`boru_hatti.py`, `rapor_html.py`, `web/index.html`, `anlam_kurallari.py`):**
  - Web arayüzü (`arayuz.py`) ve komut satırı (`calistir.py`) artık aynı merkezî analiz boru hattını kullanır; zamir çözümleme, takip sorusu önerisi, ifade farkları, zaman boşlukları ve varlık özeti her iki ortamda da üretilir.
  - 900 satırlık gömülü arayüz şablonu `web/index.html` ve `rapor_html.py` olarak ayrıştırıldı; sunucu çok iş parçacıklı (`ThreadingHTTPServer`), otomatik boş port seçmeli ve `/api/saglik` durum uçlu hâle getirildi.
- **v1.3'te Ortaya Çıkan Eksikliklerin Giderilmesi:**
  - **Benzersiz `kart_id`:** Aynı cümle çiftinden farklı gerekçeyle çıkan kartların aynı kimliği paylaşma sorunu giderildi.
  - **Arayüzde Kişi Adı Maskeleme + Yazdır/PDF + Özeti Kopyala:** Kişi adları artık doğrudan web arayüzünden (ve CLI `--kisi` ile) maskelenebilir ve vaka `.json` dosyasına kaydedilir.
  - **Sağlam `.docx` ve Büyük Dosya Okuma:** `.docx` içi `w:br` / `w:tab` desteği ve tarayıcıda güvenli `FileReader` Base64 yükleme.
- **Güçlendirilmiş Motor, Morfoloji ve Sembolik Bilgi Tabanı:**
  - `morfoloji.py`: `-malı/-meli` gereklilik kipi (olumlu/olumsuz) eklendi.
  - `bilgi_tabani.json`: Ehliyet/sürüş, uyku, kırık kol, yüzme, gözlük ve bozuk kamera ön koşul kuralları eklendi.
  - `anlam_kurallari.py`: Erken çıkış/mesai, direksiyon/sürücü, kurum aidiyeti, aciliyet, güvenlik-aksiyon ve bilgi/şifre/kod talebi çelişkileri eklendi (**v1 %100,0**, **v2 %50,9**, **v3 %64,9**, **v4 %65,4**, **v5 %66,7** duyarlılık — 5 sette de **%100 kesinlik / 0 yanlış alarm**).
  - `sorusturma_ek.py`: Tekil kişi zamir çözümleme hafızası 2 cümleye çıkarıldı (çoklu isimde belirsizlik koruması korunur).

**Soruşturma rolleri ve çok satırlı tutanaklar.** Satır başındaki etiketlerden rol otomatik tanınır:
- **Delil / Bulgu:** `Kamera`, `KGYS`, `PTS`, `HTS`, `Baz`, `Kriminal`, `Adli`, `Olay Yeri`, `Delil`, `Bulgu`, `Rapor`
- **Görgü Tanığı:** `Görgü Tanığı`, `Tanık`, `Mağdur`, `Müşteki`, `Şikayetçi`
- **Şüpheli:** `Şüpheli`, `Sanık`, `Zanlı`, `Fail`

Çok satırlı paragraf tutanakları, **`.docx` (Word)**, **UYAP `.udf`** dosyaları ve `# Tarih: YYYY-AA-GG` başlıkları desteklenir.
İfade tarihi verildiğinde `"dün"`, `"evvelsi gün"` gibi göreli zamanlar mutlak takvim gününe sabitlenir.
Resmî ve dağınık tutanak dili (`müşahade ettim`, `ikametimdeydim`, `saat 22 sularında`, `yanlızdım`, `cıkmadım`)
otomatik tanınır; *"duyduğuma göre / bana söylediler"* gibi ikinci el duyum cümleleri `DÜŞÜK` güç ve
`[not: duyum ifadesi]` etiketiyle ayrılır. `Şüpheli (Ahmet Yılmaz)` gibi parantez içi özel adlar tanık
cümlelerindeki kişi adlarıyla eşleştirilir; büyük şehir ve yaygın ilçe/semt adları alibi karşılaştırmasına dahildir.

**v1.3 Çalışma Tezgâhı Özellikleri (`arayuz.py` + `sorusturma_ek.py`):**
- **UYAP `.udf` Okuma:** Ek kütüphane olmadan UYAP `.udf` tutanaklarını doğrudan okur.
- **Vaka Kaydet / Yükle (`.json`):** Metni, inceleme notlarını ve önceki bulguları yerelde kaydeder; sonradan yeni ifade eklendiğinde yeni çıkan çelişkileri **`YENİ`** etiketiyle ayırır.
- **Doğrulama / Takip Sorusu Önerisi:** Her çelişki kartı için nötr, yönlendirici olmayan takip soruları üretir.
- **İnceleme Durumu, Not ve Filtreleme:** Kartları *Önemli / İncelendi / Çelişki Değil* olarak işaretleme, soruşturmacı notu ekleme (HTML rapora yansır), kaynak/güç/durum filtresi ve karttan numaralı kaynak metne tıklayıp cümle vurgulama.
- **Ön İfade ↔ Ek İfade Karşılaştırması:** Aynı kişinin farklı tarihli veya etiketli ifadeleri arasındaki *değişen, sonradan eklenen ve çıkarılan* detayları listeler.
- **Zaman Boşlukları & Varlık Özeti & Temel Zamir Çözümleme:** Zaman çizelgesindeki açıklanmamış saat aralıklarını, kişi–plaka–mekân ortak bağlarını ve tekil kişi adından sonraki `O / Onu / Ona` zamir bağlantılarını çıkarır.

**Kişisel veri.** IBAN, kart numarası (Luhn kontrollü), TC kimlik no (kontrol haneli), telefon,
e-posta, **araç plakası (`[PLAKA]`)**, **açık adres (`[ADRES]`)** ve isteğe bağlı verilen kişi adları (`[KİŞİ]`)
işlemden önce maskelenir. Araç tamamen çevrimdışıdır; bulut sağlayıcılar gizlilik sınırı gereği kapalıdır
(`--ai-yerel` yalnızca `127.0.0.1` / `localhost`, `--ai-nli` yalnızca yerel önbellek kullanır).

**Karşılaştırma kategorileri:**
1. **Delil ↔ İfade Çelişkileri:** Maddi delil/bulgu (Kamera, PTS, HTS, Kriminal) ile şüpheli/tanık ifadeleri arasındaki alibi, araç, maske, silah ve kişi sayısı çelişkileri.
2. **Tanık ↔ Şüpheli Çelişkileri:** Görgü tanığı ile şüpheli arasındaki alibi/yer-zaman, kişi adı referanslı konum, eşkal, silah, refakat ve eylem çelişkileri.
3. **Çapraz İfade Farkları & Suç Ortağı Çelişkileri:** Farklı tanıklar (`tanık1 ↔ tanık2`) arasındaki eşkal farkları ve farklı şüpheliler (`Şüpheli1 ↔ Şüpheli2`) arasındaki birliktelik/ortak alibi çelişkileri.
4. **Kendi-İçi Tutarsızlıklar:** Aynı konuşmacının kendi ifadeleri arasındaki zamansal, mekânsal, mantıksal (`bilgi_tabani.json`) ve eylem çelişkileri.
5. **Zaman Çizelgesi:** Tüm dosya ve rollerdeki saatli kayıtların kronolojik listesi.

## Ne arar?

**Olası tutarsızlıklar** yalnız **aynı konuşmacının** ifadeleri arasında aranır:

1. Aynı eylem, aynı bağlam ve aynı zaman için bir olumlu bir olumsuz ifade
   ("Dün Ali'yi gördüm" / "Dün Ali'yi hiç görmedim").
2. Aynı yer için olumlu ve olumsuz ifade ("evdeydim" / "evde değildim").
3. Aynı zaman diliminde iki farklı yer ("saat sekizde evdeydim" / "saat sekizde işteydim").

Geniş bir inkâr daha özel bir olumlu ifadeyi kapsar: "kimseyi aramadım", "hiçbir yere gitmedim",
"yıllardır görmedim", "aylardır görmüyorum", "henüz göndermedim". Olumsuz ifadenin zamanı olumluyu
kapsıyorsa da karşılaştırılır ("dün aramadım" / "dün öğlen aradım", "hafta sonu görmedim" /
"cumartesi gördüm"); tersi karşılaştırılmaz. "Size" ile "hesabınıza" aynı alıcı sayılır.

Sonraki cümlede "aslında", "pardon", "yanlış söyledim" gibi bir düzeltme işareti varsa çift
**olası düzeltme** diye etiketlenir. Çift silinmez.

Bazı cümlelerden iddia çıkarılmaz: soru, tahmin ("sanırım", "belki") ve tırnak içindeki aktarılan
söz. Bazı çiftler de karşılaştırılmaz: farklı zamanlar (olumlu "dün", olumsuz "dün akşam" ise),
geçmiş ile gelecek zaman, farklı kişi ekleri ("gördüm" / "gördü") ve belirsiz özne ("O dün geldi").

**Riskli kalıplar** şunlardır: acele ettirme, gizlilik isteme, para / şifre / kod isteme, korkutma
ve güven telkini. Eşleşme alt dizeye değil kelimeye bakar. "Defteri" artık "eft" sayılmaz.
"Şifrenizi kimseyle paylaşmayın" gibi koruyucu uyarılar ayrıca işaretlenir ve 1 puan alır.
"Bankanız şifre istemez", "Kimseye kart bilgilerinizi vermeyin" de koruyucu uyarı sayılır.
Konuşmacı kendi yaptığını anlatıyorsa ("EFT ile kirayı gönderdim", "gönder tuşuna bastım") kalıplar
puan vermez.

## Ölçüm (v2.1 Güncel Özet)

Aşağıdaki sayılar `python degerlendir.py` komutunun güncel v2.1 çıktısıdır. Not: `v1`–`v8` çelişki ve
`v1`–`v6` risk setlerinin tamamı kurgusal olup geliştirme sürecinde **görülmüş** setlerdir; gerçek
soruşturma dosyalarındaki doğrulama ve ikinci etiketleyici uyumu (`kappa.py`) henüz sahada ölçülmemiştir.

| Çelişki Seti | Kural Motoru (Kesinlik / Duyarlılık / F1 / Y.Alarm) | Hibrit Kural + NLI `--ai-nli` (Kesinlik / Duyarlılık / F1 / Y.Alarm) |
|---|---|---|
| `v1` (96 çift, 52 çelişki) | %100,0 / %100,0 / **%100,0** / 0 | — |
| `v2` (91 çift, 57 çelişki) | %100,0 / %63,2 / **%77,4** / 0 | — |
| `v3` (93 çift, 57 çelişki) | %100,0 / %73,7 / **%84,8** / 0 | — |
| `v4` (91 çift, 52 çelişki) | %100,0 / %69,2 / **%81,8** / 0 | — |
| `v5` (92 çift, 51 çelişki) | %100,0 / %72,5 / **%84,1** / 0 | %100,0 / %90,2 / **%94,8** / 0 |
| `v6` (93 çift, 50 çelişki) | %100,0 / %84,0 / **%91,3** / 0 | %100,0 / %90,0 / **%94,7** / 0 |
| `v7` (93 çift, 50 çelişki) | %100,0 / %84,0 / **%91,3** / 0 | %100,0 / %86,0 / **%92,5** / 0 |
| `v8` (93 çift, 50 çelişki) | %100,0 / %92,0 / **%95,8** / 0 | %100,0 / %90,0+ / **%95,8+** / 0 |

| Risk Seti (`risk.py`, eşik puan ≥ 2 — ORTA ve üstü) | Kesinlik | Duyarlılık | F1 | Yanlış Alarm / Kaçırılan |
|---|---|---|---|---|
| `risk_veri_v1.csv` (53 cümle, 25 riskli) | %100,0 | %92,0 | **%95,8** | 0 / 2 |
| `risk_test_v2.csv` (50 cümle, 25 riskli) | %100,0 | %96,0 | **%98,0** | 0 / 1 |
| `risk_test_v3.csv` (50 cümle, 25 riskli) | %100,0 | %100,0 | **%100,0** | 0 / 0 |
| `risk_test_v4.csv` (50 cümle, 25 riskli) | %100,0 | %100,0 | **%100,0** | 0 / 0 |
| `risk_test_v5.csv` (60 cümle, 30 riskli) | %100,0 | %100,0 | **%100,0** | 0 / 0 |
| `risk_test_v6.csv` *(kör: %74,5 F1 → düzeltme sonrası, 60 cümle, 30 riskli)* | %100,0 | %100,0 | **%100,0** | 0 / 0 |

### Tarihsel Ölçüm Arşivi (v0.1 – v0.1.4)

Aşağıdaki tablolar erken sürümlerin (`v0.1`–`v0.1.4`) tarihsel gelişimini göstermektedir. Tam çıktılar
[`olcumler/`](olcumler/) klasöründedir.

**Veri:** `veri/celiski_veri_v1.csv` 112 kurgusal cümle çifti içerir. İkili skorda 96 çift
kullanılır (52 çelişki, 44 çelişki değil). `baglam_yetersiz` etiketli 16 çift skora girmez ve
ayrı raporlanır. `veri/risk_veri_v1.csv` 53 kurgusal cümle içerir (25 riskli). Etiket tanımları:
[veri/ETIKETLEME_KILAVUZU.md](veri/ETIKETLEME_KILAVUZU.md).

| Çelişki (96 çift) | v0.1 | v0.1.1 | v0.1.2 | v0.1.3 | v0.1.4 |
|---|---|---|---|---|---|
| Doğruluk (çoğunluk tabanı %54,2) | %51,0 | %69,8 | %71,9 | %72,9 | %72,9 |
| Kesinlik | %56,1 | %100,0 | %100,0 | %100,0 | %100,0 |
| Duyarlılık | %44,2 | %44,2 | %48,1 | %50,0 | %50,0 |
| F1 | %49,5 | %61,3 | %64,9 | %66,7 | %66,7 |
| Yanlış alarm / kaçırılan | 18 / 29 | 0 / 29 | 0 / 27 | 0 / 26 | 0 / 26 |
| Bağlam yetersiz çiftte "var" deme | 6 / 16 | 3 / 16 | 3 / 16 | 3 / 16 | 3 / 16 |

| Risk, cümle başına (53 cümle; v0.1.4 risk kurallarını değiştirmedi) | v0.1 | v0.1.1 | v0.1.2 | v0.1.3 |
|---|---|---|---|---|
| Eşik puan ≥ 2: kesinlik / duyarlılık / F1 | %48,3 / %56,0 / %51,9 | %80,8 / %84,0 / %82,4 | %87,5 / %84,0 / %85,7 | %87,5 / %84,0 / %85,7 |
| Eşik puan ≥ 1: kesinlik / duyarlılık / F1 | %47,1 / %64,0 / %54,2 | %71,9 / %92,0 / %80,7 | %76,7 / %92,0 / %83,6 | %76,7 / %92,0 / %83,6 |

### Görülmemiş test seti v5 (v0.1.4 için en dürüst sayı)

`veri/celiski_test_v5.csv` (100 çift) v0.1.4 kodu yazılmadan **önce** yazılıp kaydedildi ve
v0.1.3 kurallarıyla ölçüldü (yalnız özet sayılar okundu). Kurallar v5'e bakılarak değiştirilmedi.
Risk kuralları değişmediği için risk test seti yazılmadı. Komut: `python degerlendir.py veri/celiski_test_v5.csv`.

| Çelişki, v5 (92 çift; 51 çelişki) | v0.1.3 | v0.1.4 |
|---|---|---|
| Doğruluk (çoğunluk tabanı %55,4) | %58,7 | %78,3 |
| Kesinlik | %100,0 | %100,0 |
| Duyarlılık | %25,5 | %60,8 |
| F1 | %40,6 | %75,6 |
| Yanlış alarm / kaçırılan | 0 / 38 | 0 / 20 |
| Bağlam yetersiz çiftte "var" deme | 1 / 8 | 1 / 8 |

**v5 ne gösteriyor:** genel fiil çözümleyici zamansal kategoride 27 çiftin 7'sinden 25'ine çıktı,
yanlış alarm eklemedi. Beş sette de v0.1.3'ün doğru bildiği hiçbir çift yanlışa dönmedi. Anlamsal
kategori değişmedi (21 çiftin 18'i kaçırılıyor). **Kısıt:** v5'i yazan, çözümleyicinin yaklaşımını
önceden tasarlamıştı; kazanç iyimser okunmalı. Daha temkinli işaret, v5'ten önce yazılmış v3 ve
v4'teki artıştır (aşağıda). Ayrıntı: [olcumler/BULGULAR_v0.1.4.md](olcumler/BULGULAR_v0.1.4.md).

### Test seti v4 (artık "görülmüş")

`veri/celiski_test_v4.csv` (100 çift) ve `veri/risk_test_v4.csv` (50 cümle) v0.1.3 kural
değişikliklerinden **önce** yazılıp kaydedildi ve v0.1.3 için görülmemişti. Hata listesi v0.1.3
raporu için okundu; v0.1.4 sütunu görülmemiş veri sayısı **değildir**. Komutlar:
`python degerlendir.py veri/celiski_test_v4.csv` ve `python degerlendir.py --risk veri/risk_test_v4.csv`.

| Çelişki, v4 (91 çift; 52 çelişki) | v0.1.2 | v0.1.3 | v0.1.4 (görülmüş) |
|---|---|---|---|
| Doğruluk (çoğunluk tabanı %57,1) | %57,1 | %67,0 | %75,8 |
| Kesinlik | %100,0 | %100,0 | %100,0 |
| Duyarlılık | %25,0 | %42,3 | %57,7 |
| F1 | %40,0 | %59,5 | %73,2 |
| Yanlış alarm / kaçırılan | 0 / 39 | 0 / 30 | 0 / 22 |
| Bağlam yetersiz çiftte "var" deme | 3 / 9 | 2 / 9 | 2 / 9 |

| Risk, v4 (50 cümle) | v0.1.2 | v0.1.3 |
|---|---|---|
| Eşik ≥ 2: kesinlik / duyarlılık / F1 | %90,9 / %40,0 / %55,6 | %100,0 / %40,0 / %57,1 |
| Eşik ≥ 2: yanlış alarm / kaçırılan | 1 / 15 | 0 / 15 |

**v4, v0.1.3 için ne gösterdi:** v0.1.3 görülmemiş veride duyarlılığı 17 puan artırdı, yanlış alarm eklemedi.
Dört sette de v0.1.2'nin doğru bildiği hiçbir çift ya da cümle yanlışa dönmedi. v4'te kaçırılan 8
zamansal çiftin 8'inde fiil sözlükte yok. **Kısıt:** v4'ü yazan, planlanan düzeltmeleri biliyordu
ve v4'te bu türden çiftler var; kazanç iyimser okunmalı. Düzeltmeler planlanmadan yazılmış v3'teki
kazanç daha küçüktür (aşağıda). Ayrıntı: [olcumler/BULGULAR_v0.1.3.md](olcumler/BULGULAR_v0.1.3.md).

### Test seti v3 (artık "görülmüş")

`veri/celiski_test_v3.csv` (103 çift) ve `veri/risk_test_v3.csv` (50 cümle) v0.1.2 kural
değişikliklerinden **önce** yazılıp kaydedildi; v0.1.2 için görülmemiş setti. v0.1.3 düzeltmeleri
v3'ün hatalarından çıkarıldı; bu yüzden v0.1.3 sütunu görülmemiş veri sayısı **değildir**. Komutlar:
`python degerlendir.py veri/celiski_test_v3.csv` ve `python degerlendir.py --risk veri/risk_test_v3.csv`.

| Çelişki, v3 (93 çift; 57 çelişki) | v0.1.1 | v0.1.2 | v0.1.3 (görülmüş) | v0.1.4 (görülmüş) |
|---|---|---|---|---|
| Doğruluk (çoğunluk tabanı %61,3) | %59,1 | %65,6 | %67,7 | %73,1 |
| Kesinlik | %100,0 | %100,0 | %100,0 | %100,0 |
| Duyarlılık | %33,3 | %43,9 | %47,4 | %56,1 |
| F1 | %50,0 | %61,0 | %64,3 | %71,9 |
| Yanlış alarm / kaçırılan | 0 / 38 | 0 / 32 | 0 / 30 | 0 / 25 |
| Bağlam yetersiz çiftte "var" deme | 5 / 10 | 5 / 10 | 4 / 10 | 4 / 10 |

| Risk, v3 (50 cümle) | v0.1.1 | v0.1.2 | v0.1.3 (görülmüş) |
|---|---|---|---|
| Eşik ≥ 2: kesinlik / duyarlılık / F1 | %46,7 / %28,0 / %35,0 | %70,0 / %28,0 / %40,0 | %100,0 / %28,0 / %43,8 |
| Eşik ≥ 2: yanlış alarm / kaçırılan | 8 / 18 | 3 / 18 | 0 / 18 |

**v3, v0.1.2 için ne gösterdi:** görülmemiş veride duyarlılık yaklaşık 10 puan arttı, yanlış alarm
eklenmedi, doğruluk ilk kez çoğunluk tabanının üstüne çıktı. Ayrıntı:
[olcumler/BULGULAR_v0.1.2.md](olcumler/BULGULAR_v0.1.2.md).

### Test seti v2 (artık "görülmüş")

`veri/celiski_test_v2.csv` (100 çift) ve `veri/risk_test_v2.csv` (50 cümle) v0.1.1 kuralları
**dondurulduktan sonra** yazıldı. v0.1.2 düzeltmeleri v2'nin hatalarından çıkarıldı; bu yüzden
v0.1.2 sütunu görülmemiş veri sayısı **değildir**. Dosyalardaki
cümleler daha uzundur, konuşma dilindedir ve kurallarda olmayan fiiller içerir. Komutlar:
`python degerlendir.py veri/celiski_test_v2.csv` ve
`python degerlendir.py --risk veri/risk_test_v2.csv`.

| Çelişki, v2 (91 çift; 57 çelişki) | v0.1 | v0.1.1 | v0.1.2 (görülmüş) | v0.1.3 (görülmüş) | v0.1.4 (görülmüş) |
|---|---|---|---|---|---|
| Doğruluk (çoğunluk tabanı %62,6) | %46,2 | %57,1 | %63,7 | %63,7 | %65,9 |
| Kesinlik | %64,3 | %100,0 | %100,0 | %100,0 | %100,0 |
| Duyarlılık | %31,6 | %31,6 | %42,1 | %42,1 | %45,6 |
| F1 | %42,4 | %48,0 | %59,3 | %59,3 | %62,7 |
| Yanlış alarm / kaçırılan | 10 / 39 | 0 / 39 | 0 / 33 | 0 / 33 | 0 / 31 |

| Risk, v2 (50 cümle) | v0.1 | v0.1.1 | v0.1.2 (görülmüş) | v0.1.3 (görülmüş) |
|---|---|---|---|---|
| Eşik ≥ 2: kesinlik / duyarlılık / F1 | %27,8 / %20,0 / %23,3 | %37,5 / %24,0 / %29,3 | %54,5 / %24,0 / %33,3 | %54,5 / %24,0 / %33,3 |

**v2, v0.1.1 için ne gösterdi:** Yanlış alarm kesintisi görülmemiş veride de tutuyor (10'dan 0'a).
Ama v0.1.1'in doğruluğu çoğunluk tabanının altında kaldı. Risk modülünün geliştirme setindeki %82 F1'i
görülmemiş veride %29'a düşüyor: kalıp listesi geliştirme setine fazla uymuş. Bu sonuç, belgenin
planını sayıyla destekliyor: kelime listesi bağlamı göremiyor, risk için bir sınıflandırıcı
gerekiyor. Test setindeki hataların bir kısmının genel bir nedeni var. Bunlar
[olcumler/BULGULAR_test_v2.md](olcumler/BULGULAR_test_v2.md) dosyasında listelenmiştir. Bunların
bir kısmı v0.1.2'de düzeltildi; ölçümü yukarıdaki v3'tedir.

**Bu sayılar nasıl okunmalı:**

- **Ölçüm bağımsız değildir.** Veriyi ve kuralları aynı kişi (yapay zekâ) yazdı. Veri, kurallar
  değiştirilmeden önce yazılıp kaydedildi (git geçmişinde görülebilir). Yine de yazar kuralların
  neyi görebildiğini biliyordu. %100 kesinlik bu yüzden iyimserdir; gerçek dökümlerde düşük çıkması
  beklenir.
- **Veri küçüktür.** Bir çift, yüzdeyi yaklaşık 1 puan oynatır.
- **Kalan kaçırmaların çoğu anlam gerektiriyor.** v0.1.4'ten beri sözlükte olmayan fiiller de
  tanınıyor (v5'te zamansal 27 çiftin 25'i yakalanıyor). Anlam gerektiren çiftler kelime kuralıyla
  görülemez ("güvende" / "tehlikede", "arabayla" / "otobüsle"); v5'te anlamsal 21 çiftin 18'i kaçırılıyor.
- **Genel çözümleyici yanlış alarm riskini artırabilir.** Test setlerinde yanlış alarm 0, ama gerçek
  dökümlerde daha çok kelime fiil sayılacak; ad + ek-fiil ("güzeldi") fiil sanılabiliyor.
- **Gerileme kalmadı.** #72 ("Size para göndermedik" / "Hesabınıza yanlışlıkla para gönderdik")
  v0.1.1'den beri kaçırılıyordu; v0.1.3'te alıcı eşleşmesiyle düzeldi. #23 v0.1.2'de düzelmişti.
- **Eski %67,3 sayısı yeniden üretilemez.** v0 veri dosyası (52 çift) elimizde değildi. Bu
  sayılar o sayıyla kıyaslanmamalıdır.
- Risk veri setinde 53 cümle vardır ve kuralları yazan kişi tarafından seçilmiştir. Bu sayılar
  gerçek bir arama dökümündeki başarıyı göstermez.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `calistir.py` | Komut satırı aracı (`--kisi`, `--html`, `--json`, `--ai-yerel`, `--ai-nli`) |
| `arayuz.py` | Çok iş parçacıklı yerel web çalışma tezgâhı (`127.0.0.1`, `web/index.html`) |
| `boru_hatti.py` | Web ve CLI tarafından ortak kullanılan merkezî analiz boru hattı |
| `rapor_html.py` | Tek başına açılabilir yazdırılabilir HTML çalışma raporu üreticisi |
| `on_isleme.py` | Dosya okuma (`.txt` UTF-16/UTF-8/cp1254, `.docx`, UYAP `.udf`, `.pdf`), UYAP `SORULDU/CEVABEN` ayrıştırma, cümle bölme |
| `celiski.py` | Kendi-içi iddia çıkarma, zamansal/eylem/eşkal kuralları ve çekirdek karşılaştırma |
| `capraz_analiz.py` | Delil↔İfade, Tanık↔Şüpheli, suç ortağı/tanıklar arası çapraz analiz ve zaman çizelgesi |
| `anlam_kurallari.py` | Örtük anlam, finansal çıkış, imza, direksiyon, kurum aidiyeti kuralları |
| `mantik.py`, `bilgi_tabani.json` | Sembolik ön koşul ve fiziksel/mantıksal tutarsızlık kuralları |
| `sorusturma_ek.py` | Zamir çözümleme, kart kimliği, takip soruları, zaman boşlukları, ifade farkı |
| `anlamsal.py` | Çevrimdışı yerel LLM (Ollama/OpenAI-uyumlu localhost) ve deterministik yanlış alarm kalkanları |
| `nli_katmani.py` | Opsiyonel çevrimdışı NLI cross-encoder katmanı (`mDeBERTa-v3`, `--ai-nli`) |
| `morfoloji.py` | Sözlüksüz fiil çözümleyici (gövde + olumsuzluk + zaman + kişi eki) |
| `zaman.py` | Zaman ifadeleri: gün, hafta, gün adı, tarih, gün dilimi, yazıyla saat |
| `risk.py` | Riskli dolandırıcılık/baskı kalıpları |
| `duzeltme.py` | Kendini düzeltme işareti ("olası düzeltme") |
| `maskeleme.py` | Kişisel veri maskeleme (kimlik numaralı etiketler) |
| `cizelge.py` | Konuşmacı zaman çizelgesi (tespit değil, inceleme yardımı) |
| `kappa.py` | Etiketleyiciler arası uyum (Cohen's kappa) |
| `etiketleme_kiti.py` | İkinci etiketleyici için boş sayfa üretir ve kappa ile karşılaştırır |
| `kabul_denemesi.py` | Belgenin 7. bölümündeki deneme tablosunu bugünkü kodla yeniden üretir |
| `degerlendir.py` | Etiketli veride kural, hibrit (`--ai-yerel`, `--ai-nli`) ve `--risk` ölçümü |
| `testler*.py` | 401 birim ve entegrasyon testi (`testler_fizibilite.py`, `testler_risk.py`, `testler_nli.py`, `testler_v2.py` vb.) |
| `sorusturma_celiski.spec`, `paketle_exe.bat` | Tek dosya taşınabilir Windows `.exe` paketleyici (PyInstaller) |
| `rapor_olustur.py` | Sürüm raporunu komut çıktılarından üretir (HTML, isterse PDF) |
| `veri/` | Kurgusal veri setleri ve etiketleme kılavuzu |
| `olcumler/` | Ölçüm çıktıları |

## Sürüm notları

**v0.1.4.** Morfolojik çözümleme. Önce yeni görülmemiş test seti v5 yazılıp kaydedildi ve v0.1.3
ile ölçüldü, sonra kabul testleri (`testler_v014.py`, v0.1.3'te 11/19 kırmızı), en son çözümleyici
yazıldı.

- `morfoloji.py`: 23 köklü sözlük yerine ek zinciri sondan soyuluyor: gövde + [olumsuzluk /
  yeterlilik] + geçmiş / şimdiki / gelecek + kişi eki. "suladım / sulamadım", "dans ettim / dans
  etmedim", "bekliyorum / beklemiyorum" artık tanınıyor.
- Kök anahtarı: son ünlü düşer, sondaki d → t ("bekledim" = "bekliyorum", "ettim" = "ediyorum").
- Birleşik geçmiş ("gidiyordum", "görmüştüm") geçmiş sayılıyor.
- Adla karışmaya karşı: ünsüz ve ünlü uyumu, "-ydı" ek-fiili, sıfat ekleri, küçük ad listesi.
- Risk modülü değişmedi.

**v0.1.3.** v3 test setinin gösterdiği küçük kural hataları düzeltildi. Önce yeni görülmemiş test
seti v4 yazılıp kaydedildi, sonra kabul testleri (`testler_v013.py`, v0.1.2'de 15/24 kırmızı), en
son kurallar değişti.

- Hafta → gün kapsaması: "hafta sonu" ⊇ cumartesi/pazar, "hafta içi" ⊇ pazartesi–cuma, "geçen
  hafta" ⊇ "geçen hafta salı". Zaman modülü "hafta sonu", "hafta içi" ve haftası belli günü okuyor.
- Geniş zarflı şimdiki olumsuz ("aylardır görmüyorum") geçmiş olumluyu kapsıyor; "gündür, aydır,
  yıldır" tanınıyor; kısa süre yalnız dün ve bugünü kapsıyor.
- "henüz" bağlam sayılmıyor. "Size" = "hesabınıza", "bana" = "hesabıma" (#72 düzeldi).
- Risk: tuş adı ("gönder tuşuna") istek sayılmıyor; "şifre istemez" ve "kart bilgilerinizi
  vermeyin" koruyucu uyarı olarak tanınıyor.
- Bilerek yapılmayan: kök listesini büyütmek (plan morfolojik çözümleyici).

**v0.1.2.** v2 test setinin gösterdiği genel hatalar düzeltildi. Önce yeni görülmemiş test seti v3
yazılıp kaydedildi, sonra kurallar değişti.

- Evrensel inkâr ("kimse, hiçbir yer / şey") olumsuz iddiada her olumlu bağlamı kapsar.
- Geniş zaman zarfları ("yıllardır, uzun zamandır, hiçbir zaman") bağlam sayılmıyor ve önceki yan
  cümlenin zamanını devralmıyor.
- Yönlü zaman: olumsuzun zamanı olumluyu kapsıyorsa çift karşılaştırılıyor (güç en fazla "orta").
- Yeterlilik eki: "bulamadım" olumsuz, "bulabildim" olumlu.
- Risk: konuşmacı kendi eylemini anlatıyorsa kalıplar puan vermiyor.
- Bilerek yapılmayanlar: kök listesini büyütmek (v3 sayısını şişirirdi; plan morfolojik
  çözümleyici), "kafedeydim" / "kafeye gitmedim" türü yer ↔ eylem kuralı, "olay günü" zamanı.

**v0.1.1.** Belgenin 7. bölümündeki düzeltme planı uygulandı.

- Zaman kuralı değişti: iki zaman da belliyse yalnız eşit olanlar karşılaştırılır. Yazıyla saat
  ("saat sekizde"), "geçen / bu hafta" ve yan cümle düzeyinde zaman eklendi.
- Soru, tahmin ve tırnak içi cümleler iddia sayılmıyor. Geçmiş ile gelecek ayrıldı. Kişi eki
  karşılaştırılıyor. Belirsiz "O" öznesi atlanıyor.
- Tamlama ("Ali'nin kardeşi") artık tek başına "Ali" sayılmıyor. Olumsuz ifade olumludan daha
  darsa çelişki sayılmıyor. Kesme işaretli yer adları eklendi ("Ankara'daydım").
- Risk modülü kelimeye bakıyor. ı/i farkı aramada yok sayılıyor ("IBAN"). "değil / yok" olumsuzu
  sayılıyor. Tek başına "hemen" puan vermiyor. Yeni kalıplar, maske etiketleri ve koruyucu uyarı
  ayrımı eklendi.
- Okuma: konuşmacı adı büyük/küçük harf duyarsız, "Dr." gibi kısaltmalarda cümle bölünmüyor,
  atlanan satırlar ve UTF-8 olmayan dosya için uyarı veriliyor, tek harfli ekler gövdeden
  soyulmuyor.
- Çıktı başlığı "OLASI TUTARSIZLIKLAR" oldu. Düzeltme etiketi ve kişisel veri maskeleme
  `calistir.py`'ye bağlandı.
- Yeni veri seti (v1), etiketleme kılavuzu, `baglam_yetersiz` etiketi ve ayrı risk ölçümü
  eklendi.

## Lisans

MIT. Ayrıntı için [LICENSE](LICENSE) dosyasına bakın.
