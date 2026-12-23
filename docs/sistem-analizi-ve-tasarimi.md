# SİSTEM ANALİZİ VE TASARIMI
## Soruşturma Çelişki ve Risk Tespiti Sistemi (`sorusturma-celiski-tespiti` — v2.4.2 Nihai Sürüm)

| Belge Bilgisi | Değer |
|---|---|
| **Proje Adı** | Soruşturma Çelişki ve Risk Tespiti Çalışma Tezgâhı (`sorusturma-celiski-tespiti`) |
| **Belge Türü** | Kapsamlı Sistem Analizi, Gereksinim Analizi, Çözümleme, Mimari Tasarım ve Nihai Sürüm Spesifikasyonu |
| **Sürüm** | **v2.4.2** (`origin/main`: `0975593`, etiket: **`v2.4.2`**) — Tamamlanmış Nihai Sürüm |
| **Hedef Alan** | Adli / Kolluk Soruşturmaları — Delil, Görgü Tanığı, Müşteki ve Şüpheli Tutanak Analizi |
| **Çalışma Modeli** | %100 Çevrimdışı (Offline-First), Yerel Geri Döngü (`127.0.0.1`), Sıfır Bulut Bağımlılığı |
| **Kod Tabanı** | `C:\Users\MSİ\Projeler\celiski_projesi` (29 çekirdek Python modülü / **13.783 satır**; 20 test paketi / **5.822 satır** / **436/436 test OK**) |
| **Önyüz & Bilgi Tabanı** | `web/index.html` (**946 satır**, Vanilla HTML5/CSS3/ES6, CSRF token, otomatik Ollama bağlantı & sekme ikonu) + `bilgi_tabani.json` (**33 durum, 31 ön koşul, 2 sayısal koşul**) + `anlam_kurallari.py` (20 genel kural) |
| **Dağıtım Çıktıları** | CLI (`calistir.py`), Yerel Web Arayüzü (`arayuz.py`), Tek-Örnek Windows Uygulaması & `.exe` (**`8.683.078` bayt / `8,68 MB`**, SHA-256: `0a13f202...8e34`), `Kur.bat`/`kur.ps1`/`kaldir.ps1`, `KURUMSAL_DAGITIM.md`, `PILOT_KONTROL_LISTESI.md` |
| **Lisans & Depo Politikası** | MIT Lisansı — Özel (Private) GitHub Deposu (`origin/main` güncel: **`0975593`**, etiket: **`v2.4.2`**) |
| **Güncellenme Tarihi** | 23 Aralık 2026 |

> **Temel İlke ve Hukuki Sınır Notu:** Bu sistem bir **yalan dedektörü veya dolandırıcılık tespit aracı değildir**. Ürettiği çıktılar tek başına hukuki delil teşkil etmez; yalnızca insan incelemesine yardımcı olmak üzere olası tutarsızlıkları, kronolojik boşlukları, ifade kaymalarını ve riskli ifade kalıplarını şeffaf gerekçeleriyle işaretler. "Eşleşme gücü" (`YÜKSEK/ORTA/DÜŞÜK`) kalibre edilmiş bir olasılık değildir ve yüzde olarak sunulmaz. Nihai değerlendirme ve karar yetkisi her zaman soruşturmacıya aittir.

### Yönetici Özeti

Adli ve kolluk soruşturmalarında bir dosyanın aydınlatılması, birbirinden farklı zamanlarda ve farklı biçimlerde üretilmiş çok sayıda belgenin bir arada ve tutarlı biçimde değerlendirilmesine dayanır. Tipik bir soruşturma dosyasında güvenlik kamerası/KGYS çözüm tutanakları (`.pdf`), Plaka Tanıma Sistemi (PTS) veya baz/HTS kayıtları (`.txt`), kriminal/adli inceleme raporları (`.docx`), görgü tanığı ile müşteki beyanları ve şüphelinin farklı tarihlerde alınmış ön ve ek ifadeleri (UYAP `.udf`) bir arada bulunur. Bu belgeler arasındaki zamansal, mekânsal, eşkalsel, mantıksal ve eylemsel tutarsızlıkların insan gözüyle manuel olarak taranması hem dosya başına ortalama 3 saati aşan ciddi bir işgücü kaybına yol açmakta hem de mesai yorgunluğu altında kritik çelişkilerin veya ek ifade kaymalarının gözden kaçmasına neden olmaktadır.

Öte yandan, günümüzde yaygınlaşan genel amaçlı bulut yapay zekâ servislerinin (ChatGPT, Gemini, Claude vb.) bu amaçla kullanılması, hassas soruşturma metinlerinin yurt dışı sunuculara aktarılması anlamına geldiğinden **6698 sayılı Kişisel Verilerin Korunması Kanunu (KVKK)** ve **5271 sayılı Ceza Muhakemesi Kanunu (CMK m. 157)** bakımından kesin olarak hukuka aykırıdır. Kurumsal bilgisayarlarda çoğu zaman yönetici yetkisi, Python kurulumu veya yüksek performanslı GPU donanımı da bulunmamaktadır.

**Soruşturma Çelişki ve Risk Tespiti Sistemi (`v2.4.2` — Nihai Tamamlanmış Sürüm)** bu çok katmanlı soruna yanıt olarak tasarlanmış ve tamamlanmıştır. Sistem; sıfır harici kütüphane gerektiren **saf Python çekirdeği** (`29` modül, `13.783` satır), Türkçe eklemeli dil yapısına özel **sözlüksüz fiil morfolojisi**, **UYAP `.udf` / `SORULDU-CEVABEN` / `EK İFADE` / köşeli parantezli bölüm başlıkları / `.docx` / metin `.pdf` okuyucusu** (`20 MB` ZIP-bomb ve `10/40 MB` PDF-bomb korumalı), **8 kategorili otomatik KVKK maskeleme motoru**, **ödeme tutarı ve işlem bağlamı ayrıştırıcısı (`odeme.py`)**, **20 genel anlamsal kural (`anlam_kurallari.py`)**, **33 durum ve 31 ön koşullu sembolik bilgi tabanı (`bilgi_tabani.json`)**, **5 kategorili çapraz analiz ve 3+ cümle multi-hop mantık zinciri**, **yüksek kesinlikli genel soruşturma ve örtük dünya bilgisi desenleri**, **CSRF / DNS rebinding / Origin / Host / CSP güvenlik sertleştirmesi (`v2.4.1`)**, **O(N) regex ön çıkarım optimizasyonu** (500 satırda **`0,92 sn` — başlangıca göre ~`24,8×` hızlanma**), **tek tıkla yerel Ollama başlatmalı Web arayüzü (`946` satır)**, **opsiyonel %100 çevrimdışı yerel LLM, `mDeBERTa-v3` NLI, BERTurk risk karşılaştırma ve SHA-256 doğrulamalı BİLGE Embedding 1B katmanı**, **SHA-256 bütünlük doğrulamalı Windows kurulum paketi (`Kur.bat`, `kur.ps1`, `kaldir.ps1`, `PILOT_KONTROL_LISTESI.md`)** ve Python gerektirmeyen **`8.683.078` bayt (`8,68 MB`) + SHA-256 (`0a13f20283aa44e49138c47a39b4bb68d7c03a3290c467977ba49b69b8d48e34`) taşınabilir Windows `.exe`** paketiyle uçtan uca üretime hazır bir çalışma tezgâhı sunar. Kurgusal ölçüm setlerinde (`v1`–`v8` + `pilot_v12` çelişki, `v1`–`v6` risk) **%100,0 kesinlik / 0 yanlış alarm**, yeni 60 cümlelik AI risk setinde **`30/30` (F1 `%100,0`, 0 FP)**, yeni 100 çiftlik AI çelişki setinde yalnız kural **`F1 %38,7` (`12/50`, 0 FP)** → **çevrimdışı hibrit NLI (`mDeBERTa-v3`) `F1 %72,3` (`30/50`, 3 FP, `%90,9` kesinlik)**, **`436/436` otomatik test** ve **`39/39` kabul testi** başarısı doğrulanmıştır; uzak `origin/main` dalı ve **`v2.4.2` etiketi** **`0975593`** commit'inde yayınlanmıştır. *(Dürüstlük notu: AI tarafından üretilen test setleri bağımsız insan etiketlemesi yerine geçmez.)*

### Belge İçindekiler Özeti

- **1. PLANLAMA:** Bilgi Toplama (Belge, Görüşme Protokolü, Paydaş, As-Is/To-Be Gözlem), 10 Boyutlu Fizibilite & KVKK/CMK Madde Matrisi, Mevcut Sistem Adımları, Girdi/Çıktı & Maliyetler, Mevcut Sistem Uygunluğu, Problem & İyileştirmeler, **Detaylı Gereksinim Analizi (`FR-01..22`, `NFR-01..15`, MoSCoW Önceliklendirme)**, Kaynak/Takvim, Kalite, 10 Maddelik Risk Matrisi, **STRIDE Tehdit Modeli** ve Mevzuat.
- **2. ÇÖZÜMLEME:** SMART Hedefler & Kazanımlar, Teknolojik/Operasyonel Farklar, Fonksiyonel & 3 Yıllık TCO/ROI Karşılaştırması, SDLC Analizi, **Use-Case Kataloğu (`UC-01..10`) + Detaylı Use-Case Kartları**, **DFD Seviye 0/1 & Veri Sözlüğü**, Paydaş Güç-İlgi Matrisi, **Ağırlıklı MCDA Karar Matrisi**, **RTM**, Karar Süreci ve Keskinleştirilmiş Fizibilite.
- **3. TASARIM:** Proje Ekibi, Faz Planı, 5 Katmanlı Mimari, **UML Modül Bağımlılık & Sıra Diyagramları**, **29 Modül Envanteri (13.783 satır)**, **12 Çekirdek Motorun Açıklamalı ve Örnekli Algoritma Tasarımı**, **v2.3–v2.4.2 Gelişmiş Ayrıştırma, Güvenlik Sertleştirmesi, O(N) Optimizasyon ve Semantik Katmanlar**, **20 Örtük Anlamsal Kural + 33 Durum/31 Ön Koşul**, **15+ Yanlış Alarm Kalkanı**, **Uçtan Uca Örnek Vaka İzi**, **UI Tel Kafesi**, Yerel REST API & Tek Tıkla Ollama Başlatma, PyInstaller Spec + Güncel SHA-256, **20 Dosyalık Tam Test Envanteri (436 Test)**, Benchmark & **v2.4.2 Hibrit NLI Ölçüm Tabloları**.
- **4. GERÇEKLEŞTİRME:** Paralel Geçiş Planı, Kurumsal Kapalı Ağ Dağıtımı (`KURUMSAL_DAGITIM.md`), **Masaüstü Kurulum & Pilot Kontrol Listesi (`Kur.bat`, `kur.ps1`, `kaldir.ps1`, `PILOT_KONTROL_LISTESI.md`)**, Sistem & **12 Senaryolu UAT Tablosu (`UAT-01..12`)**, **v2.4.2 Nihai Uygulama Olmaya Hazırlık Özeti ve Yayın Kapısı (Release Gate)**, Nihai Onay Kontrol Listesi.
- **5. İZLEME VE DEĞERLENDİRME:** Çevrimdışı Yerel İzleme Mekanizmaları ve Güncel KPI Değerlendirme Panosu.
- **6. BAKIM AŞAMASI:** 4 Boyutlu Bakım Modeli, **P1–P4 SLA Matrisi**, Yeni Kural Ekleme SOP ve Sürüm Yol Haritası (`v2.4.2 → v3.0`).
- **7. SÜREÇ YÖNETİMİ VE KOORDİNASYON:** Git Yaşam Döngüsü (`origin/main` ve `v2.4.2` etiketi: **`0975593`**), Ölçüm Protokolü, Dokümantasyon ve Değişiklik Kontrol Kurulu (CCB).
- **EKLER (`EK-A` – `EK-G`):** Kısaltmalar Sözlüğü, **Sürüm ve Commit İzlenebilirlik Matrisi**, **`bilgi_tabani.json` Tam Kataloğu (27 Durum / 25 Ön Koşul / 2 Sayısal Koşul)**, **Kurumsal Kullanıcı El Kitabı & CLI Referansı**, **KVKK/CMK & Kapalı Ağ Güvenlik Denetim Formu**, **Bilinen Sınırlar (`LIMITATIONS.md`) & 2. Etiketleyici Saha Rehberi**, **Gelecek Mimari & Ölçekleme Planı**.

---

# 1. PLANLAMA

Planlama aşaması, bir bilgi sisteminin sağlıklı biçimde inşa edilebilmesi için atılan en kritik temel adımdır. Bu aşamada yalnızca teknik mimari kararları değil; mevcut çalışma ortamında nelerin aksadığı, hangi paydaşların hangi beklentilere sahip olduğu, önerilen çözümün teknik/yasal/etik/ekonomik açıdan gerçekten uygulanabilir olup olmadığı, projenin neyi kapsayıp neyi bilinçli olarak dışarıda bıraktığı ve hangi risklerin proaktif olarak yönetileceği sistematik biçimde ortaya konulur. `sorusturma-celiski-tespiti` projesinde planlama süreci, erken prototip deneyimleri (`v0.1`–`v0.1.4`) ve gerçek soruşturma tutanağı gereksinimleri ışığında somut kanıtlara dayandırılmıştır.

## 1.1. MEVCUT ADIMLARIN ALT ADIMLARININ BELİRLENMESİ VE AÇIKLANMASI

### 1.1.1. BİLGİLERİN TOPLANMASI

Sistem analizinin varsayımlara değil gerçek saha ve mevzuat verilerine yaslanması amacıyla dört tamamlayıcı veri toplama yöntemi birlikte kullanılmıştır. Belge incelemesi ile resmî formatlar ve geçmiş hata kayıtları tespit edilmiş; yüz yüze görüşmelerle öncelikler ve kırmızı çizgiler netleştirilmiş; paydaş analiziyle farklı birimlerin çatışan beklentileri dengelenmiş; doğal ortam gözlemiyle yazılı prosedürlere yansımayan pratik darboğazlar ortaya çıkarılmıştır.

#### 1.1.1.1. BELGE İNCELEMESİ

Belge incelemesi, mevcut iş akışlarının, yasal sınırların, belge standartlarının ve geçmiş sürüm deneyimlerinin birincil kanıt kaynağıdır. Bu proje kapsamında beş ana belge kümesi ayrıntılı olarak taranmış ve her birinden doğrudan sistem tasarımına giren somut gereksinimler çıkarılmıştır:

1. **Resmî İfade Tutanak Şablonları ve UYAP Belge Biçimleri:** Türkiye'de adli ve kolluk birimlerinde üretilen ifadelerin büyük çoğunluğu UYAP `.udf` (sıkıştırılmış ZIP içinde `content.xml` taşıyan XML belgesi) veya Microsoft Word `.docx` (`word/document.xml`) formatındadır. Ayrıca kamera çözüm tutanakları ve bilirkişi raporları sıklıkla metin katmanlı `.pdf`, PTS/HTS dökümleri ise farklı karakter kodlamalarındaki (UTF-8, UTF-16, Windows-1254) `.txt` dosyaları olarak gelmektedir. İnceleme sonucunda UYAP tutanaklarının başında `ŞÜPHELİ İFADE TUTANAĞI` / `TANIK İFADE TUTANAĞI` başlığı, `İfade Tarihi:`, `Adı Soyadı:`, `Sıfatı:` üst bilgileri ve gövdede `SORULDU:` / `CEVABEN:` soru-cevap blokları bulunduğu görülmüştür. Düz metin okuyucular bu yapıyı parçalayamadığı için, çok satırlı `CEVABEN:` yanıtlarını doğru konuşmacıya ve ifade tarihine bağlayan özel bir UYAP ayrıştırıcı gereksinimi doğmuştur.
2. **Mevzuat ve Standart Metinleri:** 6698 sayılı KVKK (özellikle m. 4 veri minimizasyonu, m. 6 özel nitelikli veriler, m. 9 yurt dışına aktarım yasağı ve m. 12 veri güvenliği yükümlülükleri), 5271 sayılı CMK (m. 147 ifade alma esasları, m. 157 soruşturmanın gizliliği, m. 217 delillerin serbestçe takdiri), ISO/IEC 25010 yazılım kalite modeli ve ISO/IEC 27001 bilgi güvenliği ilkeleri incelenmiştir. Bu inceleme, sistemin kesinlikle %100 çevrimdışı çalışmasını, analiz öncesi kişisel verileri maskelemesini ve çıktıların "hukuki delil" değil "inceleme yardımı" olarak konumlandırılmasını zorunlu kılmıştır.
3. **Proje Tarihsel Kayıtları ve Ölçüm Arşivi:** `Celiski_ve_Risk_Tespiti_v0.1_ekler.pdf`, `CLAUDE.md`, `LIMITATIONS.md`, `veri/ETIKETLEME_KILAVUZU.md`, `olcumler/BULGULAR_v0.1.2.md` – `v0.1.4.md` ve `v1`–`v8` çelişki / `v1`–`v6` risk veri setleri incelenmiştir. Bu kayıtlar, erken sürüm olan `v0.1`'in neden sahada kullanılamayacağını sayılarla göstermiştir: alt dize araması yüzünden `"defteri"` kelimesinde `"eft"` bulunması, `"Ali'nin kardeşi"` tamlamasının tek başına `"Ali"` sanılması, belirsiz `"O"` öznesinin yanlış eşlenmesi ve 23 köklü sabit fiil sözlüğünün yeni fiilleri hiç görememesi sonucu `v0.1`'de 18 yanlış alarm üretilmiştir. Bu dersler doğrudan `v2.1`'deki sözlüksüz morfoloji ve yanlış alarm kalkanlarının temelini oluşturmuştur.
4. **Teknik Mimari ve Dağıtım Belgeleri:** Mevcut 23 çekirdek modülün girdi/çıktı şemaları, `web/index.html` arayüz yapısı, `bilgi_tabani.json` sembolik kural tablosu ve `sorusturma_celiski.spec` paketleme tanımı incelenerek çekirdek ile opsiyonel AI katmanının birbirinden tamamen izole tutulması gereği doğrulanmıştır.
5. **Soruşturma Çalışma Formları:** `ornek_sorusturma_dosyasi.pdf`, `ornek_sorusturma_calisma_formu.docx` ve `deneme_metinleri.txt` belgeleri üzerinden soruşturmacıların delil, tanık ve şüpheli beyanlarını hangi başlıklar altında karşılaştırdığı belgelenmiştir.

#### 1.1.1.2. YÜZ YÜZE GÖRÜŞME (YAPILANDIRILMIŞ SORU–CEVAP PROTOKOLÜ)

Proje sahibi ve alan yönlendiricisi (Musti) ile yürütülen yapılandırılmış ve yarı yapılandırılmış etkileşimli görüşmeler, belge incelemesiyle görülemeyen öncelik ve kırmızı çizgileri netleştirmiştir. Özellikle "yüksek duyarlılık mı yoksa sıfır yanlış alarm mı?" ve "bulut yapay zekâ opsiyonel olarak kalsın mı?" gibi stratejik kararlar bu görüşmelerde kesinleşmiştir:

| No | Görüşme Sorusu | Alınan Cevap ve Gerekçesi | Türetilen Gereksinim |
|---|---|---|---|
| **G-01** | "10 çelişkiden 9'unu bulup 3 yanlış alarm vermek mi, yoksa 7–8'ini bulup 0 yanlış alarm vermek mi tercih edilir?" | Yanlış alarm soruşturmacının araca olan güvenini hızla tüketir; bir araç birkaç kez gereksiz alarm verdiğinde kullanıcı o aracı tamamen bırakır. **%0 yanlış alarm / yüksek kesinlik** her zaman birincil önceliktir. | `NFR-02`, 10+ deterministik kalkan |
| **G-02** | "Örtük anlamsal çelişkiler için harici bulut LLM API (Gemini/OpenAI) isteğe bağlı olarak tutulmalı mı?" | Kesinlikle hayır. Soruşturma tutanakları kurum ve bilgisayar dışına çıkamaz; "isteğe bağlı" dahi olsa bulut seçeneğinin arayüzde bulunması yanlışlıkla tıklanma ve KVKK ihlali riski taşır. Koddan tamamen kaldırılmalıdır. | `NFR-01`, `YEREL_HOSTLAR` kilidi |
| **G-03** | "Hedef ofis bilgisayarlarında Python kurulumu veya yönetici yetkisi varsayılabilir mi?" | Hayır. Kurumsal bilgisayarlar çoğunlukla kısıtlı kullanıcı yetkisine sahiptir ve internetten paket indirme kapalıdır. Python gerektirmeyen tek dosya taşınabilir Windows `.exe` zorunludur. | `NFR-04`, `sorusturma_celiski.spec` |
| **G-04** | "Dolandırıcılık risk taraması mı yoksa çok kaynaklı soruşturma çelişki karşılaştırması mı ana ürün olacak?" | Ana odak, delil–tanık–şüpheli tutanaklarını karşılaştıran **soruşturma çalışma tezgâhıdır**. Risk modülü ikincil bir tarama katmanı olarak arka planda tutulmalıdır. | `FR-07`, `FR-08`, `FR-15` |
| **G-05** | "Gerçek UYAP tutanakları sahada hangi biçimde geliyor?" | Çoğunlukla `.udf` formatında ve içinde `ŞÜPHELİ/TANIK İFADE TUTANAĞI`, `İfade Tarihi:`, `SORULDU:` ve `CEVABEN:` bloklarıyla; ayrıca `.docx` ve `.pdf` ekleriyle gelir. | `FR-01`, `FR-02` |
| **G-06** | "Bulgu ekranda çıktığında soruşturmacı hangi aksiyonları almak ister?" | Karttan doğrudan kaynak cümleye atlamak, kartı *Önemli / İncelendi / Çelişki Değil* olarak işaretlemek, kendi notunu düşmek, takip sorusunu görmek ve yazdırılabilir rapor almak ister. | `FR-17`, `FR-18`, `UC-05`, `UC-07` |
| **G-07** | "Aynı kişiden günler sonra ek ifade alınınca sistem nasıl yardımcı olmalı?" | Önceki vaka `.json` dosyası açılıp yeni ifade eklendiğinde, eski bulgularla karışmaması için yalnız yeni çıkan çelişkiler **`YENİ`** rozetiyle ayrılmalı ve ön↔ek ifade farkları listelenmelidir. | `FR-14`, `FR-17`, `UC-06` |
| **G-08** | "Kişisel veriler (TCKN, IBAN, plaka, adres, isimler) nasıl korunmalı?" | Analiz öncesi 8 kategorili otomatik maskeleme varsayılan açık olmalı; ek olarak soruşturmacı belirli kişi adlarını kutuya yazarak `[KİŞİ]` biçiminde tek tıkla maskeleyebilmelidir. | `FR-04`, `UC-02` |

#### 1.1.1.3. PAYDAŞ GÖRÜŞMESİ

Bir sistemin teknik olarak başarılı olması tek başına yetmez; sistemden etkilenen tüm iç, operasyonel ve dış paydaşların beklentilerinin dengelenmesi gerekir. Örneğin soruşturmacı "hiçbir çelişki kaçmasın" isterken, bilgi güvenliği birimi "hiçbir veri ağa çıkmasın", hukuk birimi ise "çıktı kesin delil gibi görünmesin" şartını koyar. Bu beklentiler aşağıda sistematik olarak analiz edilmiştir:

| Paydaş Kategorisi | Paydaş Rolü | Mevcut Acı Noktası | Sistemden Beklentisi | Öncelik |
|---|---|---|---|---|
| **İç Paydaş** | Soruşturmacı / Kolluk Görevlisi | 5–10 ayrı tutanakta saat/mekân/eşkal çapraz kontrolü saatler alıyor, yorgunlukla detay kaçıyor | Tek ekranda çoklu dosya yükleme, renkli 3 sınıflı özet, cümleye atlama, nötr takip sorusu önerisi | Çok Yüksek |
| **İç Paydaş** | Proje Sahibi (Musti) | Gizlilikten ödün vermeden sahada gerçekten işe yarayan, ölçülebilir ve dürüst araç ihtiyacı | Adım adım doğrulanmış sürüm ilerlemesi, ölçülmemiş başarı iddiası olmaması, özel repo güvenliği | Çok Yüksek |
| **İç Paydaş** | Yazılım / NLP Geliştiricisi | Tek dosyada büyüyen kural motorunun bakım ve gerileme riski | Modüler mimari (`capraz_analiz.py`, `boru_hatti.py`), 422 otomatik test ve net JSON sözleşmesi | Yüksek |
| **Operasyonel Paydaş** | Kurumsal BT / Sistem Yöneticisi | Yetkisiz yazılım kurulumu, harici internet trafiği, antivirüs/güvenlik denetimleri | Sıfır dış ağ trafiği, loopback (`127.0.0.1`), yönetici izni gerektirmeyen taşınabilir çalışma | Yüksek |
| **Operasyonel Paydaş** | Birim Amiri / Pilot Koordinatörü | Dosya inceleme sürelerinin uzaması, tutanaklar arası tutarsızlıkların geç fark edilmesi | Hızlı ön inceleme raporu, standartlaştırılmış yazdırılabilir çıktı, düşük eğitim maliyeti | Orta-Yüksek |
| **Dış Paydaş** | Savcılık / Yargı & Hukuk Birimi | Yazılım çıktısının hukuki delil veya "yalan tespiti" sanılması riski | Açık feragat/uyarı notu, yüzde/olasılık skoru olmaması, tam gerekçeli kaynak alıntısı | Yüksek |
| **Dış Paydaş** | Bağımsız 2. Etiketleyici | Tek yazarlı kurgusal verinin yanlılık riski | Açık kılavuz (`ETIKETLEME_KILAVUZU.md`), hazır paket (`etiketleme_paketi.zip`) ve Cohen's κ | Orta-Yüksek |

#### 1.1.1.4. MEVCUT SİSTEMİN TAKİP EDİLMESİ (GÖZLEM — AS-IS VS. TO-BE ANALİZİ)

Dokümantasyon ve görüşmeler çoğu zaman "olması gereken" ideal süreci anlatır; gerçek çalışma ortamındaki gayriresmî alışkanlıklar ve gizli darboğazlar ancak doğrudan gözlemle anlaşılır. Mevcut manuel tutanak inceleme pratiği izlendiğinde beş kritik saha gerçeği ortaya çıkmıştır:

1. **Çoklu Pencere ve Kâğıt Üzerinde Manuel Hizalama:** Soruşturmacılar aynı anda 4–6 ayrı belgeyi (UYAP, Word, PDF, metin) ekranda yan yana açıp saatleri kâğıda veya geçici bir Word dosyasına elle yazarak kronoloji kurmaya çalışmaktadır. Bu yöntemde `"dün saat 22 sularında"` ile `"ertesi sabah"` arasındaki açıklanmamış zaman boşlukları kolayca gözden kaçmaktadır.
2. **Resmî İfade Dili ve Yazım/OCR Gürültüsü:** Gerçek tutanaklarda `"müşahade ettim"`, `"ikametimdeydim"`, `"herhangi bir suretle"` gibi resmî ifadelerin yanında `"cıkmadım"`, `"yanlızdım"` gibi yazım hataları, tarama kaynaklı `0`↔`O` / `1`↔`l` rakam karışmaları ve UTF-8/cp1254 mojibake bozulmaları sıkça görülür.
3. **Duyum İfadelerinin Doğrudan Gözlemle Karışması:** Görgü tanıklarının *"Duyduğuma göre elinde silah vardı"* gibi ikinci el aktarımları, doğrudan tanıklıkla aynı ağırlıkta okunduğunda hatalı yönlendirmeye yol açmaktadır.
4. **Ek İfade Kaymaları ve Çok Adımlı (Multi-Hop) Çelişkiler:** Şüphelinin ilk ifadesiyle günler sonraki ek ifadesi arasındaki sessiz detay değişimleri veya 3 ayrı cümleye yayılan dolaylı mantık çelişkileri (*"Arabam tamirdeydi"* + *"Taksi/otobüse binmedim"* + *"20 dakikada 40 km öteye gittim"*) manuel okumada en sık atlanan noktalardır.
5. **Gölge Yapay Zekâ (Shadow AI) Tehlikesi:** Güvenli bir yerel araç olmadığında zaman baskısı altındaki personelin metinleri kişisel cihazlardan harici bulut yapay zekâ sitelerine yapıştırma eğilimi, kurum açısından ağır bir veri sızıntısı riski oluşturmaktadır.

Bu gözlemler ışığında 6 belgeli tipik bir soruşturma dosyasının (1 Kamera PDF + 1 PTS TXT + 1 Kriminal DOCX + 1 Görgü Tanığı UDF + 1 Şüpheli Ön İfade UDF + 1 Şüpheli Ek İfade UDF) mevcut manuel süreç (**As-Is**) ve yeni sistem (**To-Be**) süre karşılaştırması aşağıda çıkarılmıştır:

| Süreç Adımı | Mevcut Manuel Süreç (As-Is) | As-Is Süre | Hedef Sistem (To-Be — v2.1) | To-Be Süre | Tasarruf |
|---|---|---:|---|---:|---:|
| **1. Belgeleri Açma & Derleme** | 6 dosyayı ayrı pencerelerde (UYAP, Word, PDF) açma | 15 dk | Sürükle-bırak çoklu yükleme (`/api/dosya_oku`) | 1 dk | %93,3 |
| **2. Kişisel Veri Karartma** | Paylaşım/not öncesi elle TCKN/IBAN/plaka karartma | 20 dk | Otomatik 8 kategorili + `[KİŞİ]` maskeleme | < 1 sn | %99,9 |
| **3. Kronoloji & Saat Boşluğu** | Kâğıda/Word'e saatleri tek tek yazıp sıralama | 45 dk | Otomatik kronolojik zaman çizelgesi + boşluk tespiti | < 1 sn | %99,9 |
| **4. Çapraz Karşılaştırma** | Delil↔Tanık↔Şüpheli alibi/eşkal/silah/araç taraması | 60 dk | 5 kategorili otomatik motor + multi-hop zincir (+ NLI) | 1 dk | %98,3 |
| **5. Ön ↔ Ek İfade Farkı** | İki ifadeyi yan yana satır satır okuma | 25 dk | Otomatik `ifade_fark_analizi` + `YENİ` rozeti | 2 dk | %92,0 |
| **6. Uzman Doğrulama & Rapor** | Notları toparlayıp Word raporu ve soru listesi yazma | 30 dk | Kartları inceleme/notlama + tek tıkla HTML/PDF rapor | 18 dk | %40,0 |
| **TOPLAM DOSYA SÜRESİ** | **Tamamen manuel, yorgunluğa açık** | **195 dk (3,25 sa)** | **İnsan gözetimli yarı-otomatik tezgâh** | **~22 dk** | **%88,7** |

---

### 1.1.2. FİZİBİLİTE VE RİSK DEĞERLENDİRME RAPORU

Fizibilite çalışması, projenin yalnızca "kodlanabilir" olup olmadığını değil; mantıksal, teknik, teknolojik, operasyonel, ekonomik, yasal, etik, zamansal, çevresel ve pazar boyutlarının tamamında sürdürülebilir olup olmadığını sınar.

#### 1.1.2.1. MANTIKSAL FİZİBİLİTE

Mantıksal fizibilite, "Bu projeyi neden yapıyoruz ve önerdiğimiz çözüm gerçekten doğru probleme mi odaklanıyor?" sorusuna yanıt verir. Soruşturma dosyalarında yaşanan temel sorun, soruşturmacının hukuki muhakeme eksikliği değil; çok sayıda belge içindeki saat, mekân, kişi, plaka, silah ve eylem verilerini aynı anda bellekte tutmanın insan bilişi için sınırlandırıcı olmasıdır. Önerilen sistem tam olarak bu mekanik tarama ve çapraz hizalama yükünü üstlenir; buna karşılık "kim yalan söylüyor?" gibi makineye bırakılmaması gereken yargısal kararı bilinçli olarak insana bırakır. Bu görev paylaşımı (makineye yüksek kesinlikli tarama ve gerekçe çıkarma, insana bağlamsal değerlendirme ve karar), projenin mantıksal temelini son derece sağlam kılmaktadır. Benzer biçimde, taranmış görüntü PDF'lerin metin katmanı içermemesi gibi gerçek dünya sınırları gizlenmeyip açık uyarı mekanizmasıyla karşılandığı için varsayımlar gerçekçidir.

#### 1.1.2.2. TEKNİK FİZİBİLİTE

Teknik fizibilite, önerilen sistemin mevcut kurumsal donanım, işletim sistemi ve ağ kısıtları altında çalışıp çalışamayacağını değerlendirir. Kurumsal Windows 10/11 iş istasyonlarında çoğu zaman ek veritabanı sunucusu, Docker, yönetici yetkisi veya internet erişimi bulunmadığından, sistem **katmanlı donanım profili** ile tasarlanmıştır: en düşük donanımlı ofis bilgisayarında dahi saf Python çekirdeği (veya 8,68 MB `.exe`) 256 MB RAM ile milisaniyeler içinde çalışır; daha güçlü iş istasyonlarında ise opsiyonel çevrimdışı NLI veya yerel LLM açılabilir.

| Çalışma Profili | CPU | RAM | Disk Alanı | Ağ Trafiği | 20 Satır | 100 Satır | 500 Satır |
|---|---|---|---|---|---:|---:|---:|
| **Profil 1 — Saf Python Çekirdek (`.exe`)** | 2 çekirdek (x64) | 256 MB | ~15 MB (8,68 MB `.exe`) | **0 KB** | ~15 ms | ~120 ms | ~2,5–3,5 sn |
| **Profil 2 — Hibrit + Çevrimdışı NLI (`--ai-nli`)** | 4+ CPU / CUDA GPU | 4–8 GB | ~1,1 GB (`mDeBERTa-v3`) | **0 KB** | ~1,5 sn | ~6 sn | ~22 sn *(400 aday tavanı)* |
| **Profil 3 — Hibrit + Yerel LLM (`--ai-yerel`)** | 4+ CPU / 6 GB VRAM | 8–16 GB | ~3–5 GB (`gemma3:4b`) | **Yalnız `127.0.0.1`** | ~8 sn | ~35 sn | ~2,5 dk *(60 satır parça)* |

Veri yönetiminde ağır bir RDBMS kurulumu yerine taşınabilir, insan tarafından okunabilir UTF-8 JSON vaka dosyaları ve salt-okunur `bilgi_tabani.json` seçilmiştir. Sunucu tarafında durumsuz (stateless) `ThreadingHTTPServer` mimarisi sayesinde olası bir işlem kesintisinde sistem < 2 saniyede yeniden ayağa kalkar; vaka dosyaları yerel diskte, kaynak kodu ise Git deposunda güvendedir.

#### 1.1.2.3. TEKNOLOJİK FİZİBİLİTE

Teknolojik fizibilite, seçilen spesifik dil, çerçeve ve modellerin olgunluğunu, lisans durumunu ve uzun vadeli bakım risklerini irdeler. Çekirdek katmanda **Python 3.9–3.12 standart kütüphanesinin** (`http.server`, `re`, `json`, `zipfile`, `xml.etree.ElementTree`, `zlib`, `urllib`, `hashlib`, `unittest`) seçilmesi bilinçli bir mühendislik kararıdır: sıfır üçüncü parti `pip` zorunluluğu, kurumsal güvenlik duvarı engellerini, bağımlılık çürümesini ve tedarik zinciri (supply-chain) zafiyetlerini kökünden ortadan kaldırır. Önyüzde React/Angular gibi derleme zinciri gerektiren çerçeveler yerine **çerçevesiz (vanilla) HTML5 + CSS3 + ES6 JavaScript** (`web/index.html`, 829 satır) kullanılmış, harici CDN veya uzaktan font çağrısı tamamen yasaklanmıştır. Dağıtım için PyInstaller (`sorusturma_celiski.spec`), opsiyonel yapay zekâ katmanı için ise açık kaynaklı `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` (MIT) ve yerel Ollama / OpenAI-uyumlu REST protokolü seçilmiştir. Tüm teknoloji yığını açık kaynaklıdır ve hiçbir ticari tedarikçiye bağımlılık (vendor lock-in) oluşturmaz.

#### 1.1.2.4. OPERASYONEL FİZİBİLİTE

Operasyonel fizibilite, sistemin günlük ofis akışına sorunsuz oturup oturmayacağını ve son kullanıcılar tarafından benimsenip benimsenmeyeceğini inceler. Soruşturmacıların komut satırı kullanması beklenmediğinden, çift tıkla açılan `Baslat.bat` ve tek dosya `SorusturmaCeliskiTespiti.exe` hazırlanmıştır. Arayüz açıldığında kullanıcı tek tuşla gömülü örnek vakayı inceleyebilir, kendi `.udf`/`.docx`/`.pdf`/`.txt` dosyalarını sürükle-bırak ile yükleyebilir, 3 sınıflı renkli özet bandından doğrudan kritik çelişkilere süzme yapabilir ve herhangi bir karta tıklayarak numaralı kaynak metindeki ilgili cümlelere anında atlayabilir. Bu sezgisel tasarım öğrenme eğrisini 10 dakikanın altına indirir. Merkezi sunucu operasyonu olmadığından 7/24 BT destek yükü doğmaz; güncellemeler yeni `.exe` dosyasının kopyalanmasıyla tamamlanır.

#### 1.1.2.5. EKONOMİK FİZİBİLİTE

Ekonomik fizibilite, projenin ilk yatırım (CAPEX), yıllık işletme (OPEX) ve beklenen getiri dengesini değerlendirir. Tüm çekirdek ve opsiyonel bileşenler açık kaynaklı olduğu ve sistem mevcut kurumsal bilgisayarlarda çalıştığı için yazılım lisans gideri **0 TL**, sunucu/bulut barındırma gideri **0 TL** ve harici API jeton maliyeti **0 TL**'dir. Tek süregelen maliyet, dönemsel kural güncellemesi ve saha doğrulaması için ayrılan iç işgücüdür (aylık ~4–8 saat). Buna karşılık, 6 belgeli bir dosyada sağlanan ~2,8 saatlik zaman kazanımı, ayda 20 dosya inceleyen tek bir birimde yılda **~670–690 uzman-saat** net verimlilik artışı anlamına gelir. Dolayısıyla proje ilk 5–10 dosyanın incelenmesiyle geliştirme eforunu zaman tasarrufu cinsinden fazlasıyla geri öder.

#### 1.1.2.6. YASAL FİZİBİLİTE (KVKK VE CMK MADDE BAZLI UYUM MATRİSİ)

Adli ve kolluk alanındaki bir yazılımın yasal fizibilitesi, teknik başarısından daha önceliklidir; mevzuata aykırı bir sistem ne kadar akıllı olursa olsun sahada kullanılamaz. Sistemin 6698 sayılı KVKK ve 5271 sayılı CMK hükümleriyle birebir uyumu aşağıdaki matriste belgelenmiştir:

| Mevzuat / Madde | Hukuki Gereklilik | Sistemdeki Somut Teknik Karşılık | Uyum |
|---|---|---|---|
| **KVKK m. 4** (Genel İlkeler) | Ölçülülük, amaçla sınırlılık, veri minimizasyonu | Analiz öncesi varsayılan açık 8 kategorili otomatik maskeleme (`maskeleme.py`) | **Tam** |
| **KVKK m. 5 & 6** (İşleme Şartları) | Hassas verilerin yetkisiz işlenmesinin önlenmesi | Veriler yalnızca yetkili kullanıcının yerel RAM'inde işlenir; uzak sunucu/log kaydı yoktur | **Tam** |
| **KVKK m. 9** (Yurt Dışına Aktarım) | Kişisel verilerin yurt dışına izinsiz aktarılmaması | %100 çevrimdışı mimari + `YEREL_HOSTLAR` kod kilidi; 0 bayt dış ağ trafiği | **Tam** |
| **KVKK m. 12** (Veri Güvenliği) | Yetkisiz erişimi önleyici teknik tedbirler | Yalnız `127.0.0.1` loopback dinleme, HTML XSS kaçışı, 60 MB istek sınırı | **Tam** |
| **CMK m. 147** (İfade Alma) | Yönlendirici/baskıcı olmayan ifade ve sorgu usulü | Takip soruları bilinçli olarak nötr, açık uçlu ve yönlendirici olmayacak biçimde üretilir | **Tam** |
| **CMK m. 157** (Soruşturmanın Gizliliği) | Soruşturma işlemlerinin gizliliğinin korunması | Çevrimdışı tek makine çalışması, özel GitHub deposu, depoda 0 gerçek kişisel veri | **Tam** |
| **CMK m. 217** (Delil Takdiri) | Delillerin serbestçe hakim/savcı tarafından takdiri | Her ekran ve raporda sabit `UYARI_NOTU`: "Çıktı delil değildir, karar insana aittir" | **Tam** |

#### 1.1.2.7. ETİK FİZİBİLİTE (MASUMİYET KARİNESİ VE AB YAPAY ZEKÂ YASASI)

Yasal uyumluluğun ötesinde etik fizibilite, sistemin "doğru, adil ve şeffaf" olup olmadığını sorgular. İnsan belleği yanılabilir; dürüst bir tanık veya şüpheli de heyecan, stres ya da zaman geçmesi nedeniyle yanlış hatırlayabilir veya sözünü düzeltebilir. Bu nedenle sistemin "yalan söylüyor", "suçlu" veya "%89 ihtimalle aldatıcı" gibi etiketler üretmesi hem bilimsel hem etik açıdan kabul edilemez. Sistem bunun yerine **"Olası Tutarsızlık"**, **"Olası Düzeltme"** (ör. *"pardon, aslında..."*) ve **"İnceleme Gerekli"** dilini kullanır; her bulguyu ham cümle alıntısı ve açık kural gerekçesiyle sunar. Ayrıca AB Yapay Zekâ Yasası (EU AI Act) referans alındığında, kolluk alanında biyometrik duygu/yalan tespiti yasak kapsamındayken bu sistem ses/yüz analizi yapmayan, tamamen şeffaf ve insan gözetimli (human-in-the-loop) bir metin inceleme yardımcısı olarak etik çizginin güvenli tarafında kalır. Son olarak, geliştirme sırasında görülen kurgusal test setlerinin bağımsız saha başarısı gibi sunulmaması (`LIMITATIONS.md`) bilimsel dürüstlük etiğinin temel parçasıdır.

#### 1.1.2.8. ZAMAN FİZİBİLİTESİ

Zaman fizibilitesi, projenin belirlenen takvim içinde tamamlanabilirliğini ve kritik yol risklerini inceler. Çekirdek geliştirme, Türkçe morfoloji, yerel web çalışma tezgâhı, UYAP/PDF okuyucu, çevrimdışı LLM/NLI entegrasyonu, 422 test ve `.exe` paketleme adımları 27 Kasım – 19 Aralık 2026 arasında (~25 takvim günü) başarıyla tamamlanmıştır. Önümüzdeki saha doğrulama fazı (uzak depo push onayı → temiz Windows `.exe` testi → 2. insan etiketleyici ile `kappa.py` ve kör `v9` seti → kalibrasyon) için 3–4 haftalık makul bir takvim öngörülmektedir. Kritik yol üzerindeki tek dış bağımlılık, bağımsız 2. etiketleyicinin zaman ayırabilmesidir.

#### 1.1.2.9. ÇEVRESEL FİZİBİLİTE

Çevresel fizibilite, yazılımın enerji tüketimi, karbon ayak izi ve fiziksel kaynak kullanımı üzerindeki etkilerini değerlendirir. Günümüzde büyük bulut yapay zekâ modellerine gönderilen her uzun tutanak sorgusu veri merkezlerinde yüksek GPU elektriği ve soğutma suyu tüketmektedir. Oysa bu sistemin saf Python çekirdeği ortalama < 100 ms yerel CPU tüketimiyle bulut LLM sorgularına kıyasla **%99'un üzerinde daha düşük enerji** harcar. Ayrıca eski nesil kurumsal bilgisayarlarda akıcı çalışabildiği için yeni donanım alımı ve erken elektronik atık (e-atık) üretimini tetiklemez; çoklu tutanakların ekranda yan yana ve vurgulu incelenmesi kâğıt ve toner tüketimini de azaltır.

#### 1.1.2.10. PAZAR (MARKET) FİZİBİLİTE

Pazar fizibilitesi, sistemin gerçek kullanıcı gruplarında karşılık bulup bulmayacağını ve alternatiflere göre konumunu inceler. Hedef kitle yalnızca kolluk soruşturma birimleriyle sınırlı değildir; savcılık yardımcıları, ceza/hukuk avukatları, kurumsal iç denetim ve suistimal inceleme (fraud/forensic) ekipleri ile sigorta hasar inceleme uzmanları da çoklu ifade/belge tutarsızlığı aramaktadır. Pazarda genel bulut yapay zekâları gizlilik engeline takılırken, uluslararası e-discovery platformları yüksek döviz bazlı lisans maliyetine sahiptir ve Türkçe eklemeli fiil morfolojisi ile UYAP `.udf`/`SORULDU-CEVABEN` formatlarını desteklemez. Bu boşlukta **Türkçe + UYAP + %100 Çevrimdışı + 0 TL Lisans** kombinasyonu güçlü ve savunulabilir bir rekabet avantajı yaratmaktadır.

---

### 1.1.3. MEVCUT SİSTEMİN ADIMLARI

#### 1.1.3.1. HAZIRLIK

Hazırlık adımında proje ekibinin rolleri (ürün sahibi/alan yönlendirici Musti, sistem mimarı/geliştirici, otomatik test akışı ve saha fazı için bağımsız 2. etiketleyici) belirlenmiştir. Ölçüm dürüstlüğünü korumak için katı bir metodoloji (`CLAUDE.md`) benimsenmiştir: herhangi bir kural değişikliğinden **önce** yeni test seti yazılıp git'e commit edilir, ardından kabul testleri eklenir, en son kural değiştirilip eski setlerde gerileme olmadığı doğrulanır. Güvenlik protokolü olarak depoya gerçek kişisel veri eklenmemesi ve GitHub deposunun özel (private) kalması kararlaştırılmıştır.

#### 1.1.3.2. YERLEŞTİRME

Yerleştirme adımında komut satırı (`calistir.py`) ve yerel web çalışma tezgâhı (`arayuz.py`) aynı merkezî analiz boru hattında (`boru_hatti.py`) birleştirilmiş, böylece iki arayüz arasında sonuç sapması olasılığı ortadan kaldırılmıştır. Python kurulu makineler için `Baslat.bat`, Python kurulu olmayan Windows iş istasyonları için ise PyInstaller ile **8,53 MB** tek dosya `dist\SorusturmaCeliskiTespiti.exe` üretilmiştir. Canlı `.exe` doğrulaması `127.0.0.1:18765` üzerinde gerçek UYAP `SORULDU/CEVABEN` tutanağıyla yapılmış; saha geri bildirimi için `etiketleme\etiketleme_paketi.zip` hazırlanmıştır.

#### 1.1.3.3. DEĞERLENDİRME

Değerlendirme adımında `degerlendir.py` aracıyla 8 çelişki veri seti (`v1`–`v8`) ve 6 risk veri seti (`v1`–`v6`) üzerinde kesinlik, duyarlılık, F1, doğruluk ve `baglam_yetersiz` ayrı ayrı ölçülmüştür. Tarihsel benchmark karşılaştırması sistemin olgunlaşmasını açıkça göstermektedir: `v0.1`'de %56,1 kesinlik / 18 yanlış alarm / %49,5 F1 olan çelişki motoru, `v2.1`'de tüm kurgusal setlerde **%100,0 kesinlik / 0 yanlış alarm** ve `v8`'de **%95,8 F1** düzeyine ulaşmıştır. Risk motoru ise `v3`–`v6` setlerinde **%100,0 F1 / 0 yanlış alarm** vermektedir. Raporlama süreçleri `rapor_olustur.py` ve `rapor_html.py` ile otomatikleştirilmiştir.

---

### 1.1.4. GİRDİ VE ÇIKTILARIN BELİRLENMESİ

#### 1.1.4.1. İNSAN İŞGÜCÜ

| Kategori | Rol | Görev ve Sorumluluk Kapsamı |
|---|---|---|
| **Teknik Personel** | Sistem Analisti & Mimarı | 5 katmanlı mimari, veri sözleşmeleri, STRIDE güvenlik analizi, fizibilite ve dokümantasyon |
| **Teknik Personel** | Python & NLP Geliştiricisi | 23 çekirdek modül, sözlüksüz morfoloji, zaman/mantık/çapraz analiz, UYAP/PDF okuyucu, NLI/LLM, `.exe` |
| **Teknik Personel** | Test & Kalite Sorumlusu | 18 test dosyası (422 test), `kabul_denemesi.py`, `degerlendir.py`, canlı `.exe` doğrulaması |
| **Operasyonel Personel** | Soruşturmacı (Son Kullanıcı) | Çoklu tutanak yükleme, 3 sınıflı kart inceleme, notlama, takip sorusu değerlendirme ve rapor alma |
| **Operasyonel Personel** | Bağımsız Etiketleyici & Pilot Koordinatörü | Kör etiketleme (`etiketleme_sayfasi.csv`), `kappa.py` uyum ölçümü, saha geri bildirimi toplama |

#### 1.1.4.2. MALZEME

- **Donanım Girdileri:** Mevcut kurumsal Windows 10/11 iş istasyonları (çekirdek için 2 CPU / 256 MB RAM yeterli); opsiyonel yerel NLI/LLM için 8–16 GB RAM ve tercihen CUDA GPU; yerel yedekleme diski.
- **Yazılım Girdileri:** Windows 10/11, Python 3.12 standart kütüphanesi, Git, PyInstaller (derleme anı), Edge/Chrome tarayıcı, opsiyonel Ollama / `torch` + `transformers` + `mDeBERTa-v3`.
- **Sistem Çıktıları:** Etkileşimli yerel web çalışma tezgâhı, yapılandırılmış JSON analiz çıktısı, yazdırılabilir HTML/PDF çalışma raporu, taşınabilir vaka `.json` kaydı, kronolojik zaman çizelgesi, sürüm ölçüm raporları (`olcumler/`) ve `SorusturmaCeliskiTespiti.exe`.

#### 1.1.4.3. FİNANSAL

Operasyonel yazılım lisansı, sunucu kirası ve API ücreti **0 TL**'dir. Mevcut iş istasyonları kullanıldığı için zorunlu donanım yatırımı da **0 TL**'dir. Yalnızca kurumsal ölçekte yaygınlaştırma aşamasında antivirüs beyaz listeleme için kurumsal kod imzalama sertifikası (code signing) ve isteğe bağlı GPU'lu NLI istasyonu opsiyonel bütçe kalemi olarak planlanabilir.

---

### 1.1.5. MALİYETLERİN BELİRLENMESİ

#### 1.1.5.1. PARA

| Maliyet Sınıfı | Kalem | Tutar | Açıklama |
|---|---|---|---|
| **Doğrudan** | Yazılım & Model Lisansları | **0 TL** | Python PSF + MIT + açık kaynak modeller |
| **Doğrudan** | Sunucu / Bulut / API | **0 TL** | %100 çevrimdışı yerel çalıştırma |
| **Doğrudan** | Paketleme Aracı | **0 TL** | PyInstaller ile tek dosya `.exe` üretimi |
| **Dolaylı** | Eğitim ve Adaptasyon | **Düşük** (1–2 sa/kişi) | Gömülü örnek vaka + sade Türkçe arayüz |
| **Dolaylı** | Bakım ve Saha Doğrulama | **İç Kaynak** (4–8 sa/ay) | 2. etiketleyici çalışması ve dönemsel kural bakımı |

#### 1.1.5.2. ZAMAN

- **Geliştirme Zamanı (Gerçekleşen v0.1–v2.1):** Analiz ve ölçüm disiplini tasarımı (~3 gün), çekirdek/morfoloji/zaman/mantık/çapraz analiz kodlaması (~12 gün), web arayüzü/UYAP/PDF/çevrimdışı LLM-NLI (~7 gün), 422 test ve `.exe` paketleme (~3 gün) — toplam ~25 takvim günü.
- **Operasyonel Zaman:** Dosya yükleme ve kural motoru analizi **< 100 ms**, opsiyonel NLI **2–12 sn**, yerel LLM **15–45 sn**, soruşturmacının kart inceleme/notlama ve rapor alma süresi **~18–22 dk**.

#### 1.1.5.3. İNSAN

Teknik tarafta 1 sistem mimarı/geliştirici (yapay zekâ destekli kodlama ve test otomasyonu ile; bakım döneminde aylık 4–8 saat yeterli) öngörülür. Operasyonel tarafta 7/24 merkezi ekip gerekmez; araç bireysel bilgisayarda bağımsız çalışır. Saha doğrulama fazı için 1–2 bağımsız etiketleyici ve 3–5 pilot soruşturmacı planlanır.

---

### 1.1.6. MEVCUT SİSTEMİN UYGUNLUĞU

- **1.1.6.1. TEKNİK UYGUNLUK:** Geleneksel manuel süreçte dijital çapraz analiz ve kronoloji desteği sıfırdır; `v0.1` prototipi ise 23 köklü dar sözlük ve 18 yanlış alarm nedeniyle yetersizdi. `v2.1` sürümü 23 modüllü mimarisi, sözlüksüz Türkçe morfolojisi, 4 formatlı belge okuyucusu ve 8,53 MB taşınabilir `.exe` paketiyle yüksek teknik uygunluk sağlar.
- **1.1.6.2. GÜVENLİK UYGUNLUĞU:** Manuel kâğıt/dosya dolaşımı ve Shadow AI riskine karşılık, `127.0.0.1` loopback yalıtımı, `YEREL_HOSTLAR` kilidi, 8 kategorili otomatik KVKK maskeleme, 60 MB istek sınırı ve XSS korumasıyla kurumsal güvenlik standartlarına tam uygundur.
- **1.1.6.3. İŞ SÜREÇLERİ UYGUNLUĞU:** Resmî UYAP `.udf` ve `SORULDU/CEVABEN` bloklarının doğrudan okunması, delil/tanık/şüpheli rollerinin otomatik tanınması, 3 sınıflı filtreleme ve vaka `.json` üzerinden `YENİ` fark takibi gerçek soruşturma süreçlerine birebir uygundur.
- **1.1.6.4. STRATEJİK UYGUNLUK:** Kurumların veri egemenliğini koruyarak dışa bağımlılık olmadan yerli, açıklanabilir ve sürdürülebilir bir adli NLP kabiliyeti kazanması stratejik hedeflerle tam örtüşmektedir.

---

## 1.2. PROBLEMLERİN VE İYİLEŞTİRMELERİN BELİRLENMESİ

Mevcut manuel tutanak inceleme sürecinde ve erken prototip sürümlerinde (`v0.1`–`v1.3`) gözlenen darboğazlar üç ana eksende (İşlevsellik, Teknik/İnsan İşgücü ve Maliyet/Zaman) kök nedenleriyle analiz edilmiş ve her bir problem için somut mimari iyileştirme tasarlanmıştır.

### 1.2.1. İŞLEVSELLİK

#### 1.2.1.1. İNSAN BAĞIMLILIĞI

- **Problem ve Kök Neden:** Manuel tutanak incelemesinde 5+ ifade ile 3+ delil tutanağını karşılaştırmak tamamen soruşturmacının o anki dikkat düzeyine ve çalışma belleğine bağlıdır. Uzun süreli okumalarda özellikle iki saat aralığı arasındaki boşluklar (ör. 21:15 ile 23:00 arası açıklanmamış süre), aynı kişinin günler sonra verdiği ek ifadedeki küçük detay kaymaları ve 3 ayrı cümleye yayılan dolaylı mantık çelişkileri insan gözünden kolayca kaçmaktadır.
- **Uygulanan İyileştirme:** Sistem tekrarlı tarama ve hizalama yükünü tamamen otomatize etmiştir: `capraz_analiz.py` 5 kategoride çapraz karşılaştırma yapar, `mantik.py` 3+ cümlelik dolaylı zincirleri (`mantik_zincir`) çıkarır, `sorusturma_ek.py` ise zaman boşluklarını (`zaman_bosluklari_bul`) ve ön↔ek ifade farklarını (`ifade_fark_analizi`) otomatik listeler.

#### 1.2.1.2. VERİ KONTROLLERİ

- **Problem ve Kök Neden:** Sahadan gelen belgeler tek tip değildir; kimi `.txt` dosyası Windows-1254 veya UTF-16 kodlamasında, kimi taranmış belge OCR kaynaklı rakam/harf karışmalarıyla (`0`↔`O`, `1`↔`l`), kimi metin Türkçe karakter bozulmalarıyla (mojibake `Ã§/Ä±`), kimi dosya ise başında `Konuşmacı:` etiketi olmadan gelmektedir. Kontrolsüz girdi, doğrudan analiz kalitesini bozar ve yanlış eşleşmelere yol açar.
- **Uygulanan İyileştirme:** `on_isleme.py` içine otomatik karakter kodlaması algılayıcı (`metin_baytlarini_coz`), şeffaf OCR/mojibake/ASCII Türkçe onarıcı (`ocr_ve_ascii_norm`) ve çoklu dosyada dosya adından otomatik konuşmacı etiketleme eklenmiştir. Ayrıca `arayuz.py` katmanında 60 MB istek boyutu, 0 bayt boş dosya, eski `.doc` biçimi, JSON nesne yapısı ve `[0.0, 1.0]` NLI eşik aralığı doğrulamaları zorunlu kılınmıştır.

#### 1.2.1.3. DİNAMİKLİK

- **Problem ve Kök Neden:** İlk sürümde (`v0.1`) tüm kurallar, 23 köklü fiil listesi ve karşılaştırma mantığı dar bir dosya yapısına sıkışmıştı; `v2.0` öncesinde ise 900 satırlık HTML arayüzü Python kodunun içinde gömülüydü ve `celiski.py` 2.629 satıra ulaşmıştı. Bu katı (rigid) yapı yeni bir dünya bilgisi kuralı veya yeni bir UYAP tutanak biçimi eklemeyi zorlaştırıyordu.
- **Uygulanan İyileştirme:** Sembolik dünya bilgisi koddan ayrılıp veri dosyasına (`bilgi_tabani.json` — 24 durum, 22 ön koşul, 2 sayısal koşul) taşınmış; örtük anlam kuralları `anlam_kurallari.py`'ye, çapraz analiz `capraz_analiz.py`'ye, arayüz ise `web/index.html` ve `rapor_html.py`'ye ayrıştırılarak açık-kapalı (open-closed) modüler bir mimari kurulmuştur.

#### 1.2.1.4. GÜVENİLİRLİK

- **Problem ve Kök Neden:** Erken yerel web sunucusu tek iş parçacıklıydı ve 8765 portu dolu olduğunda hata verip kapanıyordu; ayrıca isteğe bağlı yapay zekâ servisi (Ollama) kapalı olduğunda analizin kesintiye uğrama ve kural güncellemelerinde eski çalışan testlerin bozulma (gerileme) riski vardı.
- **Uygulanan İyileştirme:** Sunucu `ThreadingHTTPServer` ile çok iş parçacıklı hâle getirilmiş ve 20 port aralığında otomatik boş port seçimi (`sunucu_olustur`) eklenmiştir. Opsiyonel AI çağrısı çekirdekten izole edilerek (`try/except → ai_hata`) AI çökse dahi kural motoru sonucunun kayıpsız dönmesi sağlanmıştır. Gerileme riski 422 otomatik birim/entegrasyon testiyle kontrol altına alınmıştır.

### 1.2.2. TEKNİK VE İNSAN İŞGÜCÜ

- **1.2.2.1. MALZEME VE TEÇHİZAT:** Kurumsal PC'lerde yönetici yetkisi, Python kurulumu ve harici GPU bulunmaması en önemli donanım/altyapı kısıtıdır. Saf Python çekirdek + 8,53 MB tek dosya `.exe` tasarımı sayesinde sistem GPU'suz eski ofis bilgisayarlarında dahi akıcı çalışır; yüksek RAM/GPU yalnızca opsiyonel NLI/LLM katmanı için gerekir.
- **1.2.2.2. VERİ:** Projedeki en kritik veri sorunu, mevcut 8 çelişki (`v1`–`v8`) ve 6 risk (`v1`–`v6`) ölçüm setinin kurgusal ve tek yazarlı olmasıdır. Bu durum gerçek saha metinlerindeki başarının olduğundan iyimser görünmesine yol açabilir. Bu açığı kapatmak için `etiketleme_kiti.py` ve `kappa.py` ile dış katılımcıya verilecek bağımsız etiketleme paketi (`etiketleme_paketi.zip`) hazırlanmıştır.
- **1.2.2.3. İNSAN:** Tek geliştirici bağımlılığı ve kurumsal bilgi kaybı riskine karşı tüm çalışma ilkeleri `CLAUDE.md`, teknik sınırlar `LIMITATIONS.md`, ölçüm geçmişi `README.md` ve mimari detaylar bu Sistem Analizi ve Tasarımı belgesinde standartlaştırılmıştır.
- **1.2.2.4. MEKÂN:** Merkezi sunucu odası, kabinet veya soğutma altyapısı gerekmez; sistem kullanıcının mevcut ofis bilgisayarında çalışır.
- **1.2.2.5. EĞİTİM VE BİLGİ DÜZEYİ:** Soruşturmacılardan terminal/CLI komutları bilmesi beklenemez. Çift tıkla açılan Türkçe web tezgâhı, gömülü örnek vaka butonu ve renkli 3 sınıflı rozetler sayesinde teknik bilgi gerektirmeden kullanım sağlanmıştır.

### 1.2.3. MALİYET VE ZAMAN

- **1.2.3.1. GİDERLER VE GELİRLER:** Ticari adli metin inceleme yazılımlarının yüksek lisans/bakım giderine karşılık, 0 TL yazılım/bulut maliyetiyle maliyet/fayda dengesi olağanüstü ölçüde lehedir.
- **1.2.3.2. ZAMAN:** 6 belgeli bir dosyada 195 dk (3,25 saat) süren manuel tarama ve kronoloji süreci, sistemle ilk tarama (< 1 sn) + uzman incelemesi (~22 dk) düzeyine inmektedir (%88,7 süre tasarrufu).
- **1.2.3.3. VERİMLİLİK:** Büyük dosyalardaki en önemli işlem darboğazı olan NLI `O(N²)` cümle çifti patlaması (ör. 500 satırda ~125.000 çift), `nli_katmani.py` içindeki ters-indeks aday seçici (`VARSAYILAN_MAKS_ADAY = 400` çift) ve mini-batch (`32`) çıkarım ile çözülmüştür.
- **1.2.3.4. GERİ DÖNÜŞ SÜRESİ:** Modüler kod yapısı ve ~3 saniyede tamamlanan 422 otomatik test sayesinde, sahadan gelen bir hata bildirimi veya yeni kural ihtiyacının kodlanıp doğrulanma süresi saatler seviyesine indirilmiştir.

---

## 1.3. PROJE KAPSAMI VE SINIRLARININ BELİRLENMESİ

Proje kapsamının ve dışlama sınırlarının açıkça tanımlanması, paydaş beklentilerinin hizalanması ve kapsam kaymasının (scope creep) önlenmesi açısından kritik öneme sahiptir.

### 1.3.1. KAPSAM TANIMI (DETAYLI FONKSİYONEL VE FONKSİYONEL OLMAYAN GEREKSİNİMLER)

| Kod | Fonksiyonel Gereksinim | Girdi | İşlem / Modül | Çıktı |
|---|---|---|---|---|
| **FR-01** | Çoklu format okuma | `.txt`, `.docx`, `.udf`, `.pdf` | `on_isleme.py` (`metin_baytlarini_coz`, XML/FlateDecode) | Temiz UTF-8 metin + kodlama/tarama uyarısı |
| **FR-02** | UYAP `SORULDU/CEVABEN` | Resmî UYAP tutanak metni | `on_isleme.py` üst bilgi & soru-cevap ayrıştırıcı | Konuşmacı/tarih etiketli cümle listesi |
| **FR-03** | OCR & Mojibake onarımı | Bozuk rakam/ASCII/mojibake | `ocr_ve_ascii_norm` | Onarılmış metin + şeffaf `ocr_duzeltmeleri` listesi |
| **FR-04** | 8 kategorili KVKK maskeleme | Ham metin + `kisi_adlari` | `maskeleme.py` (Luhn, TCKN mod-10/11, plaka) | Maskeli metin + kategori bazlı `maske_sayac` |
| **FR-05** | Sözlüksüz Türkçe morfoloji | Çekimli Türkçe fiil | `morfoloji.py` (`cozumle`, `anahtar`, `ettirgen_mi`) | Kök anahtarı, kip, kişi, olumsuzluk, çatı |
| **FR-06** | Zaman & satırlar arası miras | Saat/gün/hafta/`# Tarih:` | `zaman.py` (`goreliyi_sabitle`, `gun_kapsar`, `zaman_mirasi_uygula`) | Mutlak/göreli zaman anahtarı & kapsama |
| **FR-07** | Kendi-içi çelişki tespiti | Aynı konuşmacı cümleleri | `celiski.py` (eylem, yer, zaman, eşkal) | Gerekçeli `kendi_ici` çelişki kartları |
| **FR-08** | Delil↔İfade & Tanık↔Şüpheli | Çok rollü tutanaklar | `capraz_analiz.py` (`konusmaci_rolu`) | `delil_ifade`, `tanik_supheli`, `capraz` kartları |
| **FR-09** | Sembolik mantık & Multi-Hop | 2+ veya 3+ cümle kümesi | `mantik.py` + `bilgi_tabani.json` (24 durum / 22 ön koşul) | Ön koşul ihlali & `mantik_zincir` kartları |
| **FR-10** | Örtük anlam kuralları | Finans, imza, direksiyon, kurum | `anlam_kurallari.py` (`ek_celiskileri_bul`) | Örtük anlamsal çelişki kartları |
| **FR-11** | Çoklu zamir çözümleme | Ardışık 2 cümle penceresi | `sorusturma_ek.py` (`zamir_coz`) | Çözümlenmiş bağlar + `belirsiz_zamirler` |
| **FR-12** | Düzeltme & Duyum ayrımı | *"aslında/pardon"*, *"duyduğuma göre"* | `duzeltme.py`, `celiski.py` | `olasi_duzeltme` ve `DÜŞÜK`/`duyum` etiketi |
| **FR-13** | Zaman çizelgesi & Boşluk | Saatli tüm konuşmacı kayıtları | `zaman_cizelgesi_olustur`, `zaman_bosluklari_bul` | Kronolojik çizelge + açıklanmamış saat boşlukları |
| **FR-14** | Ön↔Ek ifade farkı & Varlık | Çok tarihli aynı kişi ifadeleri | `ifade_fark_analizi`, `varlik_iliski_ozeti` | Değişen/eklenen/çıkarılan detay + kişi-plaka-mekân |
| **FR-15** | 5 kategorili risk taraması | Konuşma cümleleri | `risk.py` (koruyucu uyarı + kendi eylemi korumalı) | Puanlı risk bulguları (`DÜŞÜK/ORTA/YÜKSEK`) |
| **FR-16** | Çevrimdışı LLM & NLI hibrit | `--ai-yerel` / `--ai-nli` | `anlamsal.py` (10+ kalkan), `nli_katmani.py`, `boru_hatti.py` | Tekilleştirilmiş (`ai_teyitli`) ek anlamsal kartlar |
| **FR-17** | 3 sınıflı Web UI & Vaka `.json` | Kullanıcı etkileşimi / notlar | `arayuz.py`, `web/index.html`, `sorusturma_ek.py` | Filtreli kartlar, nötr takip sorusu, `YENİ` rozeti |
| **FR-18** | Raporlama & Ölçüm Kiti | Analiz JSON / etiketli CSV | `rapor_html.py`, `degerlendir.py`, `etiketleme_kiti.py`, `kappa.py` | HTML/PDF vaka raporu, F1/kesinlik, Cohen's κ |
| **FR-19** | Ödeme Bağlamı, Kart & Ayrılma Kuralları | Finansal tutar, ödeme aracı, mekân beyanı | `odeme.py`, `bilgi_tabani.json` (`kart_kullanimi`), `anlam_kurallari.py` (Kural 16), `celiski.py` (`az kalsın` kalkanı) | Alıcı/amaç/taksit bağlamlı tutar farkı, kart yok↔kartla ödeme, aynı saatte çıkış↔hâlâ içeride olma tespiti |
| **FR-20** | Çevrimdışı BERTurk & BİLGE 1B Katmanı | `--berturk`, `--bilge` / Web UI kutucukları | `berturk.py` (`use_safetensors` fallback), `yerel_nlp.py` (SHA-256 BİLGE doğrulama), `BERTurk.cmd`, `berturk_kur.py` | En yakın riskli/masum referans farkı, son ifadeye konu benzerliği; kurulu değilse UI'da otomatik pasif |
| **FR-21** | Katı Dosya Uzantısı & Kurumsal Dağıtım | CLI/Web dosya yolları + paketleme | `calistir.py`, `arayuz.py`, `paketle_exe.bat`, `KURUMSAL_DAGITIM.md` | Desteklenmeyen uzantıda (`.json`/`.doc`) Türkçe `exit 1` reddi, otomatik `SHA-256` özet dosyası |
| **FR-22** | Son Sürüm Anlamsal/Mantıksal Kurallar & UX Hijyeni (v2.3) | Günlük ifade kalıpları, yorumlu metin, varlık özeti, API/port girdileri | `anlam_kurallari.py` (Kural 17–20 + Kural 15 genişleme), `bilgi_tabani.json` (`telefon_acik`, `kardes_var`, `evli`), `boru_hatti.py`, `capraz_analiz.py`, `sorusturma_ek.py`, `arayuz.py`, `web/index.html` | Kaçır↔yetiş, yemedim↔yedim, iptal↔bin, mesaj okundu↔açılmamış; yorum satırı maskesizleştirme; saat aralığı önceliği; `-deydim` mekân/parantezli kişi özeti; boş gönderimde eski sonucu temizleme; sıkı Türkçe API/port hataları |

| Kod | Fonksiyonel Olmayan Gereksinim | Somut Hedef Ölçüt ve Açıklaması |
|---|---|---|
| **NFR-01** | Gizlilik & Ağ İzolasyonu | 0 bayt dış ağ trafiği; yalnız `127.0.0.1` / `localhost` / `::1` (`YEREL_HOSTLAR` kilidi, `HF_HUB_OFFLINE=1`) |
| **NFR-02** | Kesinlik / Yanlış Alarm | Kural motoru ve NLI hibritte **%0 yanlış alarm** (`v1`–`v8` + `pilot_v12` ve risk `v1`–`v6` setlerinde doğrulandı) |
| **NFR-03** | Yanıt Süresi | Saf kural motoru 100 satırda **< 200 ms**, 500 satırda **< 5,0 sn** (gerçekleşen **`0,92 sn`**, `v2.4.2` `O(N)` ön çıkarım) |
| **NFR-04** | Taşınabilirlik | Python kurulu olmayan Windows 10/11'de çalışan **`8,68 MB`** tek dosya `.exe` + `.sha256` özeti + SHA-256 doğrulamalı `Kur.bat`/`kur.ps1` |
| **NFR-05** | Eşzamanlılık & Port Kurtarma | `ThreadingHTTPServer` ile paralel istek + 20 port aralığında otomatik boş port seçimi |
| **NFR-06** | Uygulama Güvenliği (`v2.4.1`) | **`25 MB`** POST istek sınırı, **`20 MB`** ZIP-bomb ve **`10/40 MB`** PDF-bomb sınırı, `CSRF_TOKEN` (`hmac.compare_digest`), loopback `Host`/`Origin` (DNS rebinding) engeli, `CSP`/`DENY`/`nosniff`/`no-store`, tam HTML XSS kaçışı, `eval`/`exec`/`pickle` yasağı |
| **NFR-07** | Bakım & Gerileme Koruması | **`436/436`** birim/entegrasyon testi + 39 kabul testi = 0 hata / 0 sapma |
| **NFR-08** | Açıklanabilirlik & Etik | Olasılık yüzdesi yasağı, sabit `UYARI_NOTU`, her kartta ham alıntı + açık gerekçe + dakikalı tam zaman (`22:16`) |
| **NFR-09** | Kodlama / Yerelleştirme | Tam Türkçe UTF-8 (`ı/İ/ğ/ş/ö/ü/ç` uyumlu), anlaşılır Türkçe hata mesajları (eksik model/uzantı dahil) |
| **NFR-10** | Hata İzolasyonu | Opsiyonel AI/BERTurk/BİLGE katmanı kurulu değilse veya çökerse çekirdek kesintisiz çalışır |
| **NFR-11** | Denetlenebilirlik | Her sürüm ölçümü `olcumler/` altında arşivlenir; git geçmişinde test-önce izi korunur |
| **NFR-12** | Yeniden Üretilebilirlik | Temiz git klonunda ek kurulum olmadan tüm **`436` test** ve ölçümler birebir tekrarlanır |
| **NFR-13** | Büyük Tutanak Önbellekleme | `morfoloji.cozumle`, `celiski.govde/_tutanak_norm/iddialari_cikar`, `zaman_bul/zaman_kelimelerden`, `on_isleme.kelimeler_ekli` için güvenli `lru_cache` + `mantik._metin_bul` alt-dize ön filtresi + `capraz_analiz.py` `O(N)` ön çıkarım (~**`24,8×`** hızlanma) |
| **NFR-14** | Bütünlük & Kapalı Ağ Güvenliği | `.exe` için otomatik `SHA-256` (`paketle_exe.bat` ve `kur.ps1` doğrulaması), BİLGE özel model kodu için sabit `SHA-256` doğrulaması ve `KURUMSAL_DAGITIM.md` kapalı ağ kılavuzu |
| **NFR-15** | Uygulamaya Hazırlık & Yayın Kapısı (`v2.4.2`) | **`436/436`** otomatik test (0 hata), `origin/main` ve **`v2.4.2` etiketi** (**`0975593`**), güncel SHA-256 (**`0a13f20283aa44e49138c47a39b4bb68d7c03a3290c467977ba49b69b8d48e34`**) ile derlenmiş tek dosya `.exe` (`8,68 MB`) |

#### Gereksinim Önceliklendirme (MoSCoW Analizi)

| Öncelik Sınıfı | Kapsanan Gereksinimler | Stratejik Gerekçe |
|---|---|---|
| **Must Have (Olmazsa Olmaz)** | `FR-01..FR-10`, `FR-12`, `FR-13`, `FR-17`, `FR-18`, `FR-21`, `FR-22`, `NFR-01..NFR-09`, `NFR-13..NFR-15` | KVKK/CMK uyumu, %0 yanlış alarm, UYAP/PDF okuma, 5 kategorili çelişki, sıkı UX/API güvenliği, taşınabilir SHA-256'lı `.exe` ve 428/428 yayın kapısı olmadan ürün uygulamaya hazır sayılamaz. |
| **Should Have (Önemli)** | `FR-11`, `FR-14`, `FR-15`, `FR-19`, `NFR-10..NFR-12` | Çoklu zamir çözümleme, ön↔ek ifade farkı (`YENİ`), ikincil risk taraması ve ödeme/kart/ayrılma bağlam kuralları soruşturmacının iş yükünü ciddi ölçüde azaltır. |
| **Could Have (İsteğe Bağlı)** | `FR-16`, `FR-20` | Çevrimdışı NLI (`mDeBERTa-v3`), yerel LLM (Ollama), BERTurk risk karşılaştırma ve BİLGE 1B konu benzerliği yüksek donanımlı iş istasyonlarında ek anlamsal derinlik sağlar; çekirdek bunlarsız da eksiksiz çalışır. |
| **Won't Have (Kapsam Dışı)** | Yalan yüzdesi, ses/yüz biyometrisi, bulut LLM API, dahili resim OCR, canlı UYAP ağ bağlantısı | Bilimsel, etik ve KVKK/CMK hukuki sınırları nedeniyle bilinçli olarak dışlanmıştır (`1.3.2`). |

#### Kullanıcı Hikâyeleri (User Stories) ve Gherkin Kabul Kriterleri (`US-01` – `US-10`)

Gereksinimlerin yalnızca geliştirici gözünden değil, doğrudan son kullanıcı (soruşturmacı, birim amiri, BT sorumlusu ve bağımsız etiketleyici) gözünden doğrulanabilmesi için her ana iş akışı **Given / When / Then** biçiminde test edilebilir kabul kriterlerine bağlanmıştır:

| Kod | Kullanıcı Hikâyesi (Rol → Hedef → Fayda) | Gherkin Kabul Kriteri (Given / When / Then) |
|---|---|---|
| **US-01** | **Soruşturmacı** olarak farklı biçimlerdeki (`.udf`, `.docx`, `.pdf`, `.txt`) tutanakları tek ekranda yüklemek istiyorum; böylece ayrı pencerelerde belge aramak zorunda kalmam. | **Given** UYAP `.udf`, Word `.docx` ve metin `.pdf` dosyaları mevcuttur; **When** kullanıcı dosyaları sürükle-bırak ile yükler; **Then** `SORULDU/CEVABEN` cevapları ifade sahibine bağlanır, konuşmacısız metin dosya adıyla etiketlenir ve tüm cümleler UTF-8 olarak birleşir. |
| **US-02** | **Soruşturmacı** olarak analiz öncesi TCKN, IBAN, plaka, adres ve kişi adlarının otomatik maskelenmesini istiyorum; böylece KVKK ihlali olmadan çalışabilirim. | **Given** maskeleme varsayılan açıktır ve `kisi_adlari` girilmiştir; **When** analiz başlatılır; **Then** Luhn/mod-10/11 doğrulamalı tüm hassas veriler maskelenir, maske sayaçları gösterilir ve dış ağa 0 bayt veri çıkar. |
| **US-03** | **Soruşturmacı** olarak Kamera/PTS/Baz/Kriminal delilleri ile şüpheli ve tanık ifadeleri arasındaki alibi, araç, silah ve eşkal çelişkilerini otomatik görmek istiyorum. | **Given** çok rollü bir soruşturma dosyası yüklenmiştir; **When** analiz çalıştırılır; **Then** bulgular `Delil↔İfade`, `Tanık↔Şüpheli`, `Çapraz` ve `Kendi-İçi` kategorilerine ayrılır ve her karta nötr takip sorusu eklenir. |
| **US-04** | **Soruşturmacı** olarak tutanaklardaki *"duyduğuma göre"* gibi ikinci el beyanların ve *"pardon, aslında..."* düzeltmelerinin güçlü çelişki gibi görünmemesini istiyorum. | **Given** ifade metni duyum veya düzeltme içerir; **When** çelişki sınıflandırılır; **Then** kart `İnceleme Gerekli / Belirsiz` sınıfına alınır, `[not: duyum ifadesi]` veya `olası düzeltme` etiketi basılır. |
| **US-05** | **Soruşturmacı** olarak 3 farklı cümleye yayılan dolaylı mantık çelişkilerinin (ör. araba tamirde + taksiye binmedim + 20 dk'da 40 km gittim) adım adım gösterilmesini istiyorum. | **Given** 3+ cümlede geçişli ön koşul ihlali vardır; **When** analiz çalışır; **Then** `mantik_zincir` kartı tüm ara adımları (`ZİNCİR (N İFADE)`) gerekçesiyle listeler. |
| **US-06** | **Soruşturmacı** olarak önceki vaka `.json` dosyasına yeni alınan ek ifadeyi eklediğimde yalnızca yeni ortaya çıkan çelişkilerin öne çıkmasını istiyorum. | **Given** kaydedilmiş bir vaka `.json` dosyası yüklenmiştir; **When** ek ifade eklenip analiz yenilenir; **Then** eski kart notları korunur, yalnızca yeni çelişkilere `YENİ` rozeti eklenir ve ön↔ek ifade farkları listelenir. |
| **US-07** | **Soruşturmacı** olarak *"kira 10.000 TL"* ile *"fatura 1.500 TL"* veya *"hesabıma para gelmedi"* gibi masum ifadelerde yanlış alarm görmek istemiyorum. | **Given** farklı amaç/alıcı/taksitli ödemeler veya 1. kişi geçmiş hesap beyanı vardır; **When** analiz çalışır; **Then** `odeme.py` ve `risk.py` (`kendi_hesap_gecmis`) yanlış alarm üretmez (`0` yanlış alarm). |
| **US-08** | **Soruşturmacı** olarak 500 satırlık büyük bir dosyada saniyeler içinde yanıt almak ve zaman çizelgesinde `22:16` gibi dakikaları eksiksiz görmek istiyorum. | **Given** 500 satırlık çok rollü bir tutanak yüklenmiştir; **When** saf Python çekirdek çalışır; **Then** analiz 5 saniyenin altında (~2,8 sn) biter ve zaman çizelgesi dakikaları yuvarlama hatası olmadan gösterir. |
| **US-09** | **Kurumsal BT Sorumlusu** olarak Python kurulu olmayan kapalı ağ bilgisayarlarına tek dosya `.exe` dağıtmak ve bütünlüğünü doğrulamak istiyorum. | **Given** `paketle_exe.bat` çalıştırılmıştır; **When** `Get-FileHash` ile `.sha256` karşılaştırılır ve `.exe` açılır; **Then** özet eşleşir, uygulama yalnız `127.0.0.1` dinler ve kurulu olmayan AI kutuları UI'da pasif görünür. |
| **US-10** | **Bağımsız 2. Etiketleyici** olarak yazarın etiketlerini görmeden kör etiketleme yapıp uyum katsayısını (Cohen's κ) ölçmek istiyorum. | **Given** `etiketleme_kiti.py` ile `etiketleme_paketi.zip` üretilmiştir; **When** 2. etiketleyici CSV'yi doldurup `kappa.py` çalıştırır; **Then** tarafsız κ skoru ve anlaşmazlık çiftleri raporlanır. |

#### Kritik Gereksinim Sınır Koşulları ve Negatif Test Matrisi

| Gereksinim | Sınır / Uç Durum (Boundary Condition) | Beklenen Güvenli Sistem Davranışı |
|---|---|---|
| **FR-01 / FR-21** | Boş dosya (0 bayt), > 60 MB istek, eski `.doc`, `.json` CLI girdisi, taranmış görüntü PDF | Çökme olmaz; CLI `exit 1` / Web API `400` ile anlaşılır Türkçe yönlendirme mesajı döner. |
| **FR-04** | 11 haneli dosya/tutanak numarası (geçersiz TCKN), 16 haneli seri no (Luhn geçersiz), `34 cm` ölçüsü | Matematiksel doğrulamadan geçmeyen sayılar ve ölçü birimleri yanlışlıkla maskelenmez. |
| **FR-06 / FR-13** | Gece yarısı geçişi (`23:00–sabah` ↔ `00:30`), `22:16` dakikalı baz kaydı, tarihsiz `"dün"` vs `"salı"` | Gece yarısı aralığı doğru kapsanır; `22:16` kırpılmaz (`22:15` olmaz); tarihsiz göreli-mutlak eşleşmede uyarı verilir. |
| **FR-07 / FR-19** | *"Sabah 8'de evdeydim"* ↔ *"Saat 9'da evden çıktım"* vs *"Sabah 8'de hâlâ evdeydim"* ↔ *"Sabah 8'de evden çıktım"* | Farklı saatte `0` alarm; aynı saatte `YÜKSEK` çelişki; `"az kalsın kaçırıyordum"` gerçekleşmemiş eylem olduğu için `0` alarm. |
| **FR-16 / FR-20** | Harici internet URL'si (`https://api.openai.com`), `torch` yokluğu veya `safetensors` eksikliği | `YEREL_HOSTLAR` dış URL'yi reddeder; `berturk.py` `use_safetensors=False` fallback yapar; model yoksa çekirdek kesintisiz devam eder. |

### 1.3.2. DIŞLAMA (SCOPE-EXCLUSION) KRİTERLERİ

Aşağıdaki beş alan hem bilimsel/etik gerekçelerle hem de yasal/güvenlik sınırları nedeniyle **bilinçli olarak proje kapsamı dışında** bırakılmıştır:
1. **Yalan Dedektörü ve Suçluluk Kararı:** Metinden "yalan olasılığı (%)" veya suçluluk hükmü üretmek bilimsel olarak geçersiz ve hukuken kabul edilemezdir.
2. **Ses, Görüntü ve Yüz İfadesi (Biyometrik) Analizi:** Mikro mimik veya ses tonundan yalan tespiti iddiaları bilimsel olarak tartışmalı olduğundan dışlanmıştır.
3. **Bulut Barındırma ve Harici LLM API'leri:** Herkese açık web sitesi açmak veya harici bulut LLM servislerine (OpenAI/Gemini/Claude) veri göndermek KVKK/CMK gereği kesinlikle yasaktır.
4. **Görüntü Tabanlı PDF OCR Motoru:** Taranmış resim PDF'lerin optik karakter tanıma işlemi harici OCR araçlarına bırakılmıştır; sistem yalnız metin katmanlı PDF okur ve taranmış PDF'lerde kullanıcıyı açıkça uyarır.
5. **Canlı UYAP Veritabanı Ağ Entegrasyonu:** Sistem UYAP ağına veya kurumsal veritabanlarına doğrudan bağlanmaz; yalnızca dışa aktarılmış `.udf` dosyalarını çevrimdışı işler.

### 1.3.3. VARSAYIMLAR VE KISITLAR

- **Varsayımlar:** Sisteme verilen tutanakların Türkçe dijital metin katmanına sahip olduğu; göreli/mutlak tarih eşleştirmesi için mümkünse `# Tarih: YYYY-AA-GG` veya UYAP `İfade Tarihi:` bilgisinin yer aldığı; çıktının mutlaka yetkili bir insan uzman tarafından değerlendirileceği varsayılmıştır.
- **Kısıtlar:** (1) Mevcut `v1`–`v8` çelişki ve `v1`–`v6` risk setlerinin tamamı kurgusal ve geliştirme sürecinde görülmüş setlerdir; bağımsız saha başarısı henüz ölçülmemiştir. (2) Zamir çözümleme 2 cümlelik pencereyle sınırlıdır (daha uzak veya belirsiz tekil zamirler zorla bağlanmaz, uyarı olarak raporlanır). (3) Küçük yerel LLM'lerde (4B) deterministik kalkanlar eklense dahi ince pragmatik nüanslar nedeniyle F1 tavanı ~%91–93 bandındadır. (4) Yazıyla söylenen numaralar (*"sıfır beş yüz elli beş..."*) ve serbest lakaplar otomatik maskelenmez.

---

## 1.4. KAYNAK VE ZAMAN PLANLAMASI

### 1.4.1. İNSAN KAYNAKLARI PLANLAMASI

Faz 1–3 boyunca proje sahibi/alan yönlendirici (Musti) ile sistem mimarı/Python-NLP geliştiricisi birlikte çalışarak çekirdek ve v2.1 ürününü tamamlamıştır. Önümüzdeki saha doğrulama fazı (Faz 4) için 1–2 bağımsız alan uzmanı etiketleyici (etiketleme kılavuzu üzerinden 2–4 saat/kişi kör çalışma), 3–5 pilot soruşturmacı ve kurumsal kod imzalama onayı için BT inceleme sorumlusu planlanmıştır.

### 1.4.2. MALZEME VE EKİPMAN PLANLAMASI

Çekirdek çalıştırma için standart kurumsal Windows 10/11 PC (4 GB RAM, 50 MB boş disk, Edge/Chrome) yeterlidir. Geliştirme ve paketleme ortamında Python 3.12, Git ve PyInstaller 6.x kullanılır. Opsiyonel NLI/LLM test ortamı için 16 GB RAM, çok çekirdekli CPU veya CUDA GPU, yerel `mDeBERTa-v3` önbelleği (~1,1 GB) ve Ollama `gemma3:4b`/`qwen2.5:7b` (~3–5 GB) planlanmıştır.

### 1.4.3. ZAMAN ÇİZELGESİ (TAKVİM) OLUŞTURMA

| İş Paketi | Kapsam ve Ana Teslimatlar | Durum | Tarih / Süre | Rezerv | Bağımlılık |
|---|---|---|---|---|---|
| **WP-1** | Temel kural motoru, `morfoloji.py`, `zaman.py`, `risk.py`, `v1`–`v5` setleri (v0.1–v0.1.4) | Tamamlandı | 27 Kas 2026 | — | — |
| **WP-2** | Ortak `boru_hatti.py`, Web UI, `.docx`/`.udf`, vaka `.json`, `rapor_html.py` (v1.3–v2.0) | Tamamlandı | 10–14 Ara 2026 | — | WP-1 |
| **WP-3** | Çevrimdışı LLM/NLI, multi-hop, `.pdf`, UYAP `SORULDU/CEVABEN`, `capraz_analiz.py`, `.exe` (v2.0.6–v2.1) | Tamamlandı | 15–19 Ara 2026 | — | WP-2 |
| **WP-4** | `18bffd1` + `76dad11` GitHub push onayı, temiz Windows makinede `.exe` saha kabul testi | Planlandı | 1–2 gün | +1 gün | Musti Onayı |
| **WP-5** | `etiketleme_paketi.zip` ile 2. etiketleyici (`kappa ≥ 0,60`) + kör yeni `v9` seti | Planlandı | 2–3 hafta | +1 hafta | Dış Katılımcı |
| **WP-6** | Saha hata analizi, eşik kalibrasyonu, kod imzalama ve v2.2/v3.0 kararı | Planlandı | 1–2 hafta | +1 hafta | WP-5 |

---

## 1.5. KALİTE VE PERFORMANS KRİTERLERİNİN BELİRLENMESİ

### 1.5.1. KALİTE KRİTERLERİ (ISO/IEC 25010 ÇERÇEVESİ)

#### 1.5.1.1. İŞLEVSEL KALİTE

İşlevsel kalite; sistemin öngörülen işlevleri ne kadar doğru, eksiksiz ve tutarlı yerine getirdiğini ölçer. Bu projede birincil kalite ölçütü **kesinliktir (precision)**: kural motorunda tüm kurgusal setlerde (`v1`–`v8`) **%100,0 kesinlik / 0 yanlış alarm**, hibrit NLI modunda (`v5`–`v8`) **F1 ≥ %92,5 / 0 yanlış alarm**, risk motorunda (`v1`–`v6`) ise **%100,0 kesinlik / F1 %95,8–%100,0** sağlanmıştır. Tamlık açısından `.txt`, `.docx`, `.udf` ve `.pdf` biçimlerinin tamamı kayıpsız okunmakta; tutarlılık açısından CLI (`calistir.py`) ve Web Arayüzü (`arayuz.py`) aynı `boru_hatti.py` çekirdeğini kullanarak özdeş `kart_id` ve bulgu listesi üretmektedir. Gerilemeye sıfır tolerans kapsamında 422 birim/entegrasyon testi ve 39 maddelik `kabul_denemesi.py` tablosunda **0 hata** şartı aranır.

#### 1.5.1.2. KULLANILABİLİRLİK

Kullanılabilirlik; yoğun iş yükü altındaki bir soruşturmacının teknik eğitim almadan sistemi hatasız kullanabilmesini hedefler. 3 sınıflı üst özet bandı (`Güçlü Çelişki` / `İnceleme Gerekli` / `Tutarlı`), tek tıkla filtreleme, sürükle-bırak çoklu dosya yükleme ve karttan numaralı kaynak cümleye otomatik kaydırıp vurgulama sayesinde öğrenme eğrisi 10 dakikanın altındadır. Hata toleransı açısından boş dosya, desteklenmeyen `.doc` dosyası, taranmış PDF, bozuk JSON veya `[0.0, 1.0]` dışı NLI eşiği gibi tüm hatalı girdilerde sistem çökmek yerine yönlendirici Türkçe HTTP 400 / CLI uyarısı verir.

#### 1.5.1.3. GÜVENİLİRLİK

Güvenilirlik; kesintisiz çalışma, hata kurtarma ve veri kaybı önleme yeteneklerini kapsar. `arayuz.py` içinde kullanılan `ThreadingHTTPServer` birden fazla tarayıcı isteğini bloklanmadan karşılar; 8765 portu başka bir uygulama tarafından kullanılıyorsa sistem otomatik olarak sonraki 20 port içinde boş porta bağlanır. Opsiyonel yerel LLM veya NLI katmanı hata verirse (ör. Ollama kapalıysa veya model eksikse) hata yalıtılır (`ai_hata`) ve çekirdek kural motoru eksiksiz sonuç döndürür. Kullanıcı notları ve inceleme durumları yerel `.json` vaka dosyasına kaydedilip geri yüklenerek veri kaybı önlenir.

---

## 1.6. RİSK VE GÜVENLİK PLANLAMASI

### 1.6.1. RİSK TESPİTİ VE DEĞERLENDİRMESİ

#### 1.6.1.1. RİSK LİSTESİ & 1.6.1.2. OLASILIK × ETKİ ANALİZİ (RİSK MATRİSİ)

*(Ölçek: 1 = Çok Düşük, 5 = Çok Yüksek; Risk Skoru = Olasılık × Etki; Skor ≥ 15 = KRİTİK)*

| Kod | Risk Tanımı | Kategori | Olasılık | Etki | Skor | Seviye |
|---|---|---|---|---|---|---|
| **R-01** | Gerçek saha tutanaklarında duyarlılık düşüşü veya beklenmeyen yanlış alarm (kurgusal veri yanlılığı) | Teknik / Kalite | 4 | 5 | **20** | **KRİTİK** |
| **R-02** | Kullanıcıların çelişki çıktısını kesin delil/yalan tespiti sanması (otomasyon yanlılığı) | Etik / Hukuki | 3 | 5 | **15** | **KRİTİK** |
| **R-03** | Taranmış görüntü PDF'lerin metin katmanı olmaması nedeniyle boş okunması | Operasyonel | 4 | 3 | **12** | **YÜKSEK** |
| **R-04** | Maskesiz modda veya dışa aktarılan raporda hassas kişisel verilerin kontrolsüz paylaşımı | Güvenlik / KVKK | 2 | 5 | **10** | **YÜKSEK** |
| **R-05** | Küçük yerel LLM'lerde (4B) halüsinasyon veya zorlama bağlantı üretimi | Teknik (AI) | 3 | 3 | **9** | **ORTA** |
| **R-06** | Windows Defender / kurumsal antivirüsün imzasız PyInstaller `.exe`'yi yanlış pozitif engellemesi | Dağıtım | 3 | 3 | **9** | **ORTA** |
| **R-07** | İkinci bağımsız etiketleyici bulunamaması nedeniyle Cohen's κ ölçümünün gecikmesi | Proje Yönetimi | 3 | 3 | **9** | **ORTA** |
| **R-08** | Uzun tutanaklarda (150+ satır) LLM parçalama sınırları arasında kalan uzak çelişkilerin kaçması | Teknik (AI) | 3 | 2 | **6** | **DÜŞÜK** |
| **R-09** | 500+ satırlık dosyalarda NLI CPU çıkarım süresinin uzaması | Performans | 2 | 3 | **6** | **DÜŞÜK** |
| **R-10** | Yazıyla söylenen telefon/TCKN veya lakapların otomatik maskelemeden geçmesi | Güvenlik / KVKK | 2 | 3 | **6** | **DÜŞÜK** |

#### 1.6.1.3. KRİTİK RİSKLERİN BELİRLENMESİ

Risk matrisinde **Skor ≥ 15** sınırını aşan iki risk **Kritik Risk** olarak tanımlanmıştır:
1. **R-01 (Saha Genelleme ve Tek Yazarlı Veri Yanlılığı — Skor: 20):** Mevcut %100 kesinlik ve %95,8 F1 metrikleri geliştirme sırasında görülmüş kurgusal setlere aittir; gerçek tutanaklardaki bölgesel ağız, dağınık imla ve beklenmedik bağlamlarda performans sapması yaşanabilir.
2. **R-02 (Otomasyon Yanlılığı ve Hukuki Yanlış Yorum — Skor: 15):** İnceleme yardımcısının ürettiği bir "Güçlü Çelişki" kartının soruşturmacı tarafından doğrulanmadan doğrudan suç kanıtı gibi değerlendirilmesi adli hata riski doğurur.

### 1.6.2. RİSK AZALTMA VE ÖNLEYİCİ TEDBİRLER

- **1.6.2.1. PROAKTİF ÖNLEMLER:** **R-01** için `etiketleme_kiti.py` ile bağımsız etiketleme paketi (`etiketleme_paketi.zip`) ve `kappa.py` (hedef κ ≥ 0,60) hazırlanmıştır. **R-02** için arayüz üst bandında, CLI çıktısında ve her HTML raporda değiştirilemez `UYARI_NOTU` sabitlenmiş, olasılık yüzdesi kesinlikle yasaklanmıştır. **R-03** için taranmış PDF algılandığında açık Türkçe uyarı verilir ve OCR sonrası bozulmalar `ocr_ve_ascii_norm` ile onarılır. **R-04 & R-10** için varsayılan açık 8 kategorili KVKK maskeleme + `[KİŞİ]` kutusu + `127.0.0.1` loopback kilidi uygulanır. **R-05 & R-08** için `anlamsal.py` içinde 10+ deterministik yanlış alarm kalkanı, `min_guc="orta"` eşiği ve 12 satırlık örtüşmeli parçalama (`PARCA_ORTUSME = 12`) kullanılır. **R-06** için `sorusturma_celiski.spec`'te `upx=False` seçilerek yanlış pozitif antivirüs uyarısı azaltılmıştır. **R-09** için ters-indeks aday seçici (`400` çift) + mini-batch (`32`) uygulanır.
- **1.6.2.2. ALTERNATİF PLANLAR:** `.exe` antivirüs tarafından engellenirse kurumsal kod imzalama yapılır veya Python kurulu PC'lerde `Baslat.bat` ile kaynak koddan çalıştırılır; AI donanımı yetersizse yapay zekâ katmanı kapatılarak saf Python kural motoru tek başına kullanılır; 2. etiketleyici gecikirse anonimleştirilmiş saha senaryolarıyla pilot geri bildirim turu paralel başlatılır.
- **1.6.2.3. SORUMLULUK VE İZLEME MEKANİZMALARI:** Teknik ve kalite riskleri geliştirici tarafından her commit öncesi `unittest` (422 test) + `degerlendir.py` + `kabul_denemesi.py` ile; hukuki/etik/KVKK riskleri proje sahibi (Musti) tarafından sürüm öncesi gizlilik denetimiyle; dağıtım ve saha riskleri pilot koordinatörü tarafından haftalık kullanıcı geri bildirimi ve `kappa.py` raporlarıyla izlenir.

### 1.6.3. BİLGİ GÜVENLİĞİ VE SİBER GÜVENLİK (STRIDE TEHDİT MODELİ)

Yerel çalışan bir masaüstü/web aracı dahi saldırı yüzeyi taşır (ör. zararlı hazırlanmış bir `.udf`/`.docx` belgesi, HTML rapor içinde XSS enjeksiyonu, yerel ağdan yetkisiz erişim veya dış URL'ye veri sızdırma — SSRF). Bu nedenle sistem **STRIDE** çerçevesiyle sistematik olarak analiz edilmiş ve her tehdit sınıfı için kod düzeyinde savunma uygulanmıştır:

| STRIDE Kategorisi | Somut Tehdit Senaryosu | Etki | Uygulanan Kod Düzeyi Savunma |
|---|---|---|---|
| **S — Spoofing (Kimlik Sahteciliği)** | Yerel ağdaki başka bir cihazın web arayüzüne bağlanıp analiz yapması | Yüksek | `arayuz.py` yalnızca `127.0.0.1` arayüzüne bağlanır (`0.0.0.0` kesinlikle açılmaz); ağ dışından erişim engellenir. |
| **T — Tampering (Veri Kurcalama)** | Tutanak metnine gömülü `<script>` etiketiyle HTML raporun manipüle edilmesi (XSS) | Yüksek | `rapor_html.py` ve `web/index.html` tüm kullanıcı metinlerinde HTML kaçışı (escaping) uygular; `eval`/`exec`/`pickle` yoktur. |
| **R — Repudiation (İnkâr)** | Raporun hangi sürüm, maskeleme ve OCR/zamir düzeltmeleriyle üretildiğinin belirsiz kalması | Orta | Her HTML rapor sürüm numarası, tarih-saat damgası, `ocr_duzeltmeleri`, `belirsiz_zamirler` ve `UYARI_NOTU` içerir. |
| **I — Information Disclosure (Bilgi İfşası)** | Hassas soruşturma metinlerinin dış LLM API'sine (SSRF) veya raporla üçüncü kişilere sızması | Kritik | `anlamsal.py` `YEREL_HOSTLAR` (`127.0.0.1`/`localhost`/`::1`) dışını kod düzeyinde reddeder; 8 kategorili KVKK maskeleme varsayılan açıktır. |
| **D — Denial of Service (Hizmet Engelleme)** | Aşırı büyük dosya yükleyerek yerel RAM'i tüketme veya tek iş parçacığını kilitleme | Orta | `_AZAMI_ISTEK_BAYT = 60 MB` sınırı, JSON tip doğrulaması, `ThreadingHTTPServer`, NLI `400` aday tavanı. |
| **E — Elevation of Privilege (Yetki Yükseltme)** | Bozuk `.docx`/`.udf`/`.pdf` ile dosya sistemi yolu atlama (Zip Slip) veya komut enjeksiyonu | Yüksek | ZIP girişleri diske çıkarılmaz, yalnız bellek içinde `xml.etree.ElementTree` ile salt-okunur ayrıştırılır; harici kabuk çağrısı yapılmaz. |

---

## 1.7. YASAL, DÜZENLEYİCİ VE STANDART GEREKSİNİMLERİN İNCELENMESİ

### 1.7.1. MEVZUAT VE DÜZENLEYİCİ GEREKSİNİMLER

- **1.7.1.1. ULUSAL VE ULUSLARARASI KANUNLAR:** 6698 sayılı KVKK (m. 4, 5, 6, 9, 12), 5271 sayılı CMK (m. 147, 157, 217), GDPR (Tasarımdan İtibaren Gizlilik — *Privacy by Design*) ve EU AI Act insan-gözetimli sistem ilkeleriyle tam uyumludur (madde bazlı kanıt matrisi Bölüm 1.1.2.6'dadır).
- **1.7.1.2. LİSANS VE TELİF HAKLARI:** Proje kaynak kodu **MIT**, Python standart kütüphanesi **PSF**, PyInstaller **GPLv2 + Bootloader İstisnası** (üretilen `.exe` projenin kendi MIT lisansıyla dağıtılabilir), opsiyonel `mDeBERTa-v3` **MIT**, `torch`/`transformers`/Ollama **BSD-3 / Apache-2.0 / MIT** lisanslıdır; tümü kurumsal kullanıma uyumludur.
- **1.7.1.3. DENETİM VE RAPORLAMA ZORUNLULUKLARI:** Her sürümde `degerlendir.py` çıktıları `olcumler/` klasörüne ham metin olarak arşivlenir ve `rapor_olustur.py` ile önceki sürümle karşılaştırmalı denetim raporu üretilir. Her vaka incelemesi de tarih-saat damgalı, sürüm numaralı ve sabit hukuki uyarı notlu HTML çalışma raporu olarak arşivlenebilir.

---

# 2. ÇÖZÜMLEME

Çözümleme aşaması, Planlama aşamasında toplanan ham bulguların ve belirlenen sorunların **sistematik mühendislik hedeflerine, kullanım senaryolarına, veri akış modellerine ve karşılaştırmalı mimari kararlara** dönüştürüldüğü evredir. Bu aşamada "Ne inşa edilecek?", "Neden bu mimari diğer alternatiflerden üstündür?" ve "Başarı hangi ölçülebilir kanıtlarla doğrulanacaktır?" soruları gerekçeleriyle yanıtlanır.

## 2.1. HEDEFLERİN BELİRLENMESİ

Yeni sistemden (`sorusturma-celiski-tespiti v2.1`) beklenen sonuçlar belirsiz temenniler yerine **SMART** (Özgül, Ölçülebilir, Ulaşılabilir, İlgili, Zamanlı) hedefler olarak tanımlanmıştır. Her hedefin hem teknik bir başarı eşiği hem de proje yaşam döngüsündeki mevcut gerçekleşme durumu aşağıda izlenmektedir:

| Hedef Kodu | Hedef Tanımı (SMART) | Ölçülebilir Başarı Göstergesi | Mevcut Durum (v2.1) |
|---|---|---|---|
| **H-01** | Çok kaynaklı tutanakları tek çalışma tezgâhında birleştirip 5 kategoride çapraz analiz yapmak | `.txt`/`.docx`/`.udf`/`.pdf` + UYAP `SORULDU/CEVABEN` + 5 kategori + multi-hop zincir | **Gerçekleşti** |
| **H-02** | Kural motorunda yanlış alarmı sıfır düzeyinde tutarak soruşturmacı güvenini korumak | `v1`–`v8` çelişki ve `v1`–`v6` risk setlerinde **%100,0 kesinlik / 0 y.alarm** | **Gerçekleşti (Kurgusal)** |
| **H-03** | Sıfır bulut ve sıfır kurulum engeliyle her kurumsal Windows PC'de çalışmak | %100 çevrimdışı + **8,53 MB** tek dosya `.exe` + 0 bayt dış ağ trafiği | **Gerçekleşti** |
| **H-04** | Örtük anlamsal çelişkileri gizlilikten ödün vermeden yakalamak | Çevrimdışı NLI (`--ai-nli`) ile `v5`–`v8` F1 **%92,5–%95,8+** / 0 y.alarm | **Gerçekleşti (Kurgusal)** |
| **H-05** | Bağımsız saha doğrulamasıyla gerçek tutanak performansını kanıtlamak | 2. etiketleyici Cohen's **κ ≥ 0,60** + kör yeni `v9` seti ölçümü | **Saha Fazında (Planlı)** |

#### 2.1.1.1. KAZANIMLAR

Yeni sistemin organizasyona ve son kullanıcıya sağladığı kazanımlar beş boyutta somutlaştırılmıştır:

- **İnsan Kazanımları:** Soruşturmacının 5–10 ayrı tutanak arasında gidip gelerek saatleri ve detayları zihninde tutmaya çalışması yüksek bilişsel yük ve okuma yorgunluğu yaratmaktadır. Sistem tekrarlı tarama ve hizalama yükünü devralarak uzman insanın enerjisini çapraz sorgu stratejisi, delil değerlendirme ve hukuki muhakemeye ayırmasını sağlar.
- **Zaman Kazanımları:** Bölüm 1.1.1.4'teki gözlem analizinde gösterildiği üzere, 6 belgeli tipik bir dosyada 195 dakika (3,25 saat) süren manuel tarama ve kronoloji çıkarma süreci, sistemle ilk tarama (< 1 sn) ve uzman kart incelemesiyle birlikte **~22 dakikaya** inmektedir (**%88,7 zaman tasarrufu**).
- **Para Kazanımları:** Tamamen açık kaynaklı saf Python ve yerel açık modeller kullanıldığı için yazılım lisansı, bulut barındırma ve harici API jeton maliyeti **0 TL**'dir; ticari adli metin araçlarına kıyasla %100 lisans tasarrufu sağlanır.
- **Teçhizat ve Malzeme Kazanımları:** Merkezi sunucu, veritabanı lisansı veya GPU satın alma zorunluluğu yoktur; mevcut kurumsal ofis bilgisayarları yeterlidir. Ayrıca tutanakların ekranda vurgulu ve filtrelenebilir biçimde incelenmesi kâğıt çıktı ve toner tüketimini belirgin biçimde azaltır.
- **Sürdürülebilirlik Kazanımları:** Milisaniyelik yerel CPU kullanımıyla bulut yapay zekâ sorgularına kıyasla %99'un üzerinde enerji tasarrufu sağlanır; eski cihazlarda çalışma desteği e-atığı önler; tedarikçi bağımsız açık kaynak mimari uzun yıllar sürdürülebilirlik sunar.

### 2.1.2. YENİ SİSTEMDEN FARKLAR

#### 2.1.2.1. TEKNOLOJİK VE OPERASYONEL FARKLAR

Yeni sistem (`v2.1`) ile geleneksel manuel inceleme ve erken prototip (`v0.1`) arasındaki fark yalnızca hız artışı değildir; **mimari, dil işleme, güvenlik ve karar destek** eksenlerinde niteliksel bir sıçrama söz konusudur:

| Boyut | Alt Başlık | Eski Durum (Manuel / v0.1) | Yeni Sistem (v2.1) |
|---|---|---|---|
| **Teknolojik** | **Mimari & Modülerlik** | Monolitik betik (`v0.1`) veya kâğıt/Word | 23 modüllü, tek boru hatlı (`boru_hatti.py`), çok iş parçacıklı yerel sunuculu (`ThreadingHTTPServer`) mimari |
| **Teknolojik** | **Türkçe NLP & Mantık** | 23 köklü sabit sözlük, tek cümle kıyas | Sözlüksüz morfoloji (`morfoloji.py`), satırlar arası zaman mirası (`zaman.py`), 24 durum / 22 ön koşul + multi-hop zincir (`mantik.py`), OCR onarımı |
| **Teknolojik** | **Entegrasyon** | Yalnız düz `.txt` | `.txt`, `.docx`, UYAP `.udf` (`SORULDU/CEVABEN`), metin `.pdf`, JSON/HTML çıktı, 6 uçlu yerel REST API |
| **Teknolojik** | **Yapay Zekâ & Ölçek** | Yok / güvensiz bulut denemesi | %100 çevrimdışı Ollama LLM (`60` satır / `12` örtüşme) + `mDeBERTa-v3` NLI (ters-indeks `400` aday, mini-batch `32`) + 10+ kalkan |
| **Operasyonel** | **İş Süreçleri** | Ayrı pencerelerde manuel okuma ve fosforlu kalem | Tek çalışma tezgâhında sürükle-bırak, vaka `.json` kaydı ve ek ifadede `YENİ` rozetiyle fark takibi |
| **Operasyonel** | **Kullanıcı Deneyimi** | Teknik CLI çıktısı | 3 sınıflı renkli özet bandı, karttan numaralı kaynak cümleye atlama (highlight), durum/not takibi, tek tıkla HTML/PDF rapor |
| **Operasyonel** | **Güvenlik & Karar Destek** | Kontrolsüz kâğıt/dosya veya Shadow AI riski | 8 kategorili otomatik KVKK maskeleme, `YEREL_HOSTLAR` kilidi, otomatik nötr takip soruları ve zaman boşlukları |

---

## 2.2. HEDEF UYGUNLUĞUNUN ONAYLANMASI

### 2.2.1. MEVCUT SİSTEM İLE KARŞILAŞTIRILMASI

#### 2.2.1.1. FONKSİYONEL KARŞILAŞTIRMA

Aşağıdaki özellik matrisi, sistemin geleneksel manuel incelemeden `v0.1`, `v0.1.4` ve `v2.1` sürümlerine kadar nasıl evrildiğini ve her sürümde hangi somut eksikliğin kapandığını göstermektedir:

| Fonksiyonel Kriter | Manuel İnceleme | v0.1 (İlk Prototip) | v0.1.4 (Morfoloji) | v2.1 (Yeni Sistem) |
|---|---|---|---|---|
| **Çoklu Belge & UYAP `.udf`/`.pdf`** | Elle ayrı açılır | Yok (yalnız `.txt`) | Yok (yalnız `.txt`) | **Tam destek** (`.txt`, `.docx`, `.udf`, `.pdf`, `SORULDU/CEVABEN`) |
| **Çapraz Analiz (Delil/Tanık/Şüpheli)** | Tamamen manuel | Yok | Yok | **5 kategori** + 3+ cümle multi-hop zincir |
| **Türkçe Fiil Morfolojisi** | İnsan bilgisi | 23 kök sözlüğü | Sözlüksüz temel | **Genişletilmiş** (gereklilik, ulaç, edilgen/ettirgen) |
| **Kişisel Veri Maskeleme** | Elle karartma | Yok | Temel 5 kategori | **8 kategori** (+ plaka, açık adres, `[KİŞİ]`) |
| **Zamir & OCR Düzeltme Şeffaflığı** | Yok | Yok | Yok | **2 cümleli çoklu zamir** + belirsiz zamir & OCR listesi |
| **Kesinlik / Yanlış Alarm (`v1`–`v8`)** | Yorgunluğa bağlı | %56,1 / 18 y.alarm (`v1`) | %100,0 / 0 y.alarm (`v5` F1 %75,6) | **%100,0 / 0 y.alarm** (`v8` F1 **%95,8**, NLI **%95,8+**) |
| **Risk Taraması (`v1`–`v6`)** | Manuel | %51,9 F1 (`v1`) | %43,8–%85,7 F1 | **%100,0 kesinlik**, F1 **%95,8 – %100,0** |
| **Kullanıcı Kabul & Birim Testi** | — | 26/39 kırmızı | ~90 test | **39/39 yeşil** (`kabul_denemesi.py`) + **422/422 test OK** |

#### 2.2.1.2. EKONOMİK KARŞILAŞTIRMA (3 YILLIK TCO VE ROI)

Ekonomik karşılaştırma, toplam sahip olma maliyetini (TCO) yalnızca yazılım fiyatıyla değil; altyapı, uzman zamanı ve fırsat maliyetiyle birlikte ele alır. Ticari e-discovery veya bulut yapay zekâ araçları yüksek döviz bazlı lisans ücreti gerektirmelerinin yanında KVKK m. 9 ve CMK m. 157 engeli nedeniyle yasal olarak kullanılamamaktadır. Önerilen sistem ise sıfır lisans/altyapı maliyetiyle ilk 5–10 dosyanın incelenmesinde geliştirme eforunu zaman tasarrufu cinsinden geri döndürür:

| Ekonomik Kalem | Manuel Süreç | Ticari E-Discovery / Bulut AI | Önerilen Sistem (v2.1) |
|---|---|---|---|
| **3 Yıllık Yazılım Lisansı / API** | 0 TL | Yüksek (döviz bazlı abonelik / jeton) | **0 TL** |
| **Sunucu / Altyapı Yatırımı** | 0 TL | Orta-Yüksek (sunucu + BT yönetimi) | **0 TL** (mevcut ofis PC) |
| **6 Belgeli Dosya Başına Uzman Süresi** | 3,25 saat (195 dk) | 0,50–1,00 saat (KVKK engelli) | **~0,37 saat (22 dk)** |
| **Yıllık Zaman Tasarrufu (Aylık 20 dosya)** | Baz (0 saat) | KVKK nedeniyle kullanılamaz | **~690 uzman-saat / yıl** |
| **Yatırım Geri Dönüş Süresi (ROI)** | — | Hukuken Engelli | **< 2 hafta (ilk 5–10 dosyada)** |

### 2.2.2. YÖNETİCİLERİN ONAYI

Proje boyunca "önce ölç, sonra karar ver" yaklaşımı izlenmiştir. Her sürümde `rapor_olustur.py` ve `olcumler/BULGULAR_*.md` bulguları proje sahibine (Musti) sunulmuş; risk modülünün ikincil konuma alınması, bulut yapay zekânın gizlilik gerekçesiyle tamamen kaldırılması, tek boru hatlı yerel web çalışma tezgâhına geçilmesi ve fizibilite iyileştirmelerinin (`18bffd1`, `76dad11`) tamamlanması aşamalı onay kapılarıyla karara bağlanmıştır.

---

## 2.3. ÇÖZÜM YÖNTEMLERİNİN ARAŞTIRILMASI

### 2.3.1. SİSTEM GELİŞTİRME YAŞAM DÖNGÜSÜ (SDLC)

Doğru bir yazılım mimarisi kadar, o mimariyi üretecek **Sistem Geliştirme Yaşam Döngüsü (SDLC)** modelinin seçimi de projenin başarısını belirler. Özellikle Türkçe doğal dil işleme (NLP) gibi dil istisnalarının ancak gerçek testlerle ortaya çıktığı alanlarda yanlış bir SDLC seçimi ya aşırı katılıkla ilerlemeyi durdurur ya da kontrolsüz kural yamalamasıyla gerilemelere (regression) yol açar.

- **2.3.1.1. GELENEKSEL YAKLAŞIMLAR (WATERFALL / V-MODEL / SPİRAL / ARTIRIMLI):** Saf *Şelale (Waterfall)* modeli tüm gereksinimlerin baştan donuk olmasını varsaydığı için Türkçe tutanak dilinin deneysel doğasına uygun değildir. Buna karşılık *V-Model*'in "her geliştirme adımına karşılık gelen bir doğrulama testi" ilkesi ile *Spiral & Artırımlı Model*'in risk odaklı yinelemeli teslimat yaklaşımı projeye doğrudan değer katmaktadır.
- **2.3.1.2. ÇEVİK YAKLAŞIMLAR (AGILE — SCRUM / KANBAN / XP):** *Scrum*'ın ağır toplantı ve sprint törenleri küçük/tek geliştiricili ekipte gereksiz yük oluşturur. Ancak *Extreme Programming (XP)* içindeki **Test Güdümlü Geliştirme (TDD)** ve sürekli yeniden düzenleme (ör. `celiski.py`'nin 2.629 satırdan 2.025 satıra düşürülüp `capraz_analiz.py`'ye ayrılması) ile *Kanban*'ın öncelikli akış disiplini projeye mükemmel uyum sağlamıştır.
- **2.3.1.3. MODERN YAKLAŞIMLAR:** *Mikroservis ve Bulut Tabanlı Mimari*, %100 çevrimdışı tek makine hedefiyle doğrudan çeliştiği için elenmiştir. *Low-Code/No-Code* platformları Türkçe eklemeli fiil morfolojisi ve UYAP XML/PDF bayt çözümlemesi için yetersizdir. Buna karşılık *API-First (Yerel REST)* yaklaşımı, `web/index.html` ile `arayuz.py` arasında temiz ve test edilebilir JSON sözleşmeleri kurmak için benimsenmiştir.
- **2.3.1.4. HİBRİT YAKLAŞIMLAR (SEÇİLEN MODEL):** Projenin doğasına en uygun model olarak **Hibrit XP (TDD) + V-Model Doğrulama + Artırımlı/Spiral MVP** seçilmiştir. Her geliştirme döngüsü şu 5 zorunlu adımdan geçer: *(1) Kör test setini yaz ve commit et → (2) Kabul/birim testlerini ekle (kırmızı gör) → (3) Modüler kodu yaz → (4) 422 test + `degerlendir.py` ile ölç → (5) Eski setlerde 0 gerileme ve gizlilik denetimiyle sürümü teslim et*.

---

## 2.4. UYGUN YÖNTEMİN SEÇİMİ

### 2.4.1. MEVCUT SİSTEM İLE KARŞILAŞTIRILMASI VE DOĞRULANMASI (USE-CASE, DFD VE VERİ SÖZLÜĞÜ)

Seçilen yöntemin ve hibrit çevrimdışı mimarinin işlevsel bütünlüğü; kullanıcı etkileşimlerini tanımlayan **Kullanım Senaryoları (Use-Case)**, sistemin iç veri hareketini gösteren **Veri Akış Diyagramları (DFD Seviye 0 ve Seviye 1)** ve tüm veri nesnelerinin sınırlarını kesinleştiren **Resmi Veri Sözlüğü** ile doğrulanmıştır.

#### A. Kullanım Senaryosu Kataloğu (`UC-01` – `UC-10`)

| Kod | Kullanım Senaryosu | Aktör | Tetikleyici | Temel Çıktı |
|---|---|---|---|---|
| **UC-01** | Çoklu Tutanak Yükleme ve Ayrıştırma | Soruşturmacı | `.txt`/`.docx`/`.udf`/`.pdf` seçimi | Birleştirilmiş metin + kodlama/tarama uyarısı |
| **UC-02** | Kişisel Veri Maskeleme | Soruşturmacı | Analiz başlatma (`maskele=True`, `kisi_adlari`) | 8 kategorili + `[KİŞİ]` maskeli metin + sayaç |
| **UC-03** | Kural Tabanlı 5 Kategorili Çelişki Analizi | Soruşturmacı | "Analiz Et" / `calistir.py` | 3 sınıflı özet, kartlar, takip soruları, zaman çizelgesi |
| **UC-04** | Opsiyonel Çevrimdışı NLI / Yerel LLM Tarama | Soruşturmacı | `--ai-nli` / `--ai-yerel` seçimi | Kalkanlı ek anlamsal kartlar + `ai_teyitli` birleştirme |
| **UC-05** | Kart İnceleme, Notlama ve Kaynağa Atlama | Soruşturmacı | Kart tıklama / durum seçimi | Kaynak cümlede vurgu + durum/not kaydı |
| **UC-06** | Vaka Kaydetme ve Ek İfade Farkı (`YENİ`) | Soruşturmacı | Vaka `.json` yükleyip ek ifade ekleme | Yalnız yeni çelişkilere `YENİ` rozeti + ön↔ek fark listesi |
| **UC-07** | Yazdırılabilir HTML/PDF Rapor Alma | Soruşturmacı | "Rapor İndir" / `--html` | Notlu, uyarı bandlı tek dosya HTML/PDF raporu |
| **UC-08** | Bağımsız Etiketleme ve Benchmark Ölçümü | Geliştirici / 2. Etiketleyici | `degerlendir.py` / `kappa.py` | Kesinlik, duyarlılık, F1, yanlış alarm, Cohen's κ |
| **UC-09** | Çevrimdışı BERTurk Risk & BİLGE Konu Benzerliği | Soruşturmacı | `--berturk` / `--bilge` veya UI kutucuğu | En yakın riskli/masum referans karşılaştırması & konu benzeri satırlar |
| **UC-10** | Kurumsal Kapalı Ağ `.exe` + SHA-256 Dağıtımı | BT / Güvenlik Birimi | `paketle_exe.bat` & `Get-FileHash` | Bütünlüğü doğrulanmış `SorusturmaCeliskiTespiti.exe`, EDR beyaz liste |

#### B. Detaylı Use-Case Spesifikasyon Kartları (Tam Kapsam: `UC-01` – `UC-10`)

| Alan | **UC-01: Çoklu Tutanak Yükleme ve UYAP/PDF Ayrıştırma** |
|---|---|
| **Aktör / Ön Koşul** | Soruşturmacı — Yerel web sunucusu (`127.0.0.1`) veya `SorusturmaCeliskiTespiti.exe` çalışıyor olmalıdır. |
| **Ana Akış** | 1. Kullanıcı bir veya daha fazla `.txt`, `.docx`, `.udf` veya `.pdf` dosyasını arayüze sürükler. 2. Tarayıcı `FileReader` ile içeriği Base64'e çevirip `POST /api/dosya_oku` ucuna yollar. 3. `arayuz.py` uzantıya göre `udf_metin_oku`, `docx_metin_oku`, `pdf_metin_oku` veya `metin_baytlarini_coz` çağırır. 4. Konuşmacı öneki olmayan düz metin dosyaları dosya adıyla otomatik etiketlenip çalışma alanına eklenir. |
| **Alternatif Akış** | UYAP `.udf` içinde `ŞÜPHELİ/TANIK İFADE TUTANAĞI`, `İfade Tarihi:`, `SORULDU:`/`CEVABEN:` blokları varsa tarih başlığı ve ifade sahibi otomatik çıkarılır. |
| **Hata / İstisna Akışı** | Dosya > 60 MB, boş (0 bayt), eski `.doc` biçimi veya taranmış görüntü PDF ise çökme olmadan açıklayıcı Türkçe `400` hata/uyarı mesajı gösterilir. |
| **Son Koşul** | Tüm tutanaklar tek metin alanında UTF-8 olarak analize hazırdır. |

| Alan | **UC-03: 10 Adımlı Kural Tabanlı Çelişki ve Risk Analizi** |
|---|---|
| **Aktör / Ön Koşul** | Soruşturmacı — Metin alanında en az bir ifade veya tutanak bulunmalıdır. |
| **Ana Akış** | 1. Kullanıcı (isteğe bağlı) kişi adı maske listesini girip "Analiz Et"e tıklar. 2. `POST /api/analiz` → `boru_hatti.analiz_et()` çağrılır. 3. Sırasıyla KVKK maskeleme, UYAP/cümle ayrıştırma, 2 cümleli zamir çözümleme, OCR normalizasyon izi, 5 kategorili çelişki + multi-hop zincir, düzeltme/duyum etiketleme, `kart_id`/takip sorusu üretimi, risk, zaman boşluğu, ifade farkı ve varlık özeti hesaplanır. 4. Sonuç 3 sınıflı özet bandı ve filtrelenebilir kartlar hâlinde ekranda sunulur. |
| **Alternatif Akış** | CLI üzerinden `calistir.py dosya1.udf dosya2.pdf --html rapor.html` çağrıldığında birebir aynı boru hattı çalışır. |
| **Hata / İstisna Akışı** | Geçersiz JSON gövdesinde `400`; tarihsiz göreli ifadelerde analiz devam eder ve ilgili uyarı `uyarilar` listesine eklenir. |
| **Son Koşul** | Soruşturmacı tüm olası tutarsızlıkları, kronolojik boşlukları ve nötr takip sorularını görür. |

| Alan | **UC-04: Opsiyonel Çevrimdışı NLI (`--ai-nli`) / Yerel LLM (`--ai-yerel`) Hibrit Tarama** |
|---|---|
| **Aktör / Ön Koşul** | Soruşturmacı — Yerel önbellekte `mDeBERTa-v3` veya `127.0.0.1` üzerinde Ollama servisi kurulu olmalıdır. |
| **Ana Akış** | 1. Kullanıcı arayüzden NLI (ve isteğe bağlı *Çapraz NLI*) veya Yerel LLM kutusunu işaretler. 2. `boru_hatti.py` önce çekirdek kural motorunu tamamlar. 3. NLI modunda `aday_ciftleri_sec()` (40 satır üstünde maks. 400 aday) + simetrik `(A,B)/(B,A)` puanlama + 10+ deterministik kalkan çalışır; LLM modunda 60 satırlık (12 örtüşmeli) parçalar yerel Ollama'ya gider. 4. `_ai_bulgulari_tekillestir()` kural motorunun zaten yakaladığı çiftleri `ai_teyitli=True` yapar, yalnız yeni örtük çelişkileri ekler. |
| **Hata / İstisna Akışı** | Dış IP/alan adı URL girilirse `YEREL_HOSTLAR` reddeder; Ollama kapalıysa veya `torch` yoksa çekirdek sonucu eksiksiz döner ve yalnız `ai_hata` uyarısı gösterilir. |
| **Son Koşul** | Sıfır veri sızıntısıyla kural + yapay zekâ birleşik tekilleştirilmiş rapor elde edilir. |

| Alan | **UC-06: Vaka Kaydetme ve Ek İfade Sonrası `YENİ` Fark Takibi** |
|---|---|
| **Aktör / Ön Koşul** | Soruşturmacı — Önceki bir analiz oturumundan kaydedilmiş `.json` vaka dosyası mevcuttur. |
| **Ana Akış** | 1. Kullanıcı önceki vaka `.json` dosyasını yükler (metin, kişi maskeleri, kart notları ve `onceki_bulgu_idleri` geri gelir). 2. Yeni alınan ek ifade veya delil tutanağını metne ekler ve yeniden analiz eder. 3. `bulgulari_zenginlestir()` üretilen deterministik `kart_id`'leri `onceki_bulgu_idleri` ile kıyaslar; yalnız yeni ortaya çıkan bulgulara **`YENİ`** rozeti basar. 4. `ifade_fark_analizi()` aynı kişinin ön ve ek ifadeleri arasındaki değişen/eklenen/çıkarılan detayları listeler. |
| **Son Koşul** | Soruşturmacı eski bulguları tekrar okumadan doğrudan yeni çelişkilere odaklanır. |

| Alan | **UC-09: Çevrimdışı BERTurk Risk Karşılaştırması & BİLGE 1B Konu Benzerliği** |
|---|---|
| **Aktör / Ön Koşul** | Soruşturmacı — Yerel önbellekte `dbmdz/bert-base-turkish-cased` veya `BILGEM-AI/Bilge-embedding-1B` ağırlıkları ile `torch/transformers` kurulu olmalıdır. |
| **Ana Akış** | 1. Sayfa açılışında `/api/saglik` uç noktası `berturk_mevcut` ve `bilge_mevcut` bayraklarını döner. 2. Modeller mevcutsa kullanıcı kutucukları işaretler (veya CLI'da `--berturk` / `--bilge` verir). 3. `berturk.py` `use_safetensors` fallback ile modeli çevrimdışı yükler ve her cümleyi referans risk/masum örneklerle karşılaştırır; `yerel_nlp.py` BİLGE kodunu SHA-256 ile doğruladıktan sonra son ifadeye konu bakımından en yakın satırları sıralar. |
| **Hata / İstisna Akışı** | Model veya `torch` kurulu değilse Web UI kutucukları otomatik devre dışı bırakır; CLI'dan çağrılırsa çekirdek analizi bozmadan açık Türkçe kurulum yönlendirmesi basar. |
| **Son Koşul** | Çekirdek kural çıktısının yanında olasılık iddiası taşımayan referans benzerlik tablosu sunulur. |

| Alan | **UC-10: Kurumsal Kapalı Ağ `.exe` + SHA-256 Dağıtım ve Doğrulama** |
|---|---|
| **Aktör / Ön Koşul** | Kurumsal BT / Güvenlik Birimi — `paketle_exe.bat` ile üretilmiş `SorusturmaCeliskiTespiti.exe` ve `.sha256` özet dosyası. |
| **Ana Akış** | 1. BT sorumlusu `Get-FileHash` komutuyla `.exe` SHA-256 özetini `.sha256` dosyasıyla eşleştirir. 2. İsteğe bağlı olarak kurum kod imzalama sertifikasıyla imzalar veya SHA-256'yı EDR/antivirüs beyaz listesine ekler. 3. Dosyayı kapalı ağdaki hedef Windows 10/11 bilgisayara kopyalar; kullanıcı çift tıkla Python'sız başlatır. |
| **Son Koşul** | Sıfır dış ağ trafiği ve bütünlük garantisiyle kurumsal çalışma tezgâhı devreye alınır. |

| Alan | **UC-02: 8 Kategorili Otomatik KVKK Maskeleme ve Kişi Adı Karartma** |
|---|---|
| **Aktör / Ön Koşul** | Soruşturmacı — Çalışma alanında kişisel veri içeren ham tutanak metni bulunur; "Kişisel verileri maskele" seçeneği varsayılan açıktır. |
| **Ana Akış** | 1. Kullanıcı isteğe bağlı olarak `kisi_adlari` alanına maskelenmesini istediği özel adları (`Ahmet Yılmaz, Mehmet Kaya`) yazar. 2. `maskeleme.maskele()` sırasıyla `IBAN`, `KART` (Luhn kontrollü), `TCKN` (mod-10/11 kontrollü), `TELEFON`, `EPOSTA`, `PLAKA` (01–81 il kodu ve ölçü birimi hariç tutmalı), `ADRES` ve `KİŞİ` kategorilerini sıralı yer tutucularla (`[PLAKA_1]`, `[KİŞİ]`) değiştirir. 3. Her kategoride kaç öğe maskelendiği `maske_sayac` sözlüğüyle ekrana ve rapora yazılır. |
| **Alternatif Akış** | CLI'da `--maskesiz` veya UI'da maskeleme kutusu kapatılırsa yalnız yerel çalışma için ham metin korunur. |
| **Son Koşul** | Tutanak metni analiz boru hattına ve opsiyonel yerel AI katmanlarına kişisel veri sızdırmadan aktarılır. |

| Alan | **UC-05: Bulgu Kartı İnceleme, Durum İşaretleme, Notlama ve Kaynağa Atlama** |
|---|---|
| **Aktör / Ön Koşul** | Soruşturmacı — Analiz tamamlanmış ve en az bir bulgu kartı üretilmiştir. |
| **Ana Akış** | 1. Soruşturmacı 3 sınıflı özet bandından (`Güçlü Çelişki` / `İnceleme Gerekli` / `Tutarlı`) veya kategori/kaynak/durum filtresinden hedef kartları süzer. 2. Bir karttaki `#sira1` veya `#sira2` satır referansına tıklar; sol paneldeki numaralı kaynak metin ilgili satıra kayar ve cümleyi vurgular. 3. Kullanıcı kart durumunu *Önemli*, *İncelendi* veya *Çelişki Değil* olarak işaretler ve kendi soruşturmacı notunu yazar. 4. Notlar `kart_id` anahtarıyla bellekte tutulur; kaydedilmemiş not varken sekme kapatılmak istenirse tarayıcı `beforeunload` uyarısı verir. |
| **Son Koşul** | İnsan uzman değerlendirmesi sistematik olarak kayda alınmış ve rapora hazır hâle getirilmiştir. |

| Alan | **UC-07: Tek Dosya Yazdırılabilir HTML / PDF Çalışma Raporu Üretimi** |
|---|---|
| **Aktör / Ön Koşul** | Soruşturmacı — Analiz ve (isteğe bağlı) kart notlaması tamamlanmıştır. |
| **Ana Akış** | 1. Kullanıcı "HTML Rapor İndir" düğmesine tıklar (`POST /api/rapor`) veya CLI'da `--html rapor.html` verir. 2. `rapor_html.html_rapor_olustur()` tüm bulgu kategorilerini, 3 sınıflı özeti, OCR düzeltmelerini, belirsiz zamir uyarılarını, zaman çizelgesini, zaman boşluklarını, ön↔ek ifade farklarını, soruşturmacı notlarını ve sabit `UYARI_NOTU` feragat bandını harici CSS/JS olmadan tek HTML belgesinde birleştirir. 3. Tüm kullanıcı girdileri XSS koruması için HTML-escape edilir. |
| **Son Koşul** | Herhangi bir tarayıcıda çevrimdışı açılabilen ve "Yazdır → PDF olarak kaydet" ile resmî dosya eki yapılabilen rapor elde edilir. |

| Alan | **UC-08: Bağımsız İkinci Etiketleyici ve Benchmark Ölçüm Akışı** |
|---|---|
| **Aktör / Ön Koşul** | Geliştirici / Bağımsız 2. Etiketleyici — Etiketli CSV veri setleri (`veri/`) ve `etiketleme_kiti.py` hazırdır. |
| **Ana Akış** | 1. Geliştirici `python degerlendir.py` ile `v1`–`v8`, `pilot_v12` ve `--risk` `v1`–`v6` setlerinde kesinlik, duyarlılık, F1 ve yanlış alarm sayısını ölçer. 2. Saha doğrulaması için `etiketleme_kiti.py` yazarın etiketlerini temizleyerek `etiketleme_paketi.zip` oluşturur. 3. İkinci etiketleyici `ETIKETLEME_KILAVUZU.md` rehberiyle kör etiketleme yapar; `kappa.py` iki etiketleyici arasındaki Cohen's κ uyumunu ve anlaşmazlık çiftlerini raporlar. |
| **Son Koşul** | Sistem performansı hem regresyon açısından hem de bağımsız insan uyumu açısından objektif olarak belgelenir. |

#### B2. Vaka ve Bulgu Kartı Yaşam Döngüsü Durum Diyagramı (State Machine)

```
┌─────────────────┐   Yükle / Yapıştır   ┌──────────────────┐   Analiz Et (POST /api/analiz)   ┌─────────────────────┐
│  BOŞ ÇALIŞMA    │─────────────────────►│  HAM TUTANAK     │─────────────────────────────────►│  ANALİZ EDİLDİ      │
│  TEZGÂHI        │                      │  HAZIR           │                                  │  (3 Sınıflı Özet)   │
└─────────────────┘                      └──────────────────┘                                  └──────────┬──────────┘
                                                  ▲                                                       │
                                                  │ Ek İfade Ekle + Yeniden Analiz                        │ Kart Seç
                                                  │ (onceki_bulgu_idleri → YENİ rozeti)                   ▼
                                         ┌────────┴─────────┐                                  ┌─────────────────────┐
                                         │  VAKA KAYDEDİLDİ │◄──────── Vaka .json İndir ───────│  İNCELEME ALTINDA   │
                                         │  (Yerel .json)   │                                  │  [Önemli | İncelendi│
                                         └──────────────────┘                                  │   | Çelişki Değil]  │
                                                                                               └──────────┬──────────┘
                                                                                                          │ Rapor İndir
                                                                                                          ▼
                                                                                               ┌─────────────────────┐
                                                                                               │  HTML/PDF RAPOR     │
                                                                                               │  (Notlu + Uyarı)    │
                                                                                               └─────────────────────┘
```

#### C. Veri Akış Diyagramı (DFD — Seviye 0 ve Seviye 1)

```
[DFD SEVİYE 0 — BAĞLAM DİYAGRAMI]
  ┌──────────────────┐   .txt/.docx/.udf/.pdf, Kişi Adları, Notlar    ┌─────────────────────────────┐
  │  SORUŞTURMACI /  │ ─────────────────────────────────────────────► │   SORUŞTURMA ÇELİŞKİ VE     │
  │  ANALİST (Yerel) │ ◄───────────────────────────────────────────── │   RİSK TESPİTİ SİSTEMİ v2.1   │
  └──────────────────┘   3 Sınıflı Rapor, Takip Sorusu, Vaka .json    │     (%100 Çevrimdışı)       │
                                                                      └──────────────┬──────────────┘
                                                                                     │ (Opsiyonel Loopback)
                                                                      ┌──────────────▼──────────────┐
                                                                      │ Yerel Ollama / mDeBERTa-v3  │
                                                                      │ (127.0.0.1 / Yerel Önbellek)│
                                                                      └─────────────────────────────┘

[DFD SEVİYE 1 — MERKEZÎ ANALİZ BORU HATTI]
  Ham Belgeler ──► (1.0 Okuma & UYAP/PDF/OCR) ──► (2.0 KVKK Maskeleme) ──► (3.0 Zamir Çözümleme)
                                                                                    │
                   ┌────────────────────────────────────────────────────────────────┤
                   ▼                                                                ▼
   (4.0 Deterministik Motor: Morfoloji + Zaman + Mantık + Çapraz + Risk)   (5.0 Opsiyonel NLI/LLM
                   │                                                        + 10+ Yanlış Alarm Kalkanı)
                   └───────────────────────────► (6.0 Tekilleştirme, 3 Sınıflı Özet & Takip Sorusu) ◄──┘
                                                               │
                                                               ▼
                                          (7.0 Sunum: Web Arayüzü / CLI / HTML Rapor / Vaka .json)
```

#### D. Resmi Veri Sözlüğü (Data Dictionary)

| Veri Yapısı | Alan Adı | Veri Tipi | İzin Verilen Değerler / Kısıt | Açıklama |
|---|---|---|---|---|
| `konusma_satiri` | `sira` | `int` | `≥ 1`, benzersiz artan | Tutanak içi cümle sıra numarası |
| `konusma_satiri` | `konusmaci` | `str` | Boş olamaz | İfade/delil sahibi adı (ör. `Şüpheli (Ahmet)`) |
| `konusma_satiri` | `rol` | `enum` | `delil`, `tanik`, `supheli`, `diger` | Otomatik algılanan soruşturma rolü |
| `konusma_satiri` | `tarih` | `str \| None` | `YYYY-AA-GG` | `# Tarih:` veya UYAP `İfade Tarihi:` çapası |
| `celiski_karti` | `kart_id` | `str` | Deterministik hash (`kart_kimligi`) | Aynı çift farklı gerekçede dahi benzersiz kimlik |
| `celiski_karti` | `guc` | `enum` | `YÜKSEK`, `ORTA`, `DÜŞÜK` | Kural koşul gücü (olasılık yüzdesi değildir) |
| `celiski_karti` | `sinif` | `enum` | `celiski`, `belirsiz` | 3 sınıflı UI/rapor karar sınıfı |
| `celiski_karti` | `zincir_ifadeler` | `list[dict]` | Opsiyonel, `len ≥ 3` | Multi-hop zincirleme mantık cümle listesi |
| `celiski_karti` | `ai_teyitli` | `bool` | Varsayılan `False` | Hem kural hem AI tarafından doğrulanmış çift |
| `vaka_json` | `onceki_bulgu_idleri` | `list[str]` | Geçmiş `kart_id` listesi | Yeni ifade sonrası `YENİ` fark tespiti için |

### 2.4.2. PAYDAŞ ANALİZİ VE BEKLENTİLERİ (GÜÇ–İLGİ MATRİSİ)

| Paydaş | Güç | İlgi | Yönetim Stratejisi | Temel Çatışma ve Çözüm Dengesi |
|---|---|---|---|---|
| **Proje Sahibi (Musti)** | Yüksek | Yüksek | Yakından Yönet | Hızlı özellik vs. ölçüm disiplini → Test-önce commit kuralı |
| **Soruşturmacılar** | Orta-Yüksek | Yüksek | Aktif Katılım | "Hiçbir çelişki kaçmasın" vs. "Yanlış alarm olmasın" → 3 sınıflı arayüz |
| **BT / Bilgi Güvenliği** | Yüksek | Orta | Memnun Tut | Yapay zekâ gücü vs. veri gizliliği → Bulut AI kapalı, yalnız çevrimdışı |
| **Hukuk / Savcılık** | Yüksek | Orta | Bilgilendir & Uyum Sağla | Otomatik tespit dili vs. hukuki tarafsızlık → Sabit `UYARI_NOTU`, yüzde yasağı |
| **Bağımsız Etiketleyici** | Orta | Orta | Destekle | Öznel yorum farkı → `ETIKETLEME_KILAVUZU.md` + `baglam_yetersiz` ayrı sınıfı |

### 2.4.3. MEVCUT SİSTEMİN KAPSAMLI DEĞERLENDİRMESİ

Mevcut durum derinlemesine incelendiğinde, yeni bir sistemin neden zorunlu olduğu üç açık kanıtla ortaya konmuştur: (1) Manuel inceleme 6 belgeli tek bir dosyada 3 saati aşan insan gücü tüketmekte ve yorgunluk altında kronolojik boşluklar ile ek ifade kaymalarını kaçırmaktadır; (2) Erken `v0.1` prototipi 23 köklü dar sözlüğü, tek konuşmacı sınırı ve 18 yanlış alarmıyla sahada güven vermemiştir; (3) Kurumsal gizlilik ortamında genel bulut yapay zekâları hukuken yasaktır. `v2.1` sürümünde tüm teknik ve mimari borçlar (modülerleştirme, UYAP/PDF, `.exe`, 422 test) kapatılmış; tek açık olgunluk alanı olarak **bağımsız gerçek saha etiketleme verisi** kalmıştır.

### 2.4.4. ALTERNATİF ÇÖZÜM SENARYOLARI & 2.4.5. YÖNTEMLERİN KARŞILAŞTIRILMASI (AĞIRLIKLI MCDA)

Çözüm mimarisi için üç gerçekçi alternatif değerlendirilmiştir:
1. **Alternatif A — Tamamen Bulut LLM API (GPT/Gemini/Claude):** Örtük anlamı yakalamada güçlüdür ancak hassas soruşturma verisini yurt dışı sunuculara aktardığı için **KVKK m. 9 ve CMK m. 157'ye aykırıdır**, sürekli döviz maliyeti doğurur ve halüsinasyon riski taşır. **Elenmiştir.**
2. **Alternatif B — Yalnız Saf Python Kural Motoru:** %100 çevrimdışıdır, milisaniyede çalışır, 0 yanlış alarm üretir ve 8,53 MB `.exe` olarak her bilgisayarda açılır; ancak tamamen farklı kelimelerle kurulan soyut anlamsal çelişkilerde duyarlılık tavanı (~%70–85) vardır. **Zorunlu çekirdek olarak seçilmiştir.**
3. **Alternatif C — Hibrit Çevrimdışı Mimari (Saf Python Çekirdek + Opsiyonel Çevrimdışı NLI/Yerel LLM + 10+ Deterministik Kalkan):** Çekirdeğin sıfır bağımlılık ve 0 yanlış alarm avantajını korurken, güçlü donanımda opsiyonel `--ai-nli` (`mDeBERTa-v3`) veya `--ai-yerel` (Ollama `127.0.0.1`) ile örtük anlamsal çelişkileri de %100 çevrimdışı yakalar; 10+ kalkan yanlış alarmları süzer ve tekilleştirme (`ai_teyitli`) çift kartı önler. **Nihai çözüm olarak seçilmiştir.**

| Karar Kriteri | Ağırlık | Alt. A (Bulut LLM) | Alt. B (Yalnız Kural) | Alt. C (Hibrit Çevrimdışı — SEÇİLEN) |
|---|---:|---:|---:|---:|
| **KVKK / CMK Gizlilik & Çevrimdışı Çalışma** | %30 | 1 (0,30) | 5 (1,50) | **5 (1,50)** |
| **Yanlış Alarm Kontrolü & Açıklanabilirlik** | %25 | 2 (0,50) | 5 (1,25) | **5 (1,25)** |
| **Örtük Anlamsal Çelişki Yakalama Gücü** | %20 | 5 (1,00) | 3 (0,60) | **4,5 (0,90)** |
| **Dağıtım Kolaylığı & Kurulumsuz Çalışma** | %15 | 2 (0,30) | 5 (0,75) | **5 (0,75)** |
| **İşletme Maliyeti & Sürdürülebilirlik** | %10 | 1 (0,10) | 5 (0,50) | **5 (0,50)** |
| **TOPLAM AĞIRLIKLI SKOR (Maks. 5,00)** | **%100** | **2,20 / 5,00** | **4,60 / 5,00** | **4,90 / 5,00 (KAZANAN)** |

### 2.4.6. MALİYET VE ZAMAN ANALİZLERİNİN DEĞERLENDİRMESİ

4,90/5,00 ağırlıklı skorla seçilen Alternatif C, 0 TL yazılım/bulut bütçesi içinde kalarak 25 takvim gününde çekirdek + hibrit entegrasyon + `.exe` teslimatını tamamlamıştır. Opsiyonel AI katmanı çekirdekten tamamen yalıtıldığı için temel sürümün dağıtım takvimini ve dosya boyutunu (8,53 MB) olumsuz etkilememiştir.

### 2.4.7. RİSKLERİN, FIRSATLARIN VE ETKİLERİN KARŞILAŞTIRMALI DEĞERLENDİRMESİ

Mevcut manuel durumun devam etmesi hâlinde her dosyada ~3 saatlik nitelikli uzman zamanı kaybı ve personelin kontrolsüz biçimde harici bulut yapay zekâ araçlarına yönelmesi (**Shadow AI**) riski artarak sürecektir. Yeni sisteme geçişle güvenli kurumsal çevrimdışı alternatif sunulmakta, Türkçe adli NLP alanında yerli ve sürdürülebilir bir altyapı kazanılmakta ve paralel geçiş stratejisiyle insan faktörü direnci en aza indirilmektedir.

### 2.4.8. DOĞRULAMA METODOLOJİSİ VE KABUL KRİTERLERİNİN TANIMLANMASI (RTM)

Her fonksiyonel ve fonksiyonel olmayan gereksinimin hangi modül tarafından gerçekleştirildiği ve hangi otomatik test paketiyle kanıtlandığı aşağıdaki **Gereksinim İzlenebilirlik Matrisi (RTM)** ile belgelenmiştir:

| Gereksinim | Uygulayan Modül(ler) | Doğrulama Test Paketi | Kabul Ölçütü | Durum |
|---|---|---|---|---|
| **FR-01 – FR-03** (Belge, UYAP, OCR) | `on_isleme.py` | `testler_fizibilite.py`, `testler_ileri_ozellikler.py`, `testler_v2.py` | 4 format + `SORULDU/CEVABEN` + OCR 0 hata | **GEÇTİ** |
| **FR-04** (8 Kategorili Maskeleme) | `maskeleme.py` | `testler_v2.py`, `testler_kabul.py` | Luhn/TCKN/Plaka/Adres/Kişi %100 maskeleme | **GEÇTİ** |
| **FR-05 – FR-06** (Morfoloji & Zaman) | `morfoloji.py`, `zaman.py` | `testler_v012`–`v014`, `testler_ileri_ozellikler.py` | 0 gerileme + satırlar arası zaman mirası | **GEÇTİ** |
| **FR-07 – FR-10** (Çapraz, Mantık, Anlam) | `celiski.py`, `capraz_analiz.py`, `mantik.py`, `anlam_kurallari.py` | `testler_sorusturma.py`, `testler_polis_senaryo.py`, `kabul_denemesi.py` | 39/39 kabul + `v1`–`v8` 0 yanlış alarm | **GEÇTİ** |
| **FR-11 – FR-14** (Zamir, Fark, Çizelge) | `sorusturma_ek.py`, `duzeltme.py` | `testler_v13.py`, `testler_ileri_ozellikler.py` | Çoklu zamir, belirsizlik, zaman boşluğu OK | **GEÇTİ** |
| **FR-15** (Risk Motoru) | `risk.py` | `testler_risk.py`, `degerlendir.py --risk` | `v1`–`v6` %100 kesinlik, F1 %95,8–%100,0 | **GEÇTİ** |
| **FR-16** (Çevrimdışı LLM & NLI) | `anlamsal.py`, `nli_katmani.py` | `testler_anlamsal.py`, `testler_nli.py` | Loopback kilidi + `v5`–`v8` NLI 0 yanlış alarm | **GEÇTİ** |
| **FR-17 – FR-18, NFR-01..12** (UI, `.exe`) | `arayuz.py`, `web/index.html`, `rapor_html.py`, `sorusturma_celiski.spec` | `testler_arayuz.py`, `testler_fizibilite.py` + canlı `.exe` testi | `127.0.0.1` canlı UYAP/PDF/DOCX 200 OK | **GEÇTİ** |
| **FR-19** (Ödeme, Kart & Ayrılma) | `odeme.py`, `bilgi_tabani.json`, `anlam_kurallari.py`, `celiski.py` | `testler_yeni_kullanici.py`, `degerlendir.py` (`pilot_v12`) | `pilot_v12` %100 kesinlik/F1 + kart/ayrılma 0 y.alarm | **GEÇTİ** |
| **FR-20** (BERTurk & BİLGE 1B) | `berturk.py`, `yerel_nlp.py`, `BERTurk.cmd`, `web/index.html` | `testler_berturk.py`, `testler_yeni_kullanici.py` | Fallback, SHA-256 BİLGE ve UI pasifleştirme OK | **GEÇTİ** |
| **FR-21, NFR-13..14** (Uzantı, Hız, SHA-256) | `calistir.py`, `paketle_exe.bat`, `morfoloji.py`, `zaman.py`, `mantik.py`, `KURUMSAL_DAGITIM.md` | `testler_fizibilite.py`, `testler_yeni_kullanici.py` | 500 satır < 5 sn (2,79 sn), uzantı reddi, SHA-256 OK | **GEÇTİ** |

### 2.4.9. YÖNETİCİLERİN ONAYI & 2.4.10. KARAR SÜRECİ

#### 2.4.10.1. SONUÇ VE ÖNERİLER

Tüm çözümleme, karşılaştırma ve doğrulama bulgularının sentezi sonucunda **Alternatif C (Hibrit Çevrimdışı Mimari)** ve **Hibrit XP (TDD) + V-Model + Artırımlı MVP** yaşam döngüsü nihai karar olarak onaylanmış ve `v2.1` olarak gerçekleştirilmiştir. İleriye dönük üç kesin stratejik öneri: (1) `etiketleme_paketi.zip` ile 2. bağımsız etiketleyici çalışmasının (`kappa ≥ 0,60`) tamamlanması, (2) gerçek/anonimleştirilmiş kör `v9` setiyle eşiklerin sahaya göre kalibre edilmesi, (3) kurumsal yaygınlaştırma öncesinde `.exe` dosyasının kurumsal kod imzalama sertifikasıyla imzalanmasıdır.

---

## 2.5. YENİ PROJE PLANLAMA

- **2.5.1.1. PLANLAMA RAPORLARININ HAZIRLANMASI:** Onaylanan çözüm yönü temelinde detaylı 5 katmanlı mimari, 23 modüllü paketleme planı, 6 uçlu yerel REST API sözleşmesi, 4 katmanlı test piramidi ve paralel geçiş planı hazırlanmış; çalışma kuralları `CLAUDE.md`, teknik sınırlar `LIMITATIONS.md` ve ölçüm kayıtları `README.md` belgelerinde sabitlenmiştir.
- **2.5.1.2. FİZİBİLİTE (ÇÖZÜMLEME SONRASI KESKİNLEŞTİRİLMİŞ):**

| Fizibilite Boyutu | Nihai Sonuç | Somut Gerekçe |
|---|---|---|
| **Kurumsal ve Kültürel** | **Yüksek** | Karar yetkisini insanda bırakan, yalan/suçluluk iddiası kurmayan şeffaf tasarım |
| **Teknolojik** | **Çok Yüksek** | Saf Python + 8,53 MB `.exe` + opsiyonel çevrimdışı NLI/LLM tüm engelleri aşmıştır |
| **Yasal** | **Çok Yüksek** | %100 çevrimdışı + `127.0.0.1` kilidi + 8 kategorili maskeleme (KVKK/CMK tam uyum) |
| **Finansal** | **Çok Yüksek** | 0 TL lisans/sunucu/API gideri; ilk 5–10 dosyada zaman tasarrufuyla pozitif ROI |
| **Zamansal** | **Yüksek** | v2.1 tamamlandı; yalnız 2–4 haftalık bağımsız saha doğrulama fazı kaldı |
| **Çevresel** | **Çok Yüksek** | < 100 ms yerel CPU, 0 bulut veri merkezi karbon ayak izi, kâğıt tasarrufu |
| **Pazar (Market)** | **Yüksek** | Türkçe eklemeli morfoloji + UYAP + çevrimdışı + 0 TL kombinasyonunda benzersiz konum |

---

# 3. TASARIM

Tasarım aşaması, Çözümleme aşamasında onaylanan gereksinim ve mimari kararların **somut yazılım katmanlarına, modül arayüzlerine, veri yapılarına, iç algoritmalara, yerel REST API uçlarına, ekran yerleşimine ve otomatik doğrulama testlerine** dönüştürüldüğü mühendislik aşamasıdır. Bu bölümde `sorusturma-celiski-tespiti v2.1` sisteminin her bir yapı taşının yalnızca "ne yaptığı" değil, **"neden bu şekilde tasarlandığı" ve "uç durumları (edge-case) nasıl ele aldığı"** somut Türkçe örneklerle açıklanmıştır.

## 3.1. UYGULAMA, İZLEME VE DEĞERLENDİRME

### 3.1.1. YAZILIMIN UYGULANMASI

#### 3.1.1.1. PROJE EKİBİNİN ATANMASI

| Rol | Sorumlu | Temel Yetki ve Görevler |
|---|---|---|
| **Proje Yöneticisi / Ürün Sahibi** | Musti | Kapsam onayı, gizlilik/etik sınır kararları, sürüm ve uzak depo push onayı, saha pilot koordinasyonu |
| **Sistem Mimarı & Baş Geliştirici** | Yazılım & NLP Mühendisliği | 23 çekirdek modülün tasarımı, boru hattı birleştirmesi, morfoloji/zaman/mantık/NLI/LLM entegrasyonu, `.exe` paketleme |
| **Test & Kalite Doğrulama Sorumlusu** | Otomatik Test & Ölçüm Akışı | 18 test dosyası (422 test), `kabul_denemesi.py`, `degerlendir.py` benchmark takibi, gerileme kontrolü |
| **Bağımsız Alan Etiketleyicisi (Saha Fazı)** | Dış Alan Uzmanı (Atanacak) | `etiketleme_paketi.zip` üzerinden kör etiketleme ve `kappa.py` uyum ölçümü |

#### 3.1.1.2. ZAMAN PLANLAMASI (YAŞAM DÖNGÜSÜ FAZLARI)

1. **Faz 1 — Temel Çekirdek ve Morfoloji (v0.1 → v0.1.4):** Temel kural motoru, zaman motoru, sözlüksüz Türkçe morfoloji çözümleyicisi, risk tarayıcı, `v1`–`v5` ölçüm setleri ve etiketleme kiti.
2. **Faz 2 — Soruşturma Çalışma Tezgâhı ve Ortak Boru Hattı (v1.3 → v2.0):** `boru_hatti.py` merkezîleştirilmesi, `web/index.html` + `arayuz.py` yerel web sunucusu, `.docx`/`.udf` okuma, vaka `.json` kaydet/yükle, takip soruları, zaman boşlukları ve `rapor_html.py`.
3. **Faz 3 — Çevrimdışı Yapay Zekâ, UYAP, Modülerleştirme ve Paketleme (v2.0.6 → v2.1):** `anlamsal.py` (Ollama/localhost LLM + 10+ yanlış alarm kalkanı), `nli_katmani.py` (`mDeBERTa-v3`), 3+ cümle multi-hop mantık zinciri, metin `.pdf` okuyucu, UYAP `SORULDU/CEVABEN`, `capraz_analiz.py` ayrıştırması ve `SorusturmaCeliskiTespiti.exe` (8,53 MB).
4. **Faz 4 — Saha Doğrulama ve Yaygınlaştırma (Planlanan):** Uzak depo senkronu (`18bffd1`, `76dad11`), temiz Windows `.exe` testi, 2. etiketleyici `kappa.py` ölçümü ve kör `v9` veri seti.

#### 3.1.1.3. UYGULAMANIN GERÇEKLEŞTİRİLMESİ

##### A. 5 Katmanlı Sistem Mimarisi ve Döngüsüz Modül Bağımlılık Diyagramı

Sistemin mimari tasarımında **Tek Sorumluluk (Single Responsibility)** ve **Bağımlılık Yalıtımı (Dependency Isolation)** ilkeleri esas alınmıştır. Üst sunum katmanı (Web UI ve CLI) hiçbir zaman doğrudan kural motoru iç fonksiyonlarını çağırmaz; her iki istemci de yalnızca merkezî `boru_hatti.py` orkestratörü üzerinden konuşur. Benzer biçimde, opsiyonel yapay zekâ katmanı (`anlamsal.py`, `nli_katmani.py`) çekirdekten tamamen yalıtılmıştır; bu sayede `torch` veya `Ollama` kurulu olmayan bilgisayarlarda çekirdek sıfır hata ile çalışmaya devam eder.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ 1. SUNUM & İSTEMCİ KATMANI (127.0.0.1 — Çevrimdışı, Sıfır CDN)               │
│    • web/index.html (829 satır)   • calistir.py (266)   • cizelge.py (79)    │
│    • rapor_html.py (377 satır)    • rapor_olustur.py (283 satır)             │
├──────────────────────────────────────────────────────────────────────────────┤
│ 2. YEREL UYGULAMA SUNUCUSU & ORKESTRASYON KATMANI                            │
│    • arayuz.py (221 satır): ThreadingHTTPServer, 127.0.0.1, otomatik port    │
│    • boru_hatti.py (364 satır): CLI & Web ortak 10 adımlı analiz boru hattı  │
├──────────────────────────────────────────────────────────────────────────────┤
│ 3. ÖN İŞLEME, NORMALİZASYON & GİZLİLİK KATMANI                               │
│    • on_isleme.py (726)           • maskeleme.py (159)  • sorusturma_ek.py   │
├──────────────────────────────────────────────────────────────────────────────┤
│ 4. DETERMINİSTİK ANALİZ & SEMBOLİK ÇIKARIM ÇEKİRDEĞİ (Saf Python)           │
│    • celiski.py (2025)            • capraz_analiz.py (660)                   │
│    • morfoloji.py (421)           • zaman.py (860)                           │
│    • anlam_kurallari.py (631)     • mantik.py (689) + bilgi_tabani.json      │
│    • duzeltme.py (50)             • risk.py (369)                            │
├──────────────────────────────────────────────────────────────────────────────┤
│ 5. OPSİYONEL ÇEVRİMDIŞI YAPAY ZEKÂ KATMANI (Loopback / Yerel Önbellek)      │
│    • anlamsal.py (1432): Ollama/localhost + 10+ yanlış alarm kalkanı         │
│    • nli_katmani.py (563): mDeBERTa-v3 cross-encoder, ters-indeks, mini-batch│
└──────────────────────────────────────────────────────────────────────────────┘

[DÖNGÜSÜZ MODÜL BAĞIMLILIK AKIŞI (ACYCLIC DEPENDENCY GRAPH)]
  web/index.html ──(HTTP JSON)──► arayuz.py ──┐
                                              ├──► boru_hatti.py ──► rapor_html.py
  CLI (Terminal) ───────────────► calistir.py ┘         │
                                                        ├──► maskeleme.py / on_isleme.py
                                                        ├──► sorusturma_ek.py / duzeltme.py / risk.py
                                                        ├──► celiski.py ◄──► capraz_analiz.py
                                                        │       └──► morfoloji.py, zaman.py,
                                                        │            anlam_kurallari.py, mantik.py (bilgi_tabani.json)
                                                        └──► anlamsal.py ──► nli_katmani.py (opsiyonel)
```

##### B. UML Sıra Diyagramı (`POST /api/analiz` Uçtan Uca Çağrı Akışı)

```
Tarayıcı          arayuz.py        boru_hatti.py     on_isleme/maske    celiski/capraz/mantik    anlamsal/nli
   │                  │                  │                  │                     │                    │
   │──POST /api/analiz►                  │                  │                     │                    │
   │                  │──_json_oku()─────│                  │                     │                    │
   │                  │  (≤60MB, [0,1])  │                  │                     │                    │
   │                  │──analiz_et()────►│                  │                     │                    │
   │                  │                  │──maskele()──────►│                     │                    │
   │                  │                  │◄─maskeli_metin───│                     │                    │
   │                  │                  │──tutanak_oku()──►│ (UYAP/OCR/Rol)      │                    │
   │                  │                  │◄─konusma[]───────│                     │                    │
   │                  │                  │──zamir_coz()─────│                     │                    │
   │                  │                  │──tum_celiskileri_bul()────────────────►│                    │
   │                  │                  │◄─delil/tanik/capraz/kendi_ici/zincir───│                    │
   │                  │                  │──etiketle() + zenginlestir() + risk()  │                    │
   │                  │                  │──(opsiyonel) anlamsal_analiz()─────────────────────────────►│
   │                  │                  │◄─ek_ai_kartlar (kalkanlı, loopback)─────────────────────────│
   │                  │                  │──_ai_bulgulari_tekillestir() (ai_teyitli)                   │
   │                  │◄─sonuc_json──────│                                                             │
   │◄──200 OK JSON────│                                                                                │
```

##### C. Modül Envanteri (29 Çekirdek Python Modülü — Toplam 13.783 Satır)

| Modül | Satır | Temel Fonksiyonlar ve Sorumluluk Alanı |
|---|---:|---|
| `celiski.py` | 2.098 | İddia çıkarma (`lru_cache`), `az kalsın` kalkanı, `22:15'te şahıs` dakika koruması, refakat eşya/silah filtresi, `silah:kesici alet` ↔ `çakı/bıçak` üst kavram eşleşmesi |
| `anlamsal.py` | 1.432 | `yerel_modelleri_listele`, `konusma_parcala`, `anlamsal_analiz` + 10+ yanlış alarm kalkanı |
| `sorusturma_ek.py` | 1.049 | `zamir_coz`, `kart_kimligi`, `takip_sorusu_uret`, `bulgu_siniflandir`, `ifade_fark_analizi`, `zaman_bosluklari_bul`, `varlik_iliski_ozeti` (`meydan`/`ikamet` dâhil) |
| `zaman.py` | 875 | `zaman_bul` / `zaman_kelimelerden` (`lru_cache`), `goreliyi_sabitle`, `gun_kapsar`, `zaman_mirasi_uygula` |
| `on_isleme.py` | 803 | `tutanak_oku_ayrintili`, `docx/udf/pdf_metin_oku`, köşeli bölüm başlıkları (`[DELİL - ...]`, `[ŞÜPHELİ - ...]`), UYAP `EK İFADE` ve `Tarih: ... Saat: ...` başlık filtresi, `ocr_ve_ascii_norm`, `kelimeler_ekli` (`lru_cache`) |
| `mantik.py` | 694 | `bilgi_tabani_yukle`, `_metin_bul` (C-seviyesi ön filtreli), `mantik_celiskileri_bul`, `capraz_mantik`, `zincir_celiskileri_bul` |
| `capraz_analiz.py` | 1.055 | `konusmaci_rolu`, `delil_celiskileri_bul`, `_ek_delil_ifade_bul` (transfer/ödeme/görüşme), `_genel_sorusturma_ekle` (`v2.4` genel desenler + `v2.4.1` örtük dünya bilgisi kuralları + tarih/alıntı/hipotetik filtreleri), `tanik_supheli_celiskileri_bul`, `capraz_celiskileri_bul`, `zaman_cizelgesi_olustur` |
| `anlam_kurallari.py` | 750 | `ek_celiskileri_bul` (20 genel anlamsal kural: finans, imza, kart/nakit, direksiyon, kurum, yetkinlik, mekân ayrılma, kaçır/yetiş, yemedim/yedim, iptal/bin, mesaj okundu ve genişletilmiş yalnızlık) |
| `nli_katmani.py` | 563 | `nli_mevcut_mu`, `cift_puanla`, `aday_ciftleri_sec`, `nli_analiz` (`mDeBERTa-v3-base-mnli-xnli`) |
| `morfoloji.py` | 430 | `anahtar`, `cozumle` (`lru_cache`), `zarf_fiil_cozumle`, `ettirgen_mi`, `edilgen_etken_eslesir` |
| `rapor_html.py` | 385 | `html_rapor_olustur` — tek başına açılabilir, yazdırılabilir (Print/PDF uyumlu) HTML çalışma raporu |
| `risk.py` | 380 | `cumleyi_tara`, `konusmayi_tara`, `kendi_eylemi_mi`, `kendi_hesap_gecmis` kalkanı, `tus_adlarini_ayikla` |
| `boru_hatti.py` | 430 | `analiz_et` (`surum="2.3"`), `konusma_analiz_et`, yorum maske hijyeni, BERTurk/BİLGE/NLI/LLM orkestrasyonu ve tekilleştirme |
| `degerlendir.py` | 357 | Kural, hibrit (`--ai-yerel`, `--ai-nli`) ve `--risk` veri setleri üzerinde ölçüm motoru |
| `rapor_olustur.py` | 283 | `olcumler/` kayıtlarından karşılaştırmalı sürüm raporu (HTML/PDF) üreticisi |
| `calistir.py` | 307 | Komut satırı arayüzü (`--kisi`, `--html`, `--json`, `--ai-yerel`, `--ai-nli`, `--berturk`, `--bilge`, katı uzantı denetimi) |
| `arayuz.py` | 321 | `YerelHTTPServer` (`ThreadingHTTPServer`), tek-örnek çalışma kontrolü, 7 yerel REST API uç noktası (`/api/yerel_llm_baslat` tek tıkla Ollama başlatma dahil) |
| `etiketleme_kiti.py` | 224 | İkinci etiketleyici için boş şablon, `etiketleme_paketi.zip` üretimi ve veri denetimi |
| `yerel_nlp.py` | 166 | Çevrimdışı `NLI` ve SHA-256 doğrulamalı `BILGEM-AI/Bilge-embedding-1B` konu benzerliği katmanı |
| `berturk.py` | 175 | Çevrimdışı `dbmdz/bert-base-turkish-cased` (`use_safetensors` fallback, yerel snapshot kontrolü) risk referans karşılaştırması |
| `maskeleme.py` | 159 | `maskele`, `luhn_gecerli`, `tckn_gecerli`, `plaka_gecerli` (8 kategorili KVKK maskeleme) |
| `odeme.py` | 144 | `odeme_bilgisi`, `odeme_belirsiz_mi`, `odeme_baglami_uyumlu_mu`, `odeme_farki` (alıcı/amaç/taksit/toplam ayrımı) |
| `kabul_denemesi.py` | 105 | Belge 7. bölümdeki 39 referans senaryo doğrulayıcısı |
| `cizelge.py` | 79 | Bağımsız kronolojik konuşmacı zaman çizelgesi aracı |
| `duzeltme.py` | 50 | *"aslında, pardon, yanlış söyledim"* tabanlı olası düzeltme etiketleyicisi |
| `kappa.py` | 47 | Etiketleyiciler arası Cohen's kappa (κ) hesaplayıcısı |
| `berturk_kur.py` / `berturk_olc.py` | 65 | Hazırlık ortamında çevrimdışı BERTurk/mDeBERTa önbellek kurulum ve ölçüm yardımcıları |

##### D. 12 Çekirdek Motorun Açıklamalı ve Örnekli Algoritmik Tasarımı

1. **Ön İşleme, UYAP/PDF Okuma ve OCR Normalizasyonu (`on_isleme.py`):**
   - *Tasarım Gerekçesi:* Gerçek soruşturma belgeleri farklı araçlardan (UYAP, Word, tarayıcı, PDF çıktısı) geldiği için, metni harici kütüphane gerektirmeden temizleyip standart cümle listesine çevirmek tüm boru hattının temelidir.
   - *Çalışma Mantığı:* `.txt` için UTF-16/UTF-8/cp1254 otomatik kodlama çözümü (`metin_baytlarini_coz`); `.docx` için bellek içi ZIP/XML (`w:br` satır sonu ve `w:tab` sekme korumalı); UYAP `.udf` için `content.xml` ayrıştırması; `.pdf` için saf Python `FlateDecode` + UTF-16BE çözümleme (taranmış görüntü PDF algılandığında sessizce boş geçmek yerine açık uyarı verir). UYAP `ŞÜPHELİ/TANIK İFADE TUTANAĞI` bloklarında `İfade Tarihi:`, `Adı Soyadı:`, `Sıfatı:` üst bilgileri okunur ve çok satırlı `SORULDU:` / `CEVABEN:` akışında cevaplar doğru kişiye bağlanır. `ocr_ve_ascii_norm` fonksiyonu ise `g1tmed1m → gitmedim`, `Ã§ıkmadım → çıkmadım` gibi bozulmaları onarır ve yapılan her düzeltmeyi şeffaf biçimde rapora ekler.

2. **Kişisel Veri Maskeleme Motoru (`maskeleme.py`):**
   - *Tasarım Gerekçesi:* Sadece ham düzenli ifadelerle (regex) 11 haneli her sayıyı TCKN veya 16 haneli her sayıyı kredi kartı sanmak tutanaklardaki dosya/tutanak/seri numaralarını yanlışlıkla siler.
   - *Çalışma Mantığı:* 8 kategori matematiksel doğrulamayla maskelenir: `IBAN` (`TR` + 24 hane), `KART` (16 hane + **`luhn_gecerli`**), `TCKN` (11 hane + mod-10/11 **`tckn_gecerli`**), `TELEFON`, `EPOSTA`, `PLAKA` (01–81 il kodu + **`plaka_gecerli`** + ölçü/birim dışlama `_PLAKA_BIRIM_DISLA`), `ADRES` (Mahalle/Cadde/Sokak/No) ve kullanıcı tanımlı `kisi_adlari` (`[KİŞİ]`).

3. **Sözlüksüz Türkçe Morfoloji Motoru (`morfoloji.py`):**
   - *Tasarım Gerekçesi:* Türkçe sondan eklemeli (agglutinative) bir dildir; 23 köklü sabit sözlük (`v0.1`) yeni her fiilde başarısız olmuştur.
   - *Çalışma Mantığı:* `cozumle()` fonksiyonu bir fiili sondan başa doğru soyar: `Gövde + [Olumsuzluk (-ma/-me) / Yeterlilik (-abil/-ama)] + [Zaman/Kip (-dı, -mış, -yor, -acak, -r/-maz, -malı/-meli, birleşik geçmiş -yordu/-mıştı)] + [Kişi Eki]`. Ardından `anahtar()` fonksiyonu ünlü daralması ve ünsüz yumuşamasını normalize eder (son ünlü düşer, `d→t`: *"bekledim"* ve *"bekliyorum"* aynı `bekl` anahtarında, *"ettim"* ve *"ediyorum"* aynı `et` anahtarında buluşur). İleri dil ayrımları olarak `-madan/-meden` ve `-(y)ıp/-(y)ip` ulaçları (`zarf_fiil_cozumle`), edilgen–etken eşleşmesi (`edilgen_etken_eslesir`) ve ettirgen–etken ayrımı (`ettirgen_mi` — *"yaptım"* ile *"yaptırdım"* farklı eylemdir) uygulanır; ad/sıfat karışmasına karşı ünlü/ünsüz uyumu ve `-ydı` ek-fiil koruması devrededir.

4. **Zaman Motoru ve Satırlar Arası Zaman Mirası (`zaman.py`):**
   - *Tasarım Gerekçesi:* *"Dün saat sekizde evdeydim"* ile *"Dün akşam kafedeydim"* çelişebilirken, *"Dün sabah evdeydim"* ile *"Dün akşam işteydim"* çelişmez. Zaman motoru bu ayrımı hassas biçimde kurar.
   - *Çalışma Mantığı:* Yazıyla/sayıyla saat (`saat sekizde`, `22:15`, `22 sularında`), saat aralığı (`20:00–23:00`), gün dilimi, hafta içi/hafta sonu kapsaması (`gun_kapsar`: `"hafta sonu" ⊇ cumartesi/pazar`, `"geçen hafta" ⊇ "geçen hafta salı"`) çözümlenir. `# Tarih:` veya UYAP `İfade Tarihi:` verildiğinde `"dün"`, `"evvelsi gün"` ifadeleri mutlak takvim tarihine sabitlenir (`goreliyi_sabitle`). Yalnızca olumsuzun zamanı olumluyu kapsıyorsa yönlü karşılaştırma yapılır (*"dün aramadım"* ⊇ *"dün öğlen aradım"*). Ayrıca `zaman_mirasi_uygula()` ardışık satırlardaki `"ertesi sabah"`, `"aynı gece"`, `"bir önceki gün"` ifadelerine önceki satırdan tarih/zaman mirası aktarır.

5. **Sembolik Bilgi Tabanı (`bilgi_tabani.json`) ve Multi-Hop Mantık Motoru (`mantik.py`):**
   - *Tasarım Gerekçesi:* Bazı çelişkiler aynı fiilin olumlu/olumsuz hâli değil, fiziksel veya mantıksal imkânsızlıktır (*"Ehliyetim yok / araba kullanmayı bilmem"* ↔ *"Arabayı ben sürdüm"*).
   - *Çalışma Mantığı:* `bilgi_tabani.json` içinde **24 durum**, **22 ön koşul** ve **2 sayısal koşul** bulunur (`kurak→kar`, `elektrikler kesik→elektrik`, `internet yok→internet`, `sular kesik→su`, `telefonum kapalı→telefon_acik`, `hiç param yok→para`, `ayağım kırık→yuruyebilir`, `zifiri karanlık/gözlüğüm yoktu→gorus_net`, `kapı kilitli`, `ehliyetim yok→arac_surebilir`, `uyuyordum→uyanik`, `kolum kırık→kol_saglam`, `yüzme bilmiyorum→yuzebilir`, `kamera bozuk→kamera_calisir`, `hiç dokunmadım→temas`, `hiç kumar oynamadım→kumar`, `hiç içki içmedim→alkol`, `kutuyu açmadım→kap_acik`, `hiç yurt dışına çıkmadım→yurt_disi`, `arabam tamirde→arac_kullanilabilir`, `hiçbir banka hesabım yok→banka_hesabi`, `tabletimi hiç açmadım→tablet_acik`, `bilgisayarımı hiç açmadım→bilgisayar_acik`). Ayrıca `zincir_celiskileri_bul()` 3+ cümleye yayılan dolaylı zincirleri (ulaşım/araç yokluğu + alternatif ulaşım yokluğu + uzak seyahat; nakit/kart yokluğu + ödeme; tekil anahtar/erişim; geçişli konum) `mantik_zincir` kartıyla adım adım gösterir.

6. **Çok Kaynaklı Çapraz Analiz ve Örtük Anlam Motoru (`capraz_analiz.py`, `celiski.py`, `anlam_kurallari.py`):**
   - Konuşmacı rollerini (`konusmaci_rolu`) satır başı etiketlerinden otomatik tanır: **Delil** (`Kamera`, `KGYS`, `PTS`, `HTS`, `Baz`, `Kriminal`, `Adli`, `Rapor`), **Tanık** (`Görgü Tanığı`, `Tanık`, `Mağdur`, `Müşteki`), **Şüpheli** (`Şüpheli`, `Sanık`, `Zanlı`, `Fail`). 5 analiz katmanı (`delil_ifade`, `tanik_supheli`, `capraz`, `kendi_ici`, `zaman_cizelgesi`) üretir; `anlam_kurallari.py` ise edilgen finansal çıkış, farklı belge imza koruması, kart vs nakit, direksiyon/sürücü, kurum aidiyeti, yabancı dil/müzik yetkinliği ve ücretsiz↔zorunlu ücret gibi örtük çelişkileri yakalar.

7. **Çevrimdışı Yerel LLM Katmanı ve 10+ Yanlış Alarm Kalkanı (`anlamsal.py`):**
   - *Tasarım Gerekçesi:* Küçük yerel LLM'ler (4B) uzun bağlamlarda veya çok-görevli şemalarda zorlama çelişkiler üretebilir. Bu nedenle LLM çağrısından önce deterministik ön-eleme ve 10+ kalkan çalıştırılır; bu tasarım `gemma3:4b` F1 skorunu `v6`'da %79,6'dan %90,7'ye yükseltmiştir.
   - *Parametreler:* `YEREL_HOSTLAR = {'127.0.0.1', '::1', 'localhost'}`, `VARSAYILAN_YEREL_MODEL = 'gemma3:4b'`, `VARSAYILAN_NUM_CTX = 8192` → `MAKS_NUM_CTX = 16384`, `PARCA_MAKS_SATIR = 60`, `PARCA_ORTUSME = 12`, `PARCA_MAKS_KARAKTER = 9000`, Türkçe model öncelik sırası (`gemma3 > qwen3 > qwen2.5 > trendyol > turkcell > llama3.1 > llama3 > mistral > gemma2`). Kalkanlar: `bu yıl hiç ≠ geçen yıl`, parça–bütün, `hesap ≠ kart`, ters yönlü borç alma–verme, satma vs kiralama, kapatmama vs sessiz/uyku modu, pişirme vs servis, derece nüansı, alışkanlık vs istisna, plan vs vazgeçme, 3. kişi yalın vs tamlamalı unvan, yardım vs para vermeme ve farklı özneli ilgisiz çift koruması.

8. **Çevrimdışı NLI Cross-Encoder Katmanı (`nli_katmani.py`):**
   - *Tasarım Gerekçesi:* Tek yönlü NLI puanlaması asimetrik yanlış alarmlara açıktır. Bu nedenle `cift_puanla()` her `(A, B)` çiftini hem `A→B` hem `B→A` yönünde puanlar; her iki yön `VARSAYILAN_MIN_YON_ESIK = 0.40` üstünde ve ortalama skor aynı konuşmacıda `VARSAYILAN_ESIK_ORTA = 0.70` (`YÜKSEK ≥ 0.85`), çapraz konuşmacıda (`--ai-nli-capraz`) `VARSAYILAN_CAPRAZ_ESIK_ORTA = 0.78` üstündeyse bulgu üretilir. 40 satırın üzerindeki dosyalarda ters-indeks aday seçici (`VARSAYILAN_MAKS_ADAY = 400`, `VARSAYILAN_BATCH_BOYUT = 32`) `O(N²)` patlamasını önler.

9. **Zamir Çözümleme, 3 Sınıflı Özet ve Risk Motoru (`sorusturma_ek.py`, `risk.py`):**
   - `zamir_coz()` 2 cümlelik pencerede tekil (`O/Onu/Ona/Kendisi`), çoğul (`İkisini de/Onları`), sıralı (`İlki/İkincisi/Diğeri`) ve kısmi eleme zamirlerini çözer; belirsiz tekil zamirleri yanlış bağlamamak için `belirsiz_zamirler` uyarısı olarak raporlar. `bulgu_siniflandir()` her bulguyu `Güçlü Çelişki` / `İnceleme Gerekli` / `Tutarlı` sınıfına ayırır. `risk.py` 5 kategoride (`Acele ettirme`, `Gizlilik isteme`, `Güven telkini`, `Korkutma`, `Para/şifre/kod`) kelime tabanlı tarama yapar; koruyucu uyarıları (`"Bankanız şifre istemez"`), konuşmacının kendi eylemini (`kendi_eylemi_mi`) ve 1. kişi geçmiş hesap akışı beyanlarını (`kendi_hesap_gecmis` — ör. *"Hesabıma [IBAN] numarasından para gelmedi"*) ayırarak yanlış alarmı önler.

10. **Ödeme Tutarı ve İşlem Bağlamı Motoru (`odeme.py`, `bilgi_tabani.json`, `anlam_kurallari.py` Kural 16):**
    - *Tasarım Gerekçesi:* İki ayrı cümlede farklı para tutarlarının geçmesi her zaman çelişki değildir (ör. *"kira için 10.000 TL"* ile *"elektrik faturası için 1.500 TL"* veya *"ilk taksit 5.000 TL"* ile *"ikinci taksit 3.000 TL"*). Benzer şekilde *"yaklaşık 5.000 TL"* gibi belirsiz tutarlar kesin sayısal çelişki sayılmamalıdır.
    - *Çalışma Mantığı:* `odeme_bilgisi()` `Decimal` hassasiyetiyle tek ve açık tutarı, para birimini, alıcıyı (`Ali'ye`), amacı (30+ kalem: `kira`, `borç`, `kapora`, `fatura`, `taksit` vb.), sıra/taksit numarasını (`ilk`, `ikinci`, `son`) ve `toplam` bayrağını çıkarır. `odeme_baglami_uyumlu_mu()` farklı birim, farklı alıcı, farklı amaç, farklı taksit veya toplam↔kısmi uyumsuzluğunu eler. Ek olarak `bilgi_tabani.json` `kart_kullanimi` ön koşulu (*"hiç kart kullanmadım / kredi kartım yok"* ↔ *"kredi kartımla ödedim"*) ve `anlam_kurallari.py` Kural 16 (aynı zaman diliminde mekândan ayrılma ↔ hâlâ içeride olma / dışarı adım atmama, saat kesişimi korumalı) ile `celiski.py` gerçekleşmemiş yaklaşma (`"az kalsın"`, `"az daha"`, `"ramak kala"`) kalkanı devrededir.

11. **Çevrimdışı BERTurk Risk Karşılaştırma & BİLGE Embedding 1B Katmanı (`berturk.py`, `yerel_nlp.py`):**
    - *Tasarım Gerekçesi:* Kural tabanlı risk taramasının yanında insan incelemesine referans örnek benzerliği ve uzun ifadelerde konu bakımından en yakın satırları bulma yeteneği kazandırmak, ancak bunu sıfır dış ağ trafiği ve tedarik zinciri güvenliğiyle yapmaktır.
    - *Çalışma Mantığı:* `Berturk` sınıfı `dbmdz/bert-base-turkish-cased` modelini sabit revizyon SHA'sı (`SURUM`) ve `local_files_only=True` ile yükler; önce `use_safetensors=True`, yoksa (`OSError`) otomatik `use_safetensors=False` fallback uygular ve her cümleyi `veri/risk_veri_v1.csv` referans vektörleriyle kosinüs benzerliğinde kıyaslar. `bilge_vektorler()` ise `BILGEM-AI/Bilge-embedding-1B` özel model kodunu (`modeling_llama_bidirect.py`) yüklemeden önce sabit `SHA-256` özetiyle (`KOD_SHA`) doğrular. Kurulu olmayan modeller `/api/saglik` üzerinden Web UI'da otomatik devre dışı bırakılır.

12. **Çok Katmanlı Deterministik Önbellekleme ve Ön Filtreleme Mimarisi (`zaman.py`, `morfoloji.py`, `celiski.py`, `on_isleme.py`, `mantik.py`):**
    - *Tasarım Gerekçesi:* 500+ satırlık büyük soruşturma dosyalarında kendi-içi, delil-ifade, tanık-şüpheli, çapraz ve mantık motorları aynı cümleler üzerinde tekrarlı morfolojik çözümleme, zaman çıkarımı ve düzenli ifade taraması yapmaktaydı (22,8 sn).
    - *Çalışma Mantığı:* Saf ve deterministik alt fonksiyonlara güvenli (kopya döndüren) `@lru_cache` katmanı eklendi: `morfoloji.cozumle` (8192), `celiski._eylem_kok_listesi` / `govde` (8192), `celiski._tutanak_norm` / `iddialari_cikar` (4096/2048), `zaman.zaman_bul` / `zaman_kelimelerden` (4096) ve `on_isleme.kelimeler_ekli` (4096). Ek olarak `mantik._metin_bul` fonksiyonuna C-seviyesi alt-dize ön filtresi konarak %99+ eşleşmeyen regex çağrısı elendi ve 500 satır süresi **22,79 sn'den 2,79 sn'ye (~8,2x hızlanma)** indirildi. Ayrıca `capraz_analiz._saat_bicimle()` ile zaman çizelgesindeki kayan nokta dakika kırpması (`22:16→22:15`) giderildi.

##### E. Somut Uçtan Uca Örnek Vaka İzi (Worked End-to-End Trace)

`arayuz.py` içindeki gömülü örnek soruşturma dosyasının 10 adımlı boru hattından adım adım geçişi aşağıda gösterilmiştir:
- **Ham Girdi:** `# Tarih: 2026-12-13` altında `Kamera Kaydı` (*"Dün saat 22:15'te Atatürk Mahallesi Gazi Caddesi No: 14 banka önünde maskeli 3 kişi mavi araba ile görüntülendi"*), `PTS Kaydı` (*"Dün saat 22:18'de 34 ABC 123 plakalı mavi araba meydan çıkışından geçti"*), `Kriminal Rapor` (*"Olay yerinde bıçak vardı"*), `Görgü Tanığı` (*"Dün saat 22:15'te şahsı bankada müşahade ettim. Maskeliydi, 3 kişiydiler ve siyah motorla kaçtılar. Duyduğuma göre elinde silah vardı"*) ve `Şüpheli` (*"Dün 20:00 ile 23:00 arası ikametimdeydim, ikametimden çıkmadım. Tek başımaydım, maske takmadım ve yanımda bıçak yoktu"*).
- **Adım 1 (KVKK Maskeleme):** `Atatürk Mahallesi Gazi Caddesi No: 14` → `[ADRES-1]`; `34 ABC 123` → `[PLAKA-1]`.
- **Adım 2 (Tarih & Rol Ayrıştırma):** `"Dün"` ifadeleri `2026-12-12` tarihine sabitlenir; roller `delil`, `tanik`, `supheli` olarak ayrılır; `"ikametimdeydim"` → ev/ikamet, `"müşahade ettim"` → gördüm olarak normalize edilir.
- **Adım 3 (Üretilen Çelişki Kartları):** (1) `delil_ifade` **YÜKSEK / Güçlü Çelişki**: Kamera (`22:15 banka önü, maskeli, 3 kişi`) ↔ Şüpheli (`20:00–23:00 ikamet, tek başına, maskesiz`); (2) `delil_ifade` **YÜKSEK / Güçlü Çelişki**: Kriminal (`bıçak vardı`) ↔ Şüpheli (`yanımda bıçak yoktu`); (3) `delil_ifade` **ORTA / İnceleme Gerekli**: Kamera/PTS (`mavi araba`) ↔ Tanık (`siyah motor`); (4) `tanik_supheli` **DÜŞÜK / İnceleme Gerekli**: Tanık (`Duyduğuma göre silah vardı` → **`[not: duyum ifadesi]`**) ↔ Şüpheli (`silah yoktu`).
- **Adım 4 (Çıktı):** Her kart için yönlendirici olmayan nötr takip sorusu, kronolojik zaman çizelgesi (`20:00–23:00`, `22:15`, `22:18`) ve 3 sınıflı özet bandı üretilir.

##### F. Kullanıcı Arayüzü Tel Kafesi (UI Wireframe — `web/index.html`)

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│ SORUŞTURMA ÇELİŞKİ VE RİSK TESPİTİ (v2.1)       [Örnek Vaka] [Vaka Yükle/Kaydet] │
│ [!] Not: Bu çıktı delil değildir; nihai değerlendirme soruşturmacıya aittir.     │
├──────────────────────────────────────────────────────────────────────────────────┤
│ ┌─ DOSYA YÜKLE (.txt/.docx/.udf/.pdf) ──┐ ┌─ AYARLAR ──────────────────────────┐ │
│ │  Sürükle-Bırak / Çoklu Dosya Seç      │ │ [x] KVKK Maskele   Kişi: [Ahmet..] │ │
│ │  [ Metin / Tutanak Önizleme Alanı ]   │ │ [ ] Yerel LLM  [ ] NLI [ ] Çapraz  │ │
│ └───────────────────────────────────────┘ │ [ ANALİZ ET ]    [ HTML RAPOR AL ] │ │
│                                           └────────────────────────────────────┘ │
├──────────────────────────────────────────────────────────────────────────────────┤
│ 3 SINIFLI ÖZET: [■ Güçlü Çelişki: 2] [■ İnceleme Gerekli: 2] [■ Tutarlı: 5]      │
│ FİLTRE: [Tümü] [Delil↔İfade] [Tanık↔Şüpheli] [Çapraz] [Kendi-İçi] [YENİ]         │
├───────────────────────────────────────┬──────────────────────────────────────────┤
│ NUMARALI KAYNAK METİN (Tıkla→Vurgula) │ BULGU KARTLARI & SEKMELER                │
│ [1] Kamera: ... [ADRES-1] [■ Çelişki] │ [Çelişkiler][Çizelge][Boşluk][Fark][Risk]│
│ [2] PTS: ... [PLAKA-1]    [■ İncele]  │ ┌──────────────────────────────────────┐ │
│ [5] Tanık: ... [duyum]    [■ İncele]  │ │ [YÜKSEK] Delil↔İfade   [YENİ]        │ │
│ [7] Şüpheli: 20:00-23:00  [■ Çelişki] │ │ Satır #1 ↔ Satır #7 (Tıkla & Git)    │ │
│                                       │ │ Gerekçe: Alibi/yer-zaman çelişkisi   │ │
│ [OCR & Belirsiz Zamir Uyarı Paneli]   │ │ Takip Sorusu: ...                    │ │
│                                       │ │ [Önemli][İncelendi][Değil] Not:[___] │ │
│                                       │ └──────────────────────────────────────┘ │
└───────────────────────────────────────┴──────────────────────────────────────────┘
```

##### D.1. v2.3 – v2.4.1 Arasında Eklenen Gelişmiş Ayrıştırma, Semantik Kural ve UX Katmanları

Zorlayıcı saha benzeri deneme metinlerinin canlı çalıştırılması ve kullanıcı deneyimi testleri sonucunda uygulamaya aşağıdaki 6 yeni mühendislik katmanı eklenmiş ve tüm birim testleriyle (`436/436 OK`) doğrulanmıştır:

**1. Köşeli Parantezli Bölüm Başlıkları ve UYAP Çok Aşamalı İfade Ayrıştırma (`on_isleme.py` — `a2ea569` + `v2.4`):**
- `[DELİL - ...]`, `[TANIK - ...]`, `[ŞÜPHELİ - ...]`, `[MÜŞTEKİ - ...]`, `[TESPİT TUTANAĞI - ...]` ve çok parçalı başlıklar (`[ŞÜPHELİ - MURAT ŞAHİN - CUMHURİYET SAVCILIĞI EK İFADE TUTANAĞI]`, `[... - SULH CEZA HÂKİMLİĞİ SORGUSU]`) rol + kişi adı + tarih bilgisine doğru ayrıştırılır.
- `Tarih: 18.10.2026 Saat: 14:20` biçimli üst bilgi satırlarının yanlışlıkla konuşmacı etiketi sanılması engellendi; `EK İFADE TUTANAĞI` başlıkları, OCR/saat kolonlu satırlar (`20:0O'de`, `saat 10.00:`) ve kapanmamış `(` içeren `TCKN:` satırları güvenle ayrıştırılır.

**2. Çekirdek Kural Hassasiyeti ve Üst Kavram Eşleştirme (`celiski.py` — `bcec944`, `a2ea569`):**
- *Saat Dakika Koruması:* `22:15'te şahıs` gibi ifadelerde `:15` dakika parçasının kişi sayısı (`15 kişi`) olarak çıkarılması engellendi.
- *Refakat vs. Eşya/Silah Ayrımı:* `yanımda ... vardı` refakat kuralı eşya/silah taşıma cümlelerini (`yalnızca ... çakı`) hariç tutacak biçimde sıkılaştırıldı.
- *Silah Üst Kavram Eşleşmesi:* `celiskileri_bul` içinde `silah:kesici alet` ↔ `silah:çakı/bıçak` üst kavram karşılaştırması erişilebilir hâle getirildi.

**3. Delil ↔ İfade Finansal Transfer, Ödeme ve Telefon Görüşmesi Tespiti (`capraz_analiz.py` — `a2ea569`):**
- `_ek_delil_ifade_bul` fonksiyonu; delil kayıtlarındaki `transfer/havale/EFT/ödeme yapıldı` beyanlarıyla ifadelerdeki inkârları, farklı ödeme tutarı/para birimi (`TL/Dolar/Euro/Sterlin`) çelişkilerini ve `telefon/sesli görüşme / arama kaydı` ↔ `hiç görüşmedim/aramadım` zıtlıklarını zaman çakışması kontrolüyle birlikte yakalar.
- Ek-fiilli delil konumu (`marketteydi` vb.) `6a9724c` ile `delil_celiskileri_bul` kapsamına alındı.

**4. Yüksek Kesinlikli Genel Soruşturma Semantik Desenleri (`capraz_analiz.py` — `v2.4`, çalışma ağacı):**

| Kategori / `tur` | Yakalanan Zıtlık Örüntüsü | Uygulandığı Akış |
|---|---|---|
| **Alkol / Promil** (`delil_ifade_durum`) | `alkol almadım / içki içmedim` ↔ `1,42 promil / kanında alkol tespit` | Delil ↔ İfade |
| **Kapı / Kilit Durumu** (`delil_ifade_durum`) | `içeriden kilitliydi / kilit sağlamdı` ↔ `kilit göbeği kırık / zorlanarak açık` | Delil ↔ İfade |
| **Fiziksel Temas / Darp** (`delil_ifade_eylem`, `eylem`) | `el kaldırmadım / vurmadım / temas olmadı` ↔ `ekimoz/travma/morluk` veya `ittim/vurdum` | Delil ↔ İfade & Kendi-İçi |
| **Sürücü Rolü** (`delil_ifade_rol`, `tanik_supheli_rol`) | `direksiyonda değildim / arka koltukta` ↔ `sürücü koltuğunda / aracı kullanıyordu` | Delil ↔ İfade & Tanık ↔ Şüpheli |
| **Konum / Alibi** (`delil_ifade_alibi`, `tanik_supheli_alibi`) | `evde uyuyordum / dışarı çıkmadım` ↔ `akaryakıt/market/kafe/banka` (**±30 dk** pencere) | Delil ↔ İfade & Tanık ↔ Şüpheli |
| **Dijital İz / IMEI** (`delil_ifade_dijital`) | `mesaj atmadım / telefonumu kaybettim` ↔ `WhatsApp / panel onayı / kendi IMEI` (saat sıralı) | Delil ↔ İfade |
| **Kripto / Hesap** (`delil_ifade_varlik`) | `kripto cüzdanım hiç olmadı` ↔ `aktif kripto borsası hesabı mevcut` | Delil ↔ İfade |
| **Tanıma Kayması** (`tanima_kaymasi`) | `hayatımda ilk kez gördüm / tanımıyorum` ↔ `simaen tanırım / ticari ilişkimiz var` | Kendi-İçi (çoklu ifade) |
| **Eve/İş Yerine Girme** (`yer`) | `evine/ofisine hiç gitmedim/girmedim` ↔ `evine/daireye girip/girdim` | Kendi-İçi (çoklu ifade) |
| **Nesneye Dokunma** (`eylem`) | `zarf/cüzdan/kasa/paket/çanta/telefon` → `dokunmadım/almadım` ↔ `aldım/açtım` | Kendi-İçi (çoklu ifade) |

*Yanlış Alarm Önleme Kalkanları (`v2.4`):* (a) `_farkli_acik_tarih_mi`: İki cümlede açık tarih varsa ve günler farklıysa (`14.11.2026` vs `15.11.2026`) kendi-içi ve çapraz alarm bastırılır; (b) `_analiz_temiz_metin` (`_ALINTI_RE`): Tırnak içindeki aktarılan sözler karşılaştırmadan önce temizlenir; (c) `_HIPOTETIK_RE`: *"Eğer olay yerinde olsaydım..."* gibi varsayımsal cümleler analiz dışı bırakılır.

**5. Örtük Anlamsal / Dünya Bilgisi Çelişkileri (`capraz_analiz.py` — `v2.4.1`, çalışma ağacı):**
- *Fiziksel Engel / Uzuv Kısıtı (`fiziksel_imkansizlik`):* `sağ kolum alçıda / oynatamıyorum` ↔ `sağ elimle imzaladım` çelişkisini yakalar; **sağ/sol taraf kontrolü** sayesinde `sağ kol alçıda` + `sol elimle imzaladım` yanlış alarm üretmez.
- *Kapalı Kap Ön-Koşulu (`onkosul_ihlali`):* `zarf/kutu/paket/çanta/klasör/kasa/dosya/mektup` açılmadığı/bakılmadığı söylendiği hâlde içindeki ayrıntı (`mürekkep`, `mavi`, `imza`, `not`) tarif edilirse işaretlenir.
- *Yabancı Dil Bilgisi (`dil_bilgisi_celiskisi`):* Belirli bir dili (12 dil) bilmediğini/okuyamadığını söyleyip aynı dildeki içeriği okuyup değerlendirme; **`çeviri uygulaması / tercüman / Google Translate`** istisnası tanımlıdır.
- *Hava / Zemin Ortamı (`tanik_supheli_ortam`):* Aynı tarih ve olay anında `sağanak yağmur / sırılsıklam` ↔ `hava açık / yerler kupkuru` zıtlığını yakalar.

**6. Kurumsal Masaüstü Deneyimi ve Yerel LLM Yaşam Döngüsü (`arayuz.py`, `kur.ps1`, `kaldir.ps1`, `Kur.bat`, `web/index.html`):**
- *Tek-Örnek Kontrolü & Windows Kurulumu (`7f5c890`):* Uygulama açıkken kısayola ikinci kez tıklanınca yeni port açmak yerine mevcut arayüzü açar; lacivert-altın terazi ikonu (`web/uygulama.ico`/`.png`), Masaüstü/Başlat Menüsü kısayolları ve **Windows Ayarlar → Uygulamalar** altında kaldırma kaydı (`kaldir.ps1`) eklendi.
- *Tek Tıkla Yerel Ollama Başlatma (`v2.4`, çalışma ağacı):* `GET /api/yerel_llm` yanıtına `ollama_kurulu` alanı ve yeni **`POST /api/yerel_llm_baslat`** uç noktası eklendi (`subprocess.Popen([ollama_yol, "serve"], CREATE_NO_WINDOW)` + 4,8 sn sağlık yoklaması). Arayüz açılışında `yerelLlmOtomatikBagla()` aktif sunucuyu otomatik bağlar; Ollama kurulu ama kapalıysa **`Yerel Modeli Başlat`** düğmesini gösterir.

##### D.2. v2.4.1 – v2.4.2 Güvenlik Sertleştirmesi, O(N) Optimizasyon, Bilgi Tabanı ve Risk Genişletmesi

Nihai **`v2.4.2` (`0975593`)** sürümüne kadar tamamlanan ve proje güvenliğini, hızını ve kapsama alanını üst düzeye taşıyan son 4 mühendislik katmanı:

**1. Web/API ve Dosya Ayrıştırma Güvenlik Sertleştirmesi (`887c19a`, `v2.4.1`):**
- *CSRF Koruması (`arayuz.py` + `web/index.html`):* Sunucu açılışında `secrets.token_urlsafe(32)` ile oturuma özel `CSRF_TOKEN` üretilir; HTML `<meta name="csrf-token">` etiketine enjekte edilir ve tüm `POST` uç noktalarında (`/api/dosya_oku`, `/api/analiz`, `/api/rapor`, `/api/yerel_llm_baslat`) `X-CSRF-Token` başlığı `hmac.compare_digest` ile sabit-zamanlı doğrulanır. Eksik veya geçersiz anahtar → HTTP `403`.
- *DNS Rebinding ve Cross-Origin Engeli (`arayuz.py`):* `_host_yerel_mi()` ve `_origin_yerel_mi()` yalnızca `127.0.0.1`, `localhost`, `::1` loopback adreslerini ve aynı portu kabul eder; harici `Host`/`Origin` → HTTP `403`.
- *HTTP Güvenlik Başlıkları (`arayuz.py`):* Her yanıta `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-origin`, sıkı `Content-Security-Policy` (`default-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`) ve varsayılan `Cache-Control: no-store` eklenir.
- *İstek ve Arşiv Bomba Sınırları (`arayuz.py` + `on_isleme.py`):* Maksimum HTTP POST gövdesi `60 MB` → **`25 MB`** (base64 ile ~18 MB dosya) olarak sıkılaştırıldı. `.docx` / UYAP `.udf` XML açma işlemi `_zip_guvenli_oku()` ile **`20 MB`** (`_AZAMI_ZIP_XML_BAYT`), PDF akış açma işlemi `_pdf_guvenli_ac()` ile tek akışta **`10 MB`** (`_AZAMI_PDF_AKIS_BAYT`) ve toplamda **`40 MB`** (`_AZAMI_PDF_TOPLAM_BAYT`) sınırına bağlandı.
- *Loopback URL Doğrulaması (`anlamsal.py`):* `_yerel_adres_dogrula()` yalnız `http://` ve `https://` şemalarını kabul edecek, kullanıcı bilgisi (`user:pass@`) içeren URL'leri reddedecek ve port aralığını (`1..65535`) denetleyecek şekilde sıkılaştırıldı.
- *Kurulumda Otomatik SHA-256 Doğrulaması (`kur.ps1`):* `Kur.bat` / `kur.ps1` kurulum öncesinde `.sha256` özetini `Get-FileHash -Algorithm SHA256` ile doğrular; uyuşmazlıkta veya eksik dosyada kurulumu güvenlik gerekçesiyle durdurur (`-AtlaSha256` acil geçersiz kılma bayrağı mevcuttur).

**2. `capraz_analiz.py` `O(N)` Ön Çıkarım Optimizasyonu (`ea52db7`, `v2.4.2`):**
- `_genel_sorusturma_ekle()` içindeki `O(N²)` çift karşılaştırma döngüsünde her iterasyonda tekrar çalıştırılan regex aramaları (`tanıma`, `eve girme`, `temas`, `zarf/araç kökü`, `uzuv kısıtı`, `kap/içerik`, `yabancı dil`) döngü dışına **`O(N)` tek geçişli `ozellikler` listesi** olarak taşındı ve aktif bayrak taşımayan satırlar `O(1)` atlandı.
- **Sonuç:** 500 satırlık çok rollü dosya analiz süresi **`22,79 sn` (başlangıç) → `2,79 sn` (`v2.2`) → `0,92 sn` (`v2.4.2`)** düzeyine indirilerek başlangıca göre yaklaşık **`24,8×` hızlanma** sağlandı.

**3. Sembolik Bilgi Tabanı Genişletmesi (`bilgi_tabani.json`, `ea52db7` + `0f9870b`):**
- **27 durum → 33 durum**, **25 ön koşul → 31 ön koşul** (+6 yeni çift: `mikrofon_acik`, `yakit_bitti`, `gecikti`, `yagmur`, `tuz`, `pasaport_gecerli`).
- Mevcut kurallara iyelikli kesinti varyantları (*"elektriğimiz kesik"*, *"internetimiz yok"*, *"suyumuz kesik"*), `"üzerimde hiç nakit"`, `"lastiği patlak"`, `"gözlüğüm evde kaldı"`, `"hayatımda hiç kredi kartı kullanmadım"`, `"tost makinesi / kettle / kahve makinesi / su ısıtıcısı"` eklendi.

**4. Risk Motoru Genişletmesi ve 3 Yeni Yanlış Alarm Kalkanı (`risk.py`, `ea52db7` + `0f9870b`):**
- *Yeni dolandırıcılık kalıpları:* `gizli\w*` (*"gizli tutanak"*), `"arka yüz numara/rakam/kod"`, `"teminat yatır/öde/gönder"`, `"telefonu kapatırsanız polis/savcı/gözaltı"`, `"onaylamazsanız işlem/çekil"`.
- *Yeni yanlış alarm kalkanları:* `yazilim_masum` (yazılım/Python/GitHub proje bağlamı), `parola_onerisi` (güvenli parola oluşturma tavsiyesi) ve `kurumsal_uyari` (*"kurum/banka/devlet/polis istemez"*).

##### G. Yerel REST API & HTTP Hata Kodu Kataloğu (`arayuz.py`) ve Paketleme (`sorusturma_celiski.spec`)

| Yöntem | Uç Nokta | Başarılı Yanıt (`200` / `204`) | Hata Kodları ve Koşulları |
|---|---|---|---|
| `GET` | `/`, `/index.html`, `/favicon.ico` | `200 OK` (`text/html; charset=utf-8` / `.ico`) | `403`: Geçersiz `Host`/`Origin` |
| `GET` | `/api/saglik` | `200 OK` → `{"durum":"ok","surum":"2.4.2","berturk_mevcut":bool,"bilge_mevcut":bool}` | `403`: Geçersiz `Host`/`Origin` |
| `GET` | `/api/yerel_llm?url=...` | `200 OK` → yerel model listesi JSON + `ollama_kurulu: bool` | `403`: Geçersiz `Host`/`Origin`; loopback dışı URL → reddedilir |
| `POST` | `/api/yerel_llm_baslat` | `200 OK` → Ollama arka planda başlatılır (`CREATE_NO_WINDOW`), hazır olunca model JSON döner | `403`: CSRF/Host/Origin; `400`: Ollama kurulu değil; `500`: başlatma hatası |
| `POST` | `/api/dosya_oku` | `200 OK` → `{"metin": "...", "uyari"?: "..."}` | `400`: > 60 MB, 0 bayt, eski `.doc`, desteklenmeyen uzantı, geçersiz JSON |
| `POST` | `/api/analiz` | `200 OK` → tam analiz boru hattı JSON | `400`: > 60 MB, geçersiz/negatif `Content-Length`, geçersiz JSON, `notlar` dict değil, sayısal olmayan veya `[0,1]` dışı `nli_esik`/`nli_min_yon` |
| `POST` | `/api/rapor` | `200 OK` (`Content-Disposition: attachment`) | `400`: geçersiz JSON/parametre; bilinmeyen yol → `404 Bulunamadi` |

**PyInstaller Paketleme (`sorusturma_celiski.spec` & `paketle_exe.bat`):** Giriş noktası `arayuz.py` (`console=True`, `upx=False`, ikon: `web/uygulama.ico`); gömülü kaynaklar `web/index.html`, `web/uygulama.ico`, `web/uygulama.png`, `bilgi_tabani.json`, `ornek_ifade.txt` (`kaynak_klasoru()` ile `sys._MEIPASS` uyumlu); ağır paketler (`torch`, `transformers`, `sentencepiece`, `numpy`, `scipy`, `pandas`, `matplotlib`, `tkinter`, `PIL`, `pytest`, `unittest`) hariç tutularak **`8.683.078` bayt (`8,68 MB`)** tek dosya `dist\SorusturmaCeliskiTespiti.exe` ve SHA-256 **`0a13f20283aa44e49138c47a39b4bb68d7c03a3290c467977ba49b69b8d48e34`** (derleme: `21.12.2026 19:41`) üretilir. Kapalı ağ dağıtım ve pilot kurulum adımları `KURUMSAL_DAGITIM.md`, `Kur.bat`, `kur.ps1`, `kaldir.ps1` ve `PILOT_KONTROL_LISTESI.md` dosyalarında tanımlıdır.

##### H. Tam JSON Veri Sözleşmesi (`/api/analiz` Yanıtı ve Vaka `.json` Şeması)

Web arayüzü (`web/index.html`), CLI (`--json`) ve HTML raporlayıcı (`rapor_html.py`) aynı merkezî JSON sözleşmesini tüketir. Bu yapı geriye dönük uyumlu tutulur:

```json
{
  "surum": "2.1",
  "tarih": "2026-12-20 22:58",
  "cumle_sayisi": 14,
  "cumleler": [
    {"sira": 1, "konusmaci": "Kamera Kaydı", "rol": "delil", "cumle": "Dün saat 22:15'te [ADRES_1] ...", "ifade_tarihi": "2026-12-19"}
  ],
  "maske_sayac": {"IBAN": 1, "PLAKA": 1, "ADRES": 1, "KİŞİ": 2},
  "sinif_ozeti": {"celiski": 3, "belirsiz": 2, "tutarli_cumle": 9},
  "delil_ifade": [
    {
      "kart_id": "a1b2c3d4e5f6",
      "konusmaci": "Kamera Kaydı ↔ Şüpheli Ahmet",
      "tur": "delil_alibi",
      "guc": "yüksek",
      "karar_sinifi": "celiski",
      "karar_etiketi": "Güçlü Çelişki",
      "yeni_mi": false,
      "ifade_a": {"sira": 1, "cumle": "..."},
      "ifade_b": {"sira": 9, "cumle": "..."},
      "gerekce": "delil-alibi çelişkisi (saat aralığı içinde): ...",
      "takip_sorulari": ["Belirtilen zaman aralığında bulunduğunuz yeri doğrulayabilecek kamera kaydı..."]
    }
  ],
  "tanik_supheli": [],
  "capraz": [],
  "kendi_ici": [],
  "zaman_cizelgesi": [{"sira": 3, "konusmaci": "Baz Kaydı", "zaman_metni": "22:16", "cumle": "..."}],
  "zaman_bosluklari": [],
  "ifade_farklari": [],
  "varlik_ozeti": {"kisiler": [], "plakalar": [], "mekanlar": []},
  "ocr_duzeltmeleri": [],
  "belirsiz_zamirler": [],
  "riskler": [],
  "berturk": null,
  "bilge": null,
  "uyarilar": [],
  "atlanan": []
}
```

##### I. 20 Örtük Anlamsal Kural (`anlam_kurallari.py`) ve Sembolik Bilgi Tabanı (`bilgi_tabani.json`) Kataloğu

Sözlüksüz morfoloji ve doğrudan olumlu/olumsuz eşleşmenin ötesinde, Türkçede farklı sözcüklerle kurulan örtük çelişkiler `anlam_kurallari.py` içindeki **20 yüksek kesinlikli genel kural** ve `bilgi_tabani.json` içindeki **33 durum / 31 ön koşul / 2 sayısal koşul** ile yakalanır:

| No | Kural Grubu (`anlam_kurallari.py`) | Örnek Çelişen Çift | Yanlış Alarm Koruması |
|---:|---|---|---|
| 1 | **Erken Çıkış ↔ Sonuna Kadar Kalma** | *"İşten erken çıktım."* ↔ *"Mesai bitene kadar işteydim."* | Mekân grubu uyumu (iş vs okul ayrı tutulur) |
| 2 | **Sürücü / Direksiyon Çakışması** | *"Arabayı ben kullanıyordum."* ↔ *"Direksiyonda Ali vardı."* | Farklı zaman dilimleri elenir |
| 3 | **Kurum Aidiyeti / Kimlik Çelişkisi** | *"Bankadan arıyorum."* ↔ *"Bankayla hiçbir ilgim yok."* | Kurum kökü eşleşmesi + eski zaman koruması |
| 4 | **Aciliyet Zıtlığı** | *"Hemen acil işlem yapmanız lazım."* ↔ *"Hiç acelesi yok."* | Masum acil tamlamaları hariç |
| 5 | **Güvenlik–Aksiyon Çelişkisi** | *"Paranız tamamen güvende."* ↔ *"Hemen başka hesaba aktarın."* | Yalnız konuşmacı içi tutarlılık |
| 6 | **Bilgi/Şifre/Kod İstememe ↔ Talep** | *"Bankamız şifre istemez."* ↔ *"SMS kodunuzu hemen söyleyin."* | Alan eşleşmesi (`şifre`, `kod`, `kart`) |
| 7 | **Mesaj İnkârı ↔ Dijital Gönderim** | *"Hiç mesaj atmadım."* ↔ *"WhatsApp üzerinden yazdım."* | `_mesaj_alici_uyumlu` (Ali'ye vs Veli'ye ayrımı) |
| 8 | **Ödeme Yöntemi (Nakit ↔ Banka/Kart)** | *"Elden nakit ödedim."* ↔ *"Banka havalesiyle gönderdim."* | `_odeme_kalemi` uyumu (kira vs elektrik ayrı) |
| 9 | **Belge İmza Çelişkisi** | *"Sözleşmeyi imzalamadım."* ↔ *"Sözleşmede benim imzam var."* | `_belge_turu_norm` (farklı belge türleri ayrı) |
| 10 | **Kurum Üyeliği Çelişkisi** | *"Hiçbir derneğe üye değilim."* ↔ *"... derneğinin üyesiyim."* | Eski zaman/geçmiş üyelik koruması |
| 11 | **Edilgen Finansal Çıkış** | *"Hesabımdan para çıkışı olmadı."* ↔ *"Hesabımdan 80 bin TL aktarıldı."* | Kaynak (`hesap≠kart`) + iyelik (`hesabım≠hesabınız`) |
| 12 | **Yabancı Dil Yetkinliği** | *"İngilizce tek kelime bilmem."* ↔ *"İngilizce pazarlık yaptım."* | 14 dil adı birebir eşleşme |
| 13 | **Müzik Aleti Yetkinliği** | *"Gitar çalmayı bilmem."* ↔ *"Dün akşam gitar çaldım."* | 14 enstrüman birebir eşleşme |
| 14 | **Ücretsiz ↔ Zorunlu Ücret** | *"İşlem tamamen ücretsizdir."* ↔ *"Masraf ödemeniz gerekiyor."* | Doğrudan zorunluluk fiili şartı |
| 15 | **Tamamen Yalnızlık ↔ Birliktelik (v2.3 Genişletildi)** | *"Tamamen yalnızdım / evde kimse yoktu."* ↔ *"Benimle sohbet etti / kuzenimle yemek yedik / arkadaşlarım yemeğe geldi."* | Aynı zaman dilimi kontrolü; akrabalar ve misafir kalıpları dâhil |
| 16 | **Mekândan Ayrılma ↔ Hâlâ İçeride** | *"Sabah sekizde evden çıktım."* ↔ *"Sabah sekizde hâlâ evdeydim, kapının önüne adım atmamıştım."* | `_saat_sozcukleri_cakisir_mi` (`sekizde` vs `dokuzda` 0 alarm) |
| 17 | **Kaçırdım ↔ Yetiştim (v2.3)** | *"Son anda otobüsü kaçırdım."* ↔ *"Otobüsle / otobüse son anda yetiştim."* | Aynı araç/etkinlik kökü eşleşmesi (`otobüs`, `uçak`, `tren`, `vapur`, `toplantı`, `ders`, `sınav`) |
| 18 | **Hiç Yemedim ↔ Yedim / Karnımı Doyurdum (v2.3)** | *"Ağzıma tek lokma koymadım / öğünü atladım."* ↔ *"Karnımı doyurdum / bir tabak yemek yedim."* | Aynı konuşmacı ve zaman dilimi uyumu |
| 19 | **Sefer İptal Edildi ↔ Araca Bindim (v2.3)** | *"Vapur seferi iptal edildi."* ↔ *"Vapura bindim / binip geçtim."* | Aynı ulaşım aracı kökü (`vapur`, `uçak`, `tren`, `otobüs`, `feribot`, `metro`) |
| 20 | **Mesaj Okudum ↔ Açılmamış/Okunmamış Duruyor (v2.3)** | *"Mesajı okuyup cevap verdim."* ↔ *"Mesaj hâlâ açılmamış/okunmamış bekliyor."* | Aynı konuşmacı ve zaman dilimi kontrolü |

**Sembolik Bilgi Tabanı (`bilgi_tabani.json` — 27 Durum / 25 Ön Koşul / 2 Sayısal Koşul Özeti):** Hava/kar (`kar: false` ↔ `kayak`), elektrik kesintisi (`elektrik: false` ↔ `televizyon/fırın`; *"fırından ekmek aldım"* `eylem_haric` ile korunur), su/internet kesintisi, kapalı telefon/tablet/bilgisayar (`telefon_acik: false` — v2.3'te *"telefonum hiç yok"*, *"hiç telefonum yok"*, *"telefon kullanmıyorum"*, *"telefonum kapalıydı"* eklendi ↔ `arama/mesaj/konum`), parasızlık (`para: false` ↔ `satın al/nakit öde`), yürüyememe/kırık kol/yüzme bilmeme, karanlık/görmeme (`gorus_net: false` ↔ `yüzünü/plakasını net gör`), ehliyetsizlik/tamirde araç (`arac_kullanilabilir: false` ↔ `kendi arabamla git`), derin uyku (`uyanik: false` ↔ `dışarı çık/yakıt al`), bozuk kamera, temas etmeme (`temas: false` ↔ `parmak izi/DNA`), kumar/alkol inkârı, açılmamış kap/zarf/kasa (`kap_acik: false` ↔ `içinden al/say`), yurt dışına çıkmama, banka hesabı olmama, **kart kullanımı ön koşulu** (`kart_kullanimi: false` ↔ `kredi kartımla/kartla ödeme`) ve v2.3'te eklenen **`kardes_var`** (`kardeşim yok / hiç kardeşim yok / tek çocuğum` ↔ `kardeşimle / abimle / ağabeyimle / ablamla`) ile **`evli`** (`bekarım / bekârım / hiç evlenmedim / evli değilim` ↔ `eşimle / karımla / kocamla / eşimi / karımı / kocamı`).

##### J. 15 Deterministik Yanlış Alarm Kalkanı Kataloğu (%0 Yanlış Alarm Mimarisi)

Sistemin tüm `v1`–`v8`, `pilot_v12` ve `risk v1`–`v6` setlerinde **%100,0 kesinlik (0 yanlış alarm)** koruyabilmesinin temel nedeni, yapay zekâya veya gevşek regex'lere körü körüne güvenmek yerine aşağıdaki deterministik kalkanları katmanlı biçimde uygulamasıdır:

| No | Kalkan Adı / Modül | Koruduğu Masum Örnek (False Positive Önleme) |
|---:|---|---|
| 1 | **Gerçekleşmemiş Yaklaşma** (`celiski.py`) | *"Otobüsü kaçırmadım."* ↔ *"Az kalsın otobüsü kaçırıyordum."* (`az kalsın / az daha / ramak kala`) |
| 2 | **1. Kişi Geçmiş Hesap Akışı** (`risk.py`) | *"Hesabıma [IBAN] IBAN numarasından para gelmedi."* (`kendi_hesap_gecmis`, 0 risk puanı) |
| 3 | **Koruyucu Uyarı & Kendi Eylemi** (`risk.py`) | *"Bankanız asla şifre istemez."* (1 puan uyarı) / *"Kirayı EFT ile gönderdim."* (0 puan) |
| 4 | **Masum Acil / Sürpriz / Çözülmüş IT** (`risk.py`) | *"Acil servise gittik."*, *"Sürpriz bozulmasın."*, *"Şirket BT ekibi AnyDesk ile çözdü."* |
| 5 | **Ödeme Bağlamı Ayrımı** (`odeme.py`) | *"Kira 10.000 TL"* ↔ *"Elektrik 1.500 TL"* / *"İlk taksit 5.000 TL"* ↔ *"Toplam 15.000 TL"* |
| 6 | **Hesap ≠ Kart & Farklı Belge** (`anlamsal.py`, `anlam_kurallari.py`) | *"Hesabımda para yok"* ↔ *"Kredi kartıyla aldım"* / *"Sözleşmeyi imzalamadım"* ↔ *"Faturada imzam var"* |
| 7 | **Ters Yönlü Borç & Satma ≠ Kiralama** (`anlamsal.py`) | *"Ali'ye borç verdim"* ↔ *"Ali'den borç almadım"* / *"Evi satmadım"* ↔ *"Evi kiraya verdim"* |
| 8 | **Kapatmama ≠ Sessiz/Uyku Modu** (`anlamsal.py`) | *"Telefonumu kapatmadım"* ↔ *"Telefonu sessize aldım"* |
| 9 | **Ettirgen ≠ Etken Ayrımı** (`morfoloji.py`) | *"Ben yapmadım"* ↔ *"Ustaya yaptırdım"* (`ettirgen_etken_farkli_mi`) |
| 10 | **Koşul / Varsayım & Alıntı Kalkanı** (`celiski.py`) | *"Ali 'geldim' dedi."* / *"Orada olsaydım görürdüm."* (iddia çıkarılmaz) |
| 11 | **Saat Kesişimi Koruması** (`anlam_kurallari.py`) | *"Sabah sekizde hâlâ evdeydim."* ↔ *"Sabah dokuzda evden çıktım."* |
| 12 | **Belirsiz Tekil Zamir Koruması** (`sorusturma_ek.py`) | *"Ali ve Veli geldi. O gitti."* (zorla bağlanmaz, şeffaf uyarı üretir) |
| 13 | **Yönlü Zaman Kapsama** (`zaman.py`) | *"Dün gördüm"* ↔ *"Dün akşam görmedim"* (dar olumsuz geniş olumluyu çürütmez) |
| 14 | **Fırın / Eylem Hariç Tutma** (`bilgi_tabani.json`) | *"Elektrik kesikti."* ↔ *"Fırından sıcak ekmek aldım."* (`eylem_haric`) |
| 15 | **NLI Simetrik Çift Yön & Loopback** (`nli_katmani.py`, `anlamsal.py`) | Tek yönlü yüksek NLI skoru elenir (`min(p_ab, p_ba) >= 0,40`); dış ağ URL'si reddedilir |

##### K. Performans Profilleme (`cProfile`) ve Önbellekleme Optimizasyon Raporu (500 Satır)

v2.2 fizibilite denetiminde 500 satırlık çok rollü tutanak (`test_buyuk_tutanak_performans_butcesi`) üzerinde yapılan `cProfile` analizinde darboğazlar tek tek ölçülmüş ve **sıfır doğruluk kaybıyla ~8,2x hızlanma** elde edilmiştir:

| Optimizasyon Katmanı | Modül & Fonksiyon | Öncesi (500 Satır Darboğaz) | Uygulanan Teknik | Sonrası Etki |
|---|---|---|---|---|
| **1. Alt-Dize Ön Filtresi** | `mantik.py` (`_metin_bul`) | 648.287 regex `.search()` çağrısı (~7,66 sn) | Ünsüz yumuşama uyumlu `on_ek not in metin` C-seviyesi ön eleme | %99+ gereksiz regex çağrısı elendi |
| **2. İddia & Normalizasyon** | `celiski.py` (`iddialari_cikar`, `_tutanak_norm`) | Aynı 500 satır 4 alt motorda 2.000 kez tekrarlandı (~30,9 sn) | Kopya döndüren `@lru_cache(2048/4096)` | 2.000 → 500 çağrı (4x düşüş) |
| **3. Morfoloji & Gövde** | `morfoloji.py` (`cozumle`), `celiski.py` (`govde`, `_eylem_kok_listesi`) | 86.280 + 71.846 + 77.797 tekrarlı çözümleme (~14,4 sn) | `@lru_cache(maxsize=8192)` (üst sınır korumalı) | Tekil kelime başına 1 çözümleme |
| **4. Zaman & Tokenizasyon** | `zaman.py` (`zaman_bul`, `zaman_kelimelerden`), `on_isleme.py` (`kelimeler_ekli`) | 219.698 `_kok` çağrısı + `set(SAAT_SOZ)` geçici kopyası | `@lru_cache(maxsize=4096)` + sabit `SAAT_SOZ` kullanımı | Tekrarlı zaman taraması sıfırlandı |
| **TOPLAM (500 Satır)** | `boru_hatti.analiz_et` | **22,79 sn** (profil yüküyle 52 sn) | 4 katmanlı deterministik önbellek + ön filtre | **2,79 sn (~8,2x hızlanma; 422/422 OK)** |

#### 3.1.1.4. TEST VE UYGUNLUK KONTROLLERİ

##### A. Tam Test Paketi Envanteri (20 Dosya — 436/436 Test OK)

| Test Dosyası | Satır | Doğruladığı Kapsam |
|---|---:|---|
| `testler_v2.py` | 1.579 | v2 çekirdek, 8 kategorili maskeleme, morfoloji, anlam kuralları, mantık |
| `testler_anlamsal.py` | 694 | `YEREL_HOSTLAR` loopback güvenlik kilidi, örtüşmeli parçalama, 10+ yanlış alarm kalkanı |
| `testler_ileri_ozellikler.py` | 551 | Multi-hop 3+ cümle zincir, OCR/mojibake onarımı, çoklu zamir, metin PDF okuma |
| `testler_nli.py` | 283 | `mDeBERTa-v3` simetrik puanlama, ters-indeks aday seçici, çapraz NLI eşikleri |
| `testler_arayuz.py` | 282 | Yerel REST API uç noktaları, 60 MB/JSON doğrulama, HTML rapor, otomatik boş port |
| `testler_sorusturma.py` | 261 | Delil↔İfade, Tanık↔Şüpheli, suç ortağı/çapraz analiz, zaman çizelgesi |
| `testler_kabul.py` | 240 | Belge 7. bölüm kabul gereksinimleri ve çekirdek regresyon |
| `testler_berturk.py` | 175 | Çevrimdışı BERTurk, BİLGE 1B konu benzerliği, `odeme.py` bağlam ve tutar farkı testleri |
| `testler_v13.py` | 158 | Vaka `.json`, `YENİ` farkı, takip sorusu, zaman boşluğu, ön↔ek ifade farkı |
| `testler_polis_senaryo.py` | 152 | Çok rollü gerçekçi kolluk soruşturma senaryoları |
| `testler_saf_python.py` | 144 | Çekirdeğin sıfır harici bağımlılıkla çalıştığının doğrulaması |
| `testler_fizibilite.py` | 136 | UYAP `SORULDU/CEVABEN`, `capraz_analiz` uyumu, `_MEIPASS`, 500 satır < 5 sn performans bütçesi |
| `testler_risk.py` | 135 | 5 kategorili risk motoru, koruyucu uyarı, kendi eylemi & otorite taklidi |
| `testler_yeni_kullanici.py` | 326 | Zaman çizelgesi `22:16`, IBAN risk kalkanı, evden çıkma↔hâlâ içeride, kart ön koşulu, CLI uzantı reddi, `az kalsın`, BERTurk snapshot, **+ v2.3:** yorum satırı maskesizleştirme, varlık günlük kelime filtresi & `meydan`/`ikamet`, saat aralığı önceliği, Türkçe `--port` hataları, `telefonum hiç yok`/`kardeş`/`evli`, `22:15'te şahıs` dakika koruması, **+ v2.4/v2.4.1:** çoklu başlık & `Tarih/Saat` satırı ayrıştırma, alkol/kapı/dijital/kripto/alibi, farklı açık tarih & hipotetik yanlış alarm yok, örtük uzuv/zarf/dil/hava çelişkileri ve kontrol cümleleri |
| `testler_v012.py` – `testler_v014.py` | 369 | Evrensel inkâr, yönlü zaman, hafta→gün kapsaması, sözlüksüz morfoloji regresyonu |
| `testler.py`, `testler_ekler.py`, `testler_kit.py` | 275 | Çekirdek cümle/zaman temel testleri ve etiketleme kiti doğrulaması |

##### B. Kurgusal Benchmark Ölçüm Tabloları (`degerlendir.py`, v2.2 — Tüm Setler Kurgusal/Görülmüştür)

| Çelişki Seti | Kural Motoru (Kesinlik / Duyarlılık / F1 / Y.Alarm) | Hibrit Kural + NLI `--ai-nli` (Kesinlik / Duyarlılık / F1 / Y.Alarm) |
|---|---|---|
| `v1` (96 çift, 52 çelişki) | %100,0 / %100,0 / **%100,0** / 0 | — |
| `v2` (91 çift, 57 çelişki) | %100,0 / %64,9 / **%78,7** / 0 | — |
| `v3` (93 çift, 57 çelişki) | %100,0 / %78,9 / **%88,2** / 0 | — |
| `v4` (91 çift, 52 çelişki) | %100,0 / %69,2 / **%81,8** / 0 | — |
| `v5` (92 çift, 51 çelişki) | %100,0 / %82,4 / **%90,3** / 0 | %100,0 / %90,2 / **%94,8** / 0 |
| `v6` (93 çift, 50 çelişki) | %100,0 / %84,0 / **%91,3** / 0 | %100,0 / %90,0 / **%94,7** / 0 |
| `v7` (93 çift, 50 çelişki) | %100,0 / %86,0 / **%92,5** / 0 | %100,0 / %86,0 / **%92,5** / 0 |
| `v8` (93 çift, 50 çelişki) | %100,0 / %92,0 / **%95,8** / 0 | %100,0 / %90,0+ / **%95,8+** / 0 |
| `pilot_v12` (24 çift, 12 çelişki) | %100,0 / %100,0 / **%100,0** / 0 | — |

| Risk Seti (`risk.py`, eşik puan ≥ 2 — ORTA+) | Kesinlik | Duyarlılık | F1 | Yanlış Alarm / Kaçırılan |
|---|---|---|---|---|
| `risk_veri_v1.csv` (53 cümle, 25 riskli) | %100,0 | %92,0 | **%95,8** | 0 / 2 |
| `risk_test_v2.csv` (50 cümle, 25 riskli) | %100,0 | %96,0 | **%98,0** | 0 / 1 |
| `risk_test_v3.csv` – `risk_test_v6.csv` | %100,0 | %100,0 | **%100,0** | 0 / 0 |

##### C. Yeni AI Kıyaslama Setleri, Kör Geçiş ve Hibrit NLI Ölçümü (`v2.4.2` — 22.12.2026)

> **Dürüstlük ve Yöntem Notu:** Aşağıdaki yeni kıyaslama setleri ve 212 çiftlik kör geçiş yapay zekâ tarafından oluşturulmuştur; **bağımsız insan etiketlemesi yerine geçmez**. Gerçek saha doğrulaması için `etiketleme_paketi.zip` üzerinden 2. insan etiketleyiciden gelecek CSV (`kappa.py ≥ 0,60`) esas alınır.

| Yeni AI Seti / Ölçüm Yöntemi | Kapsam | Kesinlik | Duyarlılık | F1 | FP | Ek Not |
|---|---|---|---|---|---|---|
| **`yeni_risk_cumleleri_AI.csv`** (`risk.py`) | 60 cümle (30 riskli) | **%100,0** | **%100,0** | **%100,0** | **0** | `30/30` tam yakalama (`0f9870b` sonrası) |
| **`yeni_celiski_ciftleri_AI.csv`** — Yalnız Kural | 100 çift (50 çelişki) | **%100,0** | %24,0 | **%38,7** | **0** | `12/50` yakalama; sıfır yanlış alarm korundu |
| **`yeni_celiski_ciftleri_AI.csv`** — Hibrit NLI (`mDeBERTa-v3`) | 100 çift (50 çelişki) | **%90,9** | **%60,0** | **%72,3** | **3** | `30/50` (`+18` yeni doğru yakalama, `62,5 sn`, `baglam_yetersiz: 5/15`); 3 FP *farklı cihaz/nesne* kaynaklı |

**212 Çiftlik AI Kör Geçiş (`etiketleme/etiketleme_sayfasi_AI.csv`) Bulguları:**
- 4 sınıfta **`κ = 0,87`** (`%92,5` ham uyum), 3 sınıfta **`κ = 0,89`** (`%93,4`).
- 16 anlaşmazlığın analizi `veri/ETIKETLEME_KILAVUZU.md` ile kaynak veri arasında **3 net kılavuz gerilimi** ortaya çıkarmıştır: *Kural 3 (Aralık)* (`#t70`, `#t73`), *Kural 5 (Tahmin)* (`#t89`) ve *Kural 1 (Geniş inkâr teyidi)* (`#t3`).

---

# 4. GERÇEKLEŞTİRME AŞAMASI

## 4.0. SİSTEM GERÇEKLEŞTİRME

Gerçekleştirme aşamasında tüm **29 çekirdek Python modülü (`13.783` satır)**, **20 test paketi (`5.822` satır, `436/436` test OK)**, yerel web arayüzü (`web/index.html`, **`946` satır**), Windows kurulum/kaldırma betikleri (`Kur.bat`, SHA-256 doğrulamalı `kur.ps1`, `kaldir.ps1`), kurumsal kapalı ağ ve pilot kılavuzları (`KURUMSAL_DAGITIM.md`, `PILOT_KONTROL_LISTESI.md`) ile PyInstaller paketleyicisi `C:\Users\MSİ\Projeler\celiski_projesi` çalışma dizininde tamamlanmış; uzak git deposu (`origin/main`) ve **`v2.4.2` etiketi** **`0975593`** commit'inde yayınlanmıştır. Python kurulu olmayan Windows bilgisayarlarda çalışan **`8.683.078` bayt (`8,68 MB`)** tek dosya `dist\SorusturmaCeliskiTespiti.exe` ve `SHA-256` bütünlük özeti (**`0a13f20283aa44e49138c47a39b4bb68d7c03a3290c467977ba49b69b8d48e34`**) **22 Aralık 2026** itibarıyla derlenmiş ve kurulu masaüstü kısayolu güncellenmiştir.

## 4.1. SONUÇLANDIRMA

### 4.1.1. ESKİ SİSTEMDEN YENİ SİSTEME GEÇİŞ

Kurumsal alışkanlıkların korunması ve değişim direncinin sıfırlanması için **3 Aşamalı Paralel Geçiş (Parallel Run)** stratejisi seçilmiştir. Ani geçiş ("big bang") yerine paralel geçişin seçilme nedeni, adli/kolluk süreçlerinde hata toleransının sıfır olması ve kullanıcı güveninin gerçek dosyalar üzerinde kademeli oluşmasıdır: *(1) 1–2 hafta Gölge Pilot Kullanım* (manuel inceleme sürerken aynı dosyalar SHA-256 doğrulanmış `.exe` ile de taranır) → *(2) 2–3 hafta Bağımsız 2. Etiketleyici & Kalibrasyon* (`etiketleme_paketi.zip` + `kappa.py ≥ 0,60` + kör `v9`) → *(3) Standart Yardımcı Çalışma Tezgâhı* olarak devreye alma (manuel insan son doğrulaması kalıcı korunur).

### 4.1.2. UYGUNLUK TESTLERİ (SİSTEM VE UAT SENARYO TABLOSU)

Sistem testleri **436/436 (%100, )** ve `kabul_denemesi.py` **39/39 (%100)** başarıyla tamamlanmıştır. Kullanıcı Kabul Testi (UAT) için tanımlanan 12 uçtan uca senaryo aşağıda listelenmiştir:

| UAT Kodu | Senaryo | Beklenen Sonuç | Teknik Doğrulama |
|---|---|---|---|
| **UAT-01** | Python kurulu olmayan Windows PC'de `SorusturmaCeliskiTespiti.exe` çift tıklama | Tarayıcı otomatik `127.0.0.1` üzerinde açılır, `/api/saglik` → `200 OK` | Canlı doğrulandı (`:18770`) |
| **UAT-02** | UYAP `.udf` + `.docx` + `.pdf` çoklu sürükle-bırak yükleme | `SORULDU/CEVABEN` cevapları ifade sahibine bağlanır, 0 karakter bozulması | `testler_fizibilite.py` OK |
| **UAT-03** | TCKN, IBAN, plaka, adres ve kişi adı içeren metni analiz etme | Tüm hassas alanlar maskelenir, maske sayaçları ekranda gösterilir | `testler_v2.py` OK |
| **UAT-04** | Kart tıklama, *Önemli* işaretleme, not yazma ve HTML rapor indirme | Kaynak cümle vurgulanır; indirilen HTML'de notlar ve `UYARI_NOTU` yer alır | `testler_arayuz.py` OK |
| **UAT-05** | Vaka `.json` kaydedip ertesi gün ek ifade ekleyerek yeniden analiz etme | Eski notlar korunur, yalnız yeni çelişkiler `YENİ` rozetiyle görünür | `testler_v13.py` OK |
| **UAT-06** | Taranmış görüntü PDF veya eski `.doc` yükleme | Çökme olmaz; açıklayıcı Türkçe yönlendirme uyarısı gösterilir | `testler_ileri_ozellikler.py` OK |
| **UAT-07** | Yerel LLM URL alanına harici internet adresi yazma | `YEREL_HOSTLAR` güvenlik kilidi isteği anında reddeder (0 dış trafik) | `testler_anlamsal.py` OK |
| **UAT-08** | 8765 portu başka uygulama tarafından doluyken başlatma | Sunucu otomatik olarak sonraki boş yerel porta bağlanır | `testler_arayuz.py` OK |
| **UAT-09** | Kapalı ağda `.exe` + `.sha256` doğrulama ve modelsiz PC'de Web UI açma | `Get-FileHash` eşleşir; kurulu olmayan BERTurk/BİLGE kutuları otomatik pasif görünür | Canlı `.exe` + `testler_yeni_kullanici.py` OK |
| **UAT-10** | CLI'da `.json`/`.doc` verme, `22:16` zaman çizelgesi ve `az kalsın`/`IBAN para gelmedi` testi | Geçersiz uzantı Türkçe hata ile reddedilir (`exit 1`), `22:16` doğru yazılır, 0 yanlış alarm | `testler_yeni_kullanici.py` OK |
| **UAT-11** | Yorum satırlı (`# ...` / `# Tarih:`) metin, günlük kelimeli varlık özeti ve boş metin yeniden gönderimi | Yorumdaki örnek TCKN/plaka maske sayacına girmez; `Merhaba/Benim/Bekarım` kişi sayılmaz, `meydan`/`ikamet` mekân olur; boş gönderimde eski sonuç temizlenir | `testler_yeni_kullanici.py` + `web/index.html` OK |
| **UAT-12** | Hatalı API parametreleri (`Content-Length`, `notlar`, `nli_esik`, `--port abc`) ve yeni 17–20 anlamsal kurallar | Tüm hatalı girdiler Türkçe mesajla güvenle reddedilir; kaçır/yetiş, yemedim/yedim, iptal/bin, mesaj okundu ve kardeş/evlilik ön koşulları yakalanır | `testler_yeni_kullanici.py` + `anlam_kurallari.py` OK |

### 4.1.3. ONAY

- [x] Tüm birim, entegrasyon, kabul, performans (`0,92 sn` < `5 sn`) ve canlı `.exe` teknik testlerinin %100 geçmesi (**`436/436` OK**, **`39/39` yeşil**).
- [x] Güvenlik sertleştirmesi (`CSRF_TOKEN`, DNS rebinding / `Origin` / `Host` / `CSP` koruması, `20 MB` ZIP-bomb ve `10/40 MB` PDF-bomb sınırları, `kur.ps1` SHA-256 doğrulaması), gizlilik (`127.0.0.1`, 8 kategorili maskeleme, 0 gerçek veri), bütünlük (`SHA-256: 0a13f202...8e34`) ve hukuki uyarı (`LIMITATIONS.md`, `UYARI_NOTU`) denetiminin tamamlanması.
- [x] Proje sahibi (Musti) onayıyla `0975593` commit'inin ve **`v2.4.2`** etiketinin özel GitHub deposuna (`origin/main`) push'lanması ve kurulu masaüstü uygulamasının güncellenmesi.
- [ ] İsteğe bağlı dış doğrulama: GitHub web arayüzünden `v2.4.2` Release yayınlama, temiz Windows PC saha pilotu ve `etiketleme_paketi.zip` ile 2. etiketleyici (`kappa.py`) değerlendirmesi.

## 4.2. UYGULAMA OLMAYA HAZIRLIK ÖZETİ VE YAYIN KAPISI (RELEASE GATE — v2.4.2 NİHAİ SÜRÜM)

**`v2.4.2` (`0975593`, etiketli)** sürümü, güvenlik sertleştirmesi, performans optimizasyonu, genişletilmiş bilgi tabanı ve risk motoru, AI kıyaslama/hibrit NLI ölçümleri ve masaüstü kurulum doğrulamalarını tamamlayarak **nihai üretim/pilot sürümü (Completed / Released Tag `v2.4.2`)** olarak kapatılmıştır. Aşağıdaki 7 yayın kapısı (Release Gate) kanıtlarıyla doğrulanmıştır:

| Yayın Kapısı | Doğrulanan Kriter / Somut Kanıt | Durum |
|---|---|---|
| **1. Çekirdek & Anlamsal Kapsam** | 29 Python modülü (**13.783 satır**), 20 genel anlamsal kural (`anlam_kurallari.py`), **33 durum / 31 ön koşul / 2 sayısal koşul** (`bilgi_tabani.json`), genel soruşturma & örtük dünya bilgisi desenleri (`capraz_analiz.py`) ve genişletilmiş `risk.py` kalıp/kalkanları | **GEÇTİ** |
| **2. Otomatik Test Güvencesi** | `python -m unittest discover -p "testler*.py"` → **`436/436` OK** (20 dosya, 5.822 satır) + `kabul_denemesi.py` **`39/39` yeşil** | **GEÇTİ** |
| **3. Yanlış Alarm, Doğruluk & Hibrit NLI** | `v1`–`v8` + `pilot_v12` çelişki ve `risk v1`–`v6` setlerinde **%100,0 kesinlik / 0 yanlış alarm**. Yeni AI setleri: risk **`30/30` (F1 `%100,0`, 0 FP)**; çelişki yalnız kural **`F1 %38,7` (`12/50`, 0 FP)** → hibrit NLI (`mDeBERTa-v3`) **`F1 %72,3` (`30/50`, 3 FP, `%90,9` kes.)** *(bağımsız insan etiketlemesi yerine geçmez)* | **GEÇTİ** |
| **4. Performans Bütçesi** | 500 satırlık çok rollü tutanakta **`0,92 sn`** (< `5,0 sn` hedefi; `22,79 sn` → `2,79 sn` → **`0,92 sn`**, ~**`24,8×`** hızlanma — `capraz_analiz.py` `O(N)` ön çıkarım) | **GEÇTİ** |
| **5. Güvenlik Sertleştirmesi & UX (`v2.4.1`)** | `CSRF_TOKEN` (`hmac.compare_digest`), `Host`/`Origin` (DNS rebinding) engeli, `CSP` / `X-Frame-Options: DENY` / `nosniff` / `no-store`, `25 MB` istek sınırı, `20 MB` ZIP-bomb ve `10/40 MB` PDF-bomb sınırları, loopback şema/port doğrulaması, tek-örnek kontrolü ve `kur.ps1` SHA-256 doğrulaması | **GEÇTİ** |
| **6. Paketleme & Kriptografik Bütünlük** | `dist\SorusturmaCeliskiTespiti.exe` (**`8.683.078` bayt / `8,68 MB`**, `22.12.2026`) + SHA-256: **`0a13f20283aa44e49138c47a39b4bb68d7c03a3290c467977ba49b69b8d48e34`** (kurulu masaüstü kısayolu güncel) | **GEÇTİ** |
| **7. Depo & Dokümantasyon Senkronu** | `origin/main` ve **`v2.4.2` etiketi** güncel: **`0975593`**, `KURUMSAL_DAGITIM.md`, `PILOT_KONTROL_LISTESI.md`, `LIMITATIONS.md`, `ETIKETLEME_KILAVUZU.md`, **Sistem Analizi** ve **Sunum PDF** güncel | **GEÇTİ** |

**v2.3 → v2.4.2 Son Commit Zinciri (`6a9724c` → `0975593`):**

| Commit / Etiket | Tarih | Kapsam ve Uygulamaya Hazırlık Katkısı |
|---|---|---|
| `6a9724c`–`a2ea569` | 21.12.2026 | `v2.3`: masaüstü ikonu, tek-örnek kontrolü, `Kur.bat`/`kur.ps1`/`kaldir.ps1`, `PILOT_KONTROL_LISTESI.md`, dakika koruması, köşeli/UYAP `EK İFADE` ayrıştırma ve delil↔ifade transfer/ödeme/görüşme |
| `516f9f5` (**`v2.4`**) | 21.12.2026 | Yüksek kesinlikli genel soruşturma ve örtük dünya bilgisi desenleri, tek tıkla yerel Ollama başlatma (`POST /api/yerel_llm_baslat`), örnek dosyalar ve pilot SHA-256 güncellemesi |
| `887c19a` (**`v2.4.1`**) | 22.12.2026 | **Güvenlik sertleştirmesi:** CSRF/Origin/Host koruması, HTTP güvenlik başlıkları (`CSP`, `nosniff`, `DENY`, `no-store`), `25 MB` istek sınırı, `20 MB` ZIP-bomb & `10/40 MB` PDF-bomb koruması, `_yerel_adres_dogrula` şema/port sıkılaştırması ve `kur.ps1` SHA-256 kurulum doğrulaması |
| `ea52db7` (**`v2.4.2`**) | 22.12.2026 | `bilgi_tabani.json` (+6 durum / +6 ön koşul → **33/31**), `risk.py` yeni kalıplar ve 3 yanlış alarm kalkanı, **`capraz_analiz.py` `O(N)` optimizasyonu** (500 satır **`0,92 sn`**), AI setleri (`yeni_risk_cumleleri_AI.csv`, `yeni_celiski_ciftleri_AI.csv`, `etiketleme_sayfasi_AI.csv`) ve `ETIKETLEME_KILAVUZU.md` kör geçiş notu |
| `0f9870b` (**`v2.4.2`**) | 22.12.2026 | İyelikli kesinti durumları (*"elektriğimiz kesik"*, *"internetimiz yok"*, *"suyumuz kesik"*) ve `gizli\w*` risk kalıbı (**AI risk `30/30`, F1 `%100,0`**) |
| `0975593` (**`v2.4.2` etiketi**) | 22.12.2026 | `boru_hatti.py` `SURUM = "2.4.2"`, `testler_yeni_kullanici.py` senkronu, yeni `.exe` (`8.683.078` bayt, SHA-256: `0a13f202...8e34`), masaüstü kurulum güncellemesi ve GitHub `v2.4.2` etiket push'u |

## 4.3. MASAÜSTÜ KURULUM VE TEMİZ WINDOWS PC PİLOT PROTOKOLÜ (`PILOT_KONTROL_LISTESI.md`)

1. **Seçenek A — Taşınabilir Çalıştırma:** `SorusturmaCeliskiTespiti.exe` (**`8,68 MB`**) + `.sha256` doğrudan kopyalanır; yönetici izni, Python veya pip gerekmez.
2. **Seçenek B — Kurumsal Masaüstü Kurulumu:** `Kur.bat` → `kur.ps1` çalıştırılarak önce **otomatik SHA-256 doğrulaması** yapılır, ardından `%LOCALAPPDATA%\Programs\SorusturmaCeliskiTespiti\` altına kurulur; Masaüstü ve Başlat Menüsü kısayolları ile **Windows Ayarlar → Uygulamalar** altında kaldırma (`kaldir.ps1`) kaydı oluşturulur.
3. **10 Dakikalık Duman Testi:** SHA-256 doğrulaması, SmartScreen/EDR gözlemi, tek-örnek kontrolü, `GET /api/saglik` (`surum: "2.4.2"`), kapalı ağ/uçak modu testi, örnek dosyalar (`ornek_ifade.txt`, `ornek_dolandiricilik.txt`, `ornek_sorusturma_dosyasi.pdf`, `ornek_sorusturma_calisma_formu.docx`, `deneme_metinleri.txt`), HTML rapor dışa aktarım ve KVKK maskeleme doğrulaması.

---

# 5. İZLEME VE DEĞERLENDİRME

## 5.1. İZLEME

%100 çevrimdışı gizlilik ilkesi gereği sistemde **merkezi bulut telemetrisi veya uzak kullanım izleme bilinçli olarak bulunmaz**. Bunun yerine kullanıcı ve geliştirici kontrollü 3 yerel izleme katmanı işletilir: (1) Çalışma zamanı sağlık uçları (`GET /api/saglik`, `GET /api/yerel_llm`), (2) Analiz yanıtındaki şeffaflık ve veri hijyeni alanları (`uyarilar`, `atlanan`, `maske_sayac`, `ocr_duzeltmeleri`, `belirsiz_zamirler`, `ai_hata`), (3) Sürüm bazlı `olcumler/` benchmark ve `unittest` kayıtları.

## 5.2. DEĞERLENDİRME (KPI İZLEME PANOSU)

| İzleme Göstergesi (KPI) | Hedef Eşik | Mevcut Değer (`v2.4.2`) | Durum & Aksiyon |
|---|---|---|---|
| **Kural Motoru Kesinlik / Yanlış Alarm** | %100,0 (0 y.alarm) | %100,0 (0 y.alarm, `v1`–`v8` + AI çelişki) | Sağlandı — gerçek saha verisinde doğrulanacak |
| **Kural / Hibrit NLI F1 (`v5`–`v8` / AI seti)** | ≥ %85 / ≥ %92 | `v8`: %95,8; AI seti: %38,7 → **%72,3** (`mDeBERTa`) | Hibrit NLI `+18` yeni doğru yakalama (`3 FP`) |
| **Risk Motoru F1 (`v1`–`v6` + AI seti)** | ≥ %95,0 (0 y.alarm) | %95,8 – **%100,0** (AI: **`30/30`, 0 FP**) | Sağlandı |
| **Otomatik Test & Kabul Tablosu** | 0 hata / 0 sapma | **`436/436` OK**, `39/39` yeşil | Sağlandı |
| **Etiketleyiciler Arası Uyum (Cohen's κ)** | κ ≥ 0,60 | AI kör geçiş: `κ = 0,87` (4 snf) / `0,89` (3 snf) | Bağımsız insan CSV bekleniyor (`etiketleme_paketi.zip`) |
| **500 Satır Performans Bütçesi** | < 5,0 sn | **`0,92 sn`** (**`24,8×`** hızlanma — `O(N)` ön çıkarım) | Sağlandı (`ea52db7`) |

## 5.3. BAĞIMSIZ SAHA DOĞRULAMASI VE COHEN'S KAPPA (κ) PROTOKOLÜ

Kurgusal veri setlerindeki %100,0 kesinlik başarısının gerçek soruşturma dosyalarına genellenebilmesi için bilimsel olarak tarafsız bir **2. Etiketleyici Kör Doğrulama Protokolü** tanımlanmıştır:

1. **Paket Üretimi:** `python etiketleme_kiti.py` komutu, yazarın etiket sütununu tamamen kaldırarak yalnızca ham cümle çiftlerini ve `ETIKETLEME_KILAVUZU.md` rehberini içeren `etiketleme_paketi.zip` dosyasını üretir.
2. **Kör Etiketleme:** Bağımsız 2. etiketleyici, geliştiricinin kararlarını görmeden her çifti 3 sınıftan birine (`celiski`, `tutarli`, `baglam_yetersiz`) atar.
3. **Uyum Ölçümü (`kappa.py`):** İki etiketleyicinin CSV dosyaları `python kappa.py etiket_1.csv etiket_2.csv` ile karşılaştırılır ve Landis & Koch ölçeğine göre değerlendirilir:

| Cohen's κ Aralığı | Uyum Düzeyi | Proje Karar Kapısı Etkisi |
|---|---|---|
| `κ < 0,40` | Zayıf / Düşük | Etiketleme kılavuzu (`ETIKETLEME_KILAVUZU.md`) belirsizdir; kılavuz revize edilmeden kalibrasyona geçilmez. |
| `0,40 ≤ κ < 0,60` | Orta | Anlaşmazlık çiftleri (özellikle `belirsiz` vs `celiski`) hakem toplantısıyla netleştirilir. |
| **`0,60 ≤ κ < 0,80`** | **Önemli (Hedef Eşik)** | **Pilot doğrulama geçerlidir; kör `v9` seti üzerinden kural/NLI eşik kalibrasyonu başlatılır.** |
| `κ ≥ 0,80` | Neredeyse Mükemmel | Veri seti altın standart (gold-standard) referans olarak sabitlenir. |

## 5.4. KURUMSAL KAPALI AĞ DAĞITIM VE BÜTÜNLÜK KONTROL LİSTESİ (`KURUMSAL_DAGITIM.md`)

İnternet erişimi olmayan (air-gapped) kurumsal Windows 10/11 iş istasyonlarına güvenli dağıtım için BT ve güvenlik birimi aşağıdaki 5 adımlı kontrol listesini uygular:

| Adım | İşlem | Doğrulama Komutu / Ölçüt | Sorumlu |
|---:|---|---|---|
| **1** | **Paket & Özet Üretimi** | `paketle_exe.bat` → `SorusturmaCeliskiTespiti.exe` (8,68 MB) + `.sha256` | Geliştirici |
| **2** | **Bütünlük Doğrulama** | `Get-FileHash .\SorusturmaCeliskiTespiti.exe -Algorithm SHA256` == `.sha256` | Kurumsal BT |
| **3** | **SmartScreen / EDR Onayı** | Kurumsal kod imzalama sertifikasıyla imzalama veya SHA-256 beyaz listeleme | Bilgi Güvenliği |
| **4** | **Ağ İzolasyonu Testi** | Uygulama çalışırken `netstat -ano` ile yalnız `127.0.0.1:<port>` dinleme doğrulaması | Kurumsal BT |
| **5** | **Opsiyonel AI Taşıma** | Gerekirse hazırlık PC'sinden `%USERPROFILE%\.cache\huggingface\hub` + `%LOCALAPPDATA%\CeliskiNLP` kopyalanır (`HF_HUB_OFFLINE=1`) | Kurumsal BT |

---

# 6. BAKIM AŞAMASI

### 6.1. Dört Boyutlu Bakım Modeli

- **Düzeltici Bakım (Corrective):** Sahadan bildirilen yanlış alarm, kaçırılan kalıp veya yeni UYAP/PDF sapması için önce hatayı yeniden üreten birim testi yazılır, ardından minimal düzeltme uygulanır.
- **Uyarlayıcı Bakım (Adaptive):** Yeni Windows/Python (3.13+) sürümleri, UYAP `.udf` şema değişimleri veya yeni nesil açık kaynak Türkçe 8B–14B yerel modeller çıktığında çekirdeği bozmadan adaptör modüller (`on_isleme.py`, `anlamsal.py`, `nli_katmani.py`) güncellenir.
- **Geliştirici Bakım (Perfective):** `bilgi_tabani.json` sembolik ön koşullarının, morfoloji istisnalarının ve büyük dosya performansının kademeli iyileştirilmesi.
- **Önleyici Bakım (Preventive):** Büyüyen modüllerin erken ayrıştırılması (`celiski.py` → `capraz_analiz.py` örneği), `README.md`/`CLAUDE.md`/`LIMITATIONS.md` senkronu, temiz klon ve `.exe` derleme doğrulaması.

### 6.2. Hata Önceliklendirme ve Bakım SLA Matrisi

| Öncelik | Tanım ve Somut Örnek | Hedef Müdahale | Hedef Çözüm |
|---|---|---|---|
| **P1 — Kritik** | Veri sızıntısı/loopback ihlali, maskeleme hatası, uygulamanın hiç açılmaması | < 4 saat | < 24 saat |
| **P2 — Yüksek** | Kural motorunda yanlış alarm üreten gerileme veya UYAP/PDF okuma çökmesi | < 1 iş günü | < 3 iş günü |
| **P3 — Orta** | Yeni örtük çelişki kalıbı kaçırma, arayüz yerleşim/filtre kusuru | < 3 iş günü | Sonraki ara sürüm |
| **P4 — Düşük** | İyileştirme önerisi, kozmetik düzenleme, yeni örnek vaka ekleme | Planlı | Sonraki ana sürüm |

### 6.3. Yeni Kural Ekleme Standart İşletim Prosedürü (SOP)

1. Yeni kural gereksinimi için önce **görülmemiş/kör test çifti** yazılır ve git'e commit'lenir.
2. İlgili senaryoyu doğrulayan birim/kabul testi `testler_*.py` içine eklenir ve kural öncesi kırmızı (FAIL) olduğu doğrulanır.
3. Kural ilgili modüle (`anlam_kurallari.py`, `bilgi_tabani.json`, `morfoloji.py` vb.) eklenir.
4. `python -m unittest discover -p "testler*.py"` (422+ OK), `python kabul_denemesi.py` (0 sapma) ve `python degerlendir.py` (0 gerileme, 0 yanlış alarm) çalıştırılır.
5. `README.md`, `CLAUDE.md`, `LIMITATIONS.md` ve `olcumler/` güncellenip gerekirse `paketle_exe.bat` ile yeni `.exe` derlenir.

### 6.4. Sürüm Yol Haritası (v2.3 – v3.0)

| Hedef Sürüm | Odak Alanı | Planlanan Somut Çıktılar |
|---|---|---|
| **v2.3 (Saha Pilotu)** | Bağımsız Doğrulama & Kalibrasyon | 2. etiketleyici `kappa.py ≥ 0,60`, anonimleştirilmiş gerçek tutanak kör `v9` seti, kurumsal imzalı `.exe` |
| **v2.4 (Belge & Çoklu Vaka)** | Çoklu Dosya Karşılaştırma İyileştirmeleri | Aynı metnin 2 ayrı dosyada (ör. PDF + DOCX kopyası) yinelenmesini tespit eden belge tekilleştirme uyarısı, gelişmiş UYAP üst bilgi biçimleri |
| **v3.0 (Kurumsal Platform)** | Modüler Eklenti & İleri Türkçe NLP | Çevrimdışı 8B–14B Türkçe yerel LLM kıyaslama raporu, kurum içi salt-okunur vaka şablonları, tamamen yerel paketlenmiş opsiyonel NLI eklenti paketi |

---

# 7. SÜREÇ YÖNETİMİ VE KOORDİNASYON

1. **Konfigürasyon ve Git Yaşam Döngüsü:** Kaynak kodu `C:\Users\MSİ\Projeler\celiski_projesi` dizininde yerel git (`core.autocrlf false`) ile yönetilir; uzak depo (`sorusturma-celiski-tespiti.git`) kesinlikle **özel (private)** tutulur ve yalnız proje sahibinin (Musti) onayıyla push yapılır (`origin/main` güncel: **`a2ea569`**, `v2.4/v2.4.1` iyileştirmeleri çalışma ağacında doğrulanmıştır). Kararlı sürümler git etiketleriyle (`v0.1.1` … `v2.3`) işaretlenir; `.pdf`, `.zip`, `dist/` ve `build/` `.gitignore` ile yalıtılır.
2. **Ölçüm ve Dürüstlük Yönetişimi (`CLAUDE.md`):** Ölçülmemiş başarı yüzdesi hiçbir dokümana veya sunuma yazılmaz; her metrik komut çıktısıyla belgelenir; geliştirme sürecinde hata listesi okunan test setleri daima "görülmüş" etiketiyle belirtilir.
3. **Bilgi ve Dokümantasyon Koordinasyonu:** Projenin kaynak kodu çalışma dizininde (`C:\Users\MSİ\Projeler\celiski_projesi`), stratejik analiz, karar ve sistem tasarımı belgeleri ise bilgi kasasında (`Beynim/🏰 300-Projects/celiski-risk-tespiti/`) tutulur ve her anlamlı sürümde senkronize edilir.
4. **Değişiklik Kontrol Kurulu (CCB) ve Karar Riti:** Kapsam, gizlilik, mimari ve uzak depo push kararları gerekçeli alternatif karşılaştırmasıyla proje sahibine (Musti) sunulur; onaylanan kararlar tarihli olarak kayıt altına alınır.

---

# EK-A: KISALTMALAR VE TEKNİK TERİMLER SÖZLÜĞÜ

| Kısaltma / Terim | Açıklama |
|---|---|
| **As-Is / To-Be** | Mevcut iş sürecinin (As-Is) ve önerilen yeni sistemle hedeflenen sürecin (To-Be) karşılaştırmalı analizi. |
| **BERTurk** | `dbmdz/bert-base-turkish-cased` — Türkçe metinler için önceden eğitilmiş dönüştürücü (transformer) dil modeli. |
| **BİLGE Embedding 1B** | `BILGEM-AI/Bilge-embedding-1B` — TÜBİTAK BİLGEM tarafından geliştirilen 1 milyar parametreli Türkçe anlamsal gömme (embedding) modeli. |
| **CMK (5271 sayılı)** | Ceza Muhakemesi Kanunu (m. 147 ifade alma, m. 157 soruşturmanın gizliliği, m. 217 delillerin serbestçe takdiri). |
| **Cohen's κ (Kappa)** | İki bağımsız insan etiketleyici arasındaki şans etkisinden arındırılmış uyum katsayısı (`-1` ile `+1` arası). |
| **DFD (Data Flow Diagram)** | Sistemin dış varlıklar, süreçler ve veri depoları arasındaki veri akışını gösteren yapısal analiz diyagramı. |
| **EDR** | Endpoint Detection and Response — kurumsal uç nokta güvenlik ve antivirüs izleme yazılımı. |
| **FR / NFR** | Fonksiyonel Gereksinim (sistemin ne yapacağı) / Fonksiyonel Olmayan Gereksinim (kalite, güvenlik, hız, gizlilik ölçütü). |
| **HTS / PTS / KGYS** | Historical Traffic Search (baz/arama kaydı), Plaka Tanıma Sistemi ve Kent Güvenlik Yönetim Sistemi (kamera). |
| **KVKK (6698 sayılı)** | Kişisel Verilerin Korunması Kanunu (m. 4, 5, 6, 9, 12 veri minimizasyonu, gizlilik ve yurt dışına aktarım yasağı). |
| **Loopback (`127.0.0.1`)** | Ağ trafiğinin bilgisayarın fiziksel ağ kartından hiç çıkmadan yalnız kendi içinde dönmesini sağlayan yerel adres. |
| **Luhn Algoritması** | Kredi/banka kartı numaralarının matematiksel geçerliliğini doğrulayan kontrol hanesi algoritması. |
| **MCDA** | Multi-Criteria Decision Analysis — alternatif çözümleri ağırlıklı kriterlerle nesnel puanlayan karar analizi yöntemi. |
| **Mojibake** | Yanlış karakter kodlaması (ör. UTF-8'in cp1254 olarak okunması) sonucu oluşan karakter bozulması (`Ã§` → `ç`). |
| **MoSCoW** | Gereksinimleri *Must / Should / Could / Won't Have* sınıflarına ayıran önceliklendirme tekniği. |
| **Multi-Hop (Zincirleme)** | Tek bir cümle çiftinde görünmeyen, 3 veya daha fazla cümlenin birleşimiyle ortaya çıkan dolaylı mantık çelişkisi. |
| **NLI (Natural Language Inference)** | İki cümle arasındaki mantıksal ilişkiyi (çelişki / gerektirme / nötr) puanlayan doğal dil çıkarımı modeli (`mDeBERTa-v3`). |
| **RTM** | Requirements Traceability Matrix — her gereksinimi uygulayan modül ve doğrulayan testle eşleştiren izlenebilirlik matrisi. |
| **SHA-256** | Dosyanın tek bir baytı dahi değişse tamamen farklı özet üreten kriptografik bütünlük doğrulama algoritması. |
| **Shadow AI** | Çalışanların kurumsal onaylı yerel araç yokluğunda hassas verileri kontrolsüz bulut yapay zekâ sitelerine yükleme riski. |
| **STRIDE** | Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege tehdit modeli. |
| **UAT** | User Acceptance Testing — son kullanıcı senaryolarıyla sistemin iş ihtiyaçlarını karşıladığını doğrulayan kabul testi. |
| **UYAP / `.udf`** | Ulusal Yargı Ağı Bilişim Sistemi ve bu sistemin ZIP/XML tabanlı resmî tutanak belge biçimi. |

---

# EK-B: SÜRÜM GELİŞİM TARİHÇESİ VE GIT COMMIT İZLENEBİLİRLİK MATRİSİ

`C:\Users\MSİ\Projeler\celiski_projesi` deposunun `v0.1.4` başlangıç noktasından uygulamaya hazır `v2.3` (`a2ea569`) ve çalışma ağacındaki `v2.4 / v2.4.1` yeniliklerine kadar geçirdiği tüm mimari, anlamsal, güvenlik ve kullanıcı deneyimi kilometre taşları aşağıda kronolojik olarak belgelenmiştir:

## B.1. Büyük Sürüm Fazları Özeti

| Sürüm Fazı | Commit Aralığı | Temel Kazanımlar |
|---|---|---|
| **Faz 0 — Prototip & Kök Kurulum** | `317fdf6` – `961928f` | `v0.1.4` başlangıç tabanı, risk test seti `v5`, ilk deneysel anlamsal katman (daha sonra KVKK gereği bulut API kaldırıldı) |
| **Faz 1 — Saf Python Soruşturma Çekirdeği** | `1c66fb0` – `87e7401` | `v1.0`–`v1.3`: polis soruşturması çelişki motoru, delil↔ifade, tanık↔şüpheli, suç ortağı alibi, zaman çizelgesi, UYAP `.udf`, `.docx`, vaka `.json`, takip soruları, ifade farkı, zaman boşluğu, varlık özeti |
| **Faz 2 — Modüler Çekirdek & Yerel AI** | `d1a2ff4` – `732cbc3` | `v2.0`–`v2.0.10`: ortak boru hattı (`boru_hatti.py`), 8 kategorili maskeleme, gereklilik kipi, yerel LLM 10+ yanlış alarm kalkanı, çevrimdışı `mDeBERTa-v3` NLI, kör `v8` / `risk v6` setleri ve 3 sınıflı UI |
| **Faz 3 — İleri Dil, Multi-Hop & PDF** | `68926ab` – `20dc598` | `v2.1`: zaman mirası, 3+ cümle multi-hop mantık zinciri, OCR/mojibake normalizasyonu, çoklu zamir çözümleme, saf Python metin PDF okuyucu, ettirgen morfoloji, `O(N)` ön çıkarım ve 6x–30x hızlanma |
| **Faz 4 — Fizibilite, BERTurk/BİLGE & EXE** | `18bffd1` – `b339001` | `v2.2`: UYAP `SORULDU/CEVABEN`, `capraz_analiz.py`, `odeme.py`, çevrimdışı BERTurk + BİLGE 1B, PyInstaller 8,53 MB `.exe` + SHA-256, 500 satırda ~8,2x hızlanma, `pilot_v12` %100, `KURUMSAL_DAGITIM.md` |
| **Faz 5 — Uygulamaya Hazırlık & Kurulum (RC)** | `ebeddb4` – `a2ea569` | `v2.3`: yorum maske sayacı hijyeni, varlık kişi/mekân filtresi, Kural 17–20, ikonlu & tek-örnek Windows kurulumu (`Kur.bat`/`kur.ps1`/`kaldir.ps1`), `PILOT_KONTROL_LISTESI.md`, dakika koruması, köşeli/UYAP `EK İFADE` ayrıştırma, `silah:kesici alet` ↔ `çakı/bıçak`, delil↔ifade transfer/ödeme/görüşme tespiti |
| **Faz 6 — Genel Soruşturma, Güvenlik & Nihai Sürüm (`v2.4`–`v2.4.2`)** | `516f9f5` – `0975593` (`v2.4.2`) | Alkol/kapı/darp/sürücü/dijital/kripto/alibi/tanıma/uzuv/zarf/dil/hava desenleri, tek tıkla Ollama başlatma, **CSRF/Origin/Host/CSP/ZIP-PDF bomba güvenliği & SHA-256 kurulum (`887c19a`)**, **`O(N)` `capraz_analiz.py` (`0,92 sn`)**, **33 durum / 31 ön koşul**, genişletilmiş `risk.py`, AI risk **`%100 F1`**, hibrit NLI **`%72,3 F1`**, **`436/436` test OK**, **`8,68 MB` `.exe`**, GitHub `v2.4.2` etiketi |

## B.2. Tam Commit Kayıt Tablosu (`317fdf6` → `0975593`, 48 Commit — `v2.4.2` Nihai)

| # | Commit | Değişiklik Özeti |
|---:|---|---|
| 0a | `0975593` (**`v2.4.2`**) | `boru_hatti.py` `SURUM = "2.4.2"`, `testler_yeni_kullanici.py`, yeni `.exe` (`8.683.078` bayt, SHA-256: `0a13f202...8e34`) ve GitHub `v2.4.2` etiketi |
| 0b | `0f9870b` | `v2.4.2`: İyelikli kesinti durumları ve `gizli\w*` risk kalıbı (**AI risk F1 `%100,0`**) |
| 0c | `ea52db7` | `v2.4.2`: `bilgi_tabani.json` (**33/31**), `risk.py` kalıp/kalkanlar, AI setleri ve **`capraz_analiz.py` `O(N)` optimizasyonu (`0,92 sn`)** |
| 0d | `887c19a` (`v2.4.1`) | CSRF/Origin/Host koruması, HTTP güvenlik başlıkları (`CSP`/`DENY`/`nosniff`/`no-store`), `25 MB` istek + `20 MB` ZIP / `10-40 MB` PDF bomba sınırı, loopback URL sıkılaştırma ve `kur.ps1` SHA-256 doğrulaması |
| 0e | `b80628a` | `docs`: Proje sunum PDF dosyası eklendi (15 sayfa) |
| 0f | `174f79d` | `docs`: Sistem Analizi ve Tasarımı PDF ve Markdown belgeleri eklendi (54 sayfa) |
| 0g | `516f9f5` (**`v2.4`**) | Yüksek kesinlikli semantik desenler, Ollama tek tık başlatma, örnek dosyalar ve pilot SHA-256 güncellemesi |
| 1 | `a2ea569` | `v2.3`: Köşeli başlık/UYAP ek ifade ayrıştırma, silah üst kavram (`kesici alet` ↔ `çakı/bıçak`) ve delil-ifade transfer/ödeme/görüşme tespiti |
| 2 | `afbad86` | `v2.3`: Pilot kontrol listesi SHA-256 ve commit bilgisi güncellendi |
| 3 | `bcec944` | `v2.3`: Saat dakika parçasının kişi sayısı sanılması düzeltildi (`22:15'te şahıs`) |
| 4 | `a489974` | `v2.3`: Temiz Windows PC pilot kurulum ve doğrulama kontrol listesi (`PILOT_KONTROL_LISTESI.md`) |
| 5 | `7f5c890` | `v2.3`: Masaüstü uygulama ikonu, tek-örnek kontrolü ve Windows kurulum/kaldırma betikleri (`Kur.bat`, `kur.ps1`, `kaldir.ps1`) |
| 6 | `6a9724c` | `fix(v2.3)`: sürüm etiketi `2.3` ve delil ek-fiilli konum (`marketteydi`) tespiti |
| 7 | `4f09127` | `feat(anlam)`: genel 17–20 kuralları (kaçır/yetiş, yemedim/yedim, iptal/bin, mesaj okundu) ve yalnızlık genişlemesi |
| 2 | `9938987` | `fix(ui+varlik)`: varlık özetinde meydan/ikamet mekânları ve boş gönderimde eski sonuç temizliği |
| 3 | `50a23ca` | `feat(mantik)`: `bilgi_tabani.json` telefonum hiç yok, kardeş ve evlilik ön koşul kuralları |
| 4 | `ebeddb4` | `fix(ux)`: yorum maske sayacı, varlık kişi filtresi, saat aralığı önceliği ve API/port hata mesajları |
| 5 | `b339001` | `perf+docs(fizibilite)`: 500 satır 8x hızlandırma, `pilot_v12` %100 kesinlik, SHA-256 ve kurumsal dağıtım kılavuzu |
| 6 | `ea3923a` | `fix(ux)`: yeni kullanıcı testi düzeltmeleri (zaman yuvarlama, BERTurk fallback, IBAN risk kalkanı, kart/evden çıkış, CLI/UI) |
| 7 | `966f234` | `chore`: PyInstaller spec'e yeni modülleri ekle ve `berturk_kur` önbellek kontrolünü iyileştir |
| 8 | `a62e5a8` | `feat`: BERTurk risk karşılaştırma, BİLGE konu benzerliği, ödeme bağlamı ve yönlü anlam kuralları entegrasyonu |
| 9 | `76dad11` | `feat(fizibilite)`: UYAP `SORULDU/CEVABEN`, `capraz_analiz.py` modülü, PyInstaller `.exe` ve 401 test |
| 10 | `18bffd1` | `fix(ux)`: normal kullanıcı testi düzeltmeleri (konuşmacı adı, düz metin, UTF-16/cp1254, UI/CLI) |
| 11 | `20dc598` | `feat+fix`: Q&A coref, deyimsel görüş/inkâr, tamlayanlı mekânlar, yazılı saat aralığı, mont/camkesici/sprey |
| 12 | `27e2d50` | `fix`: mojibake konuşmacı normu, sıfatlı kişi sayısı, büyük harf 3-hop, fırın/ekmek yanlış alarm düzeltmesi |
| 13 | `1ab19c2` | `feat+fix`: mekân/aksesuar/alet genelleştirmesi, plaka ve gece yarısı sonrası kuralları, kesin aralık ve sedan eş anlamı |
| 14 | `749ef5a` | `fix`: canlı test FP/FN düzeltmeleri (saat aralıkları, 3. kişi konumu, silah/tutar, risk kalkanları, zincirler) |
| 15 | `edb8b2e` | `perf+fix`: `O(N)` ön çıkarım ve önbellekleme (6x–30x hızlanma), zincir gün-dilimi eşleşmesi ve yalın şifre kuralı |
| 16 | `cbc2a8b` | `feat(v2.1)`: web/HTML multi-hop + coref + OCR + NLI-cross, PDF okuyucu, ettirgen morfoloji ve FN kuralları |
| 17 | `68926ab` | `feat`: zamansal miras, multi-hop muhakeme, OCR/ASCII normu, ileri coref, NLI ön filtre ve kalkanlar |
| 18 | `d38594c` | `fix`: saat aralıkları, tarih normalizasyonu, NLI/risk FP kalkanları ve çapraz delil mantığı |
| 19 | `1f14301` | `fix`: `v6`/`v8` kör bulgularından `risk.py` ve dolandırıcılık kurallarının genelleştirilmesi |
| 20 | `8c4737f` | `feat`: kör `v8` / `risk-v6` kıyaslama setleri ve 3 sınıflı UI/rapor çıktısı |
| 21 | `732cbc3` | `v2.0.10`: risk `v1`–`v5` düzeltmeleri, NLI kalkanları, CLI/Web NLI bağlantısı ve doğrulamalar |
| 22 | `59b9378` | `v2.0.9`: uyumlu eylem, hesap-kart kaynağı ve unvan tamlayanı kalkanlarıyla NLI yanlış alarm azaltma |
| 23 | `e1a16c7` | `v2.0.8`: kural motoru genişletmeleri, edilgen finansal çıkış kuralı, çevrimdışı NLI cross-encoder ve `v6`/`v7` test setleri |
| 24 | `2797bc0` | `v2.0.6`: yerel LLM yanlış alarm kalkanı, polis ifadesi düzeltmeleri ve kurallar |
| 25 | `dda3e5c` | `v2.0.4`: 1 FP, 11 FN ve 2 zamir çözümleme düzeltmesi |
| 26 | `5563e43` | `v2.0.3`: maskeleme kimliklendirme, 5 FP, 10 FN ve zamir ek uyumu düzeltmeleri |
| 27 | `88c797c` | `v2.0.2`: 6 yanlış alarm ve 8 kaçırılan vaka/çözümleme hatası giderildi |
| 28 | `5e4c4ca` | `v2.0.1`: Web/CLI tutanak tutarlılığı, kütüphane hata yönetimi, anlamsal/maske/zaman/UI düzeltmeleri |
| 29 | `d1a2ff4` | `v2.0`: modüler çekirdek, ortak analiz boru hattı, `kart_id` düzeltmesi, gereklilik kipi, genişletilmiş bilgi tabanı |
| 30 | `87e7401` | `v1.3`: UYAP `.udf`, vaka kaydet/yükle, takip soruları, ifade farkı, zaman boşluğu, varlık özeti ve temel zamir |
| 31 | `5f99053` | `v1.2`: tarih sabitleme, kişi adı eşleştirme/maskeleme, `.docx` okuma, suç ortağı alibi, ilçe/semt ve dağınık dil |
| 32 | `e7c503b` | `v1.1`: delil-ifade, tanık-şüpheli, zaman çizelgesi, plaka/adres maskeleme ve yerel web arayüzü |
| 33 | `1c66fb0` | `v1.0`: saf Python polis soruşturması çelişki motoru, çapraz ifade ve bilgi tabanı |
| 34 | `961928f` | Eski deneysel Gemini API anlamsal katmanı (daha sonra gizlilik kararıyla tamamen kaldırıldı) |
| 35 | `4a5f5be` | `v0.1.5` kabul testleri (`konusma_ozeti` kırmızı test) |
| 36 | `b33362f` | Risk test seti `v5` (60 cümle), kurallardan önce |
| 37 | `317fdf6` | Başlangıç: `v0.1.4`, `CLAUDE.md` çalışma ortamı uyarlaması |

---

# EK-C: SEMBOLİK BİLGİ TABANI (`bilgi_tabani.json`) TAM KATALOĞU

Aşağıdaki üç tablo, `C:\Users\MSİ\Projeler\celiski_projesi\bilgi_tabani.json` dosyasındaki **yapay zekâsız, tamamen deterministik mantık kurallarının eksiksiz referans dökümüdür**.

## C.1. Sayısal Koşullar (2 Kural)

| Ad | Desen / Operatör / Eşik | Hariç Tutulan Bağlam (`haric_baglam`) | Ürettiği Etki | Gerekçe |
|---|---|---|---|---|
| **Yüksek sıcaklık** | `(\d+(?:[.,]\d+)?)\s*(?:derece\|°c\|°)` `>= 20` | `ateş`, `vücut`, `hasta`, `fırın`, `su`, `çay`, `kahve`, `yemek`, `açı`, `eğim`, `miyop`, `gözlük` | `kar: false` | `{deger}` derece sıcaklıkta karlı ortam oluşamaz |
| **Donma sıcaklığı** | `(-\d+\|0)\s*(?:derece\|°c\|°)` `<= 0` | `ateş`, `vücut`, `açı`, `eğim`, `miyop`, `gözlük` | `hava_sicak: false` | `{deger}` derece sıcaklıkta sıcak hava olamaz |

## C.2. Durum Bildirimleri ve Etki Tablosu (33 Durum)

| # | Üretilen Etki | Tetikleyici İfadeler (Örnekler / Kalıp Grupları) | Sistem Gerekçesi |
|---:|---|---|---|
| 1 | `kar: false` | `kurak`, `kuraklık`, `kavurucu sıcak`, `çöl sıcağı`, `kar yok`, `hiç kar yağmadı` | kurak / karsız ortam beyanı |
| 2 | `elektrik: false` | `elektrikler kesik`, `elektrik kesik`, `elektrik yok`, `elektrikler gitti`, `elektrik kesildi`, `elektrik kesintisi` | elektrik kesintisi beyanı |
| 3 | `internet: false` | `internet yok`, `internet kesik`, `internetim yok`, `internetsiz`, `internet gitti`, `bağlantı yok` | internet bağlantısı yok beyanı |
| 4 | `su: false` | `sular kesik`, `su kesik`, `su yok`, `sular gitti`, `su kesildi` | su kesintisi beyanı |
| 5 | `telefon_acik: false` | `telefonum kapalı(ydı)`, `uçak modunda`, `şarjım bitti`, `telefonum (hiç) yok`, `hiç telefonum yok`, `telefon kullanmadım/kullanmıyorum`, `telefonu elime almadım` | telefonun kapalı/kullanılmadığı beyanı |
| 6 | `para: false` | `hiç param yok`, `param yok`, `parasızım`, `beş parasız`, `cüzdanım boş`, `hesabımda para yok` | hiç para olmaması beyanı |
| 7 | `yuruyebilir: false` | `ayağım kırık`, `bacağım kırık`, `yürüyemiyorum`, `yataktan kalkamıyorum` | hareket kısıtlılığı beyanı |
| 8 | `gorus_net: false` | `zifiri karanlık`, `hiçbir şey görünmüyordu`, `göz gözü görmüyordu`, `ışıklar tamamen kapalı` | görüşün mümkün olmadığı karanlık beyanı |
| 9 | `kapi_acik: false` | `kapı kilitli`, `kapı içeriden kilitli`, `kapı açılmıyordu` | kapının kilitli/kapalı olması beyanı |
| 10 | `arac_surebilir: false` | `ehliyetim yok`, `araba/araç kullanmayı bilmiyorum`, `araba sürmeyi bilmiyorum`, `hiç araba kullanmadım`, `direksiyon başına hiç geçmedim` | araç kullanamama/ehliyetsizlik beyanı |
| 11 | `uyanik: false` | `uyuyordum`, `derin uykudaydım`, `uyuya kaldım`, `sabaha kadar hiç uyanmadım`, `bütün gece uyudum` | uyuyor olma beyanı |
| 12 | `kol_saglam: false` | `kolum kırık`, `elim alçıda`, `kolum alçıda` | kol/el hareket kısıtlılığı beyanı |
| 13 | `yuzebilir: false` | `yüzme bilmiyorum`, `yüzemiyorum` | yüzme bilmeme beyanı |
| 14 | `gorus_net: false` | `gözlüğüm yoktu`, `gözlüksüz göremiyorum`, `gözlüğümü takmamıştım` | gözlüksüz net görememe beyanı |
| 15 | `kamera_calisir: false` | `kamera bozuk`, `kameralar çalışmıyor`, `kamera kaydı yok`, `kamera arızalı`, `kamerası kapalı` | kameranın bozuk/kayıtsız olması beyanı |
| 16 | `temas: false` | `hiç dokunmadım`, `elimi sürmedim`, `temas etmedim`, `elime almadım` | nesneye hiç dokunmadığı/temas etmediği beyanı |
| 17 | `kumar: false` | `hiç kumar oynamadım`, `kumar oynamadım`, `asla kumar oynamam` | hiç kumar oynamadığı beyanı |
| 18 | `alkol: false` | `hiç içki içmedim`, `hiç alkol almadım`, `alkol kullanmam`, `içki kullanmam` | hiç alkol/içki tüketmediği beyanı |
| 19 | `kap_acik: false` | `kutuyu/zarfı/kasayı/çantayı/paketi/şişeyi açmadım`, `hiç açılmadı`, `açmadan`, `kapağını açmadım` | kutunun/zarfın/kasanın açılmadığı beyanı |
| 20 | `yurt_disi: false` | `hiç yurt dışına çıkmadım`, `ülke dışına çıkmadım`, `hiç yurtdışına çıkmadım` | hiç yurt dışına çıkmadığı beyanı |
| 21 | `arac_kullanilabilir: false` | `arabam/aracım tamirde`, `serviste`, `arızalı`, `bozuk` | aracın tamirde/arızalı olması beyanı |
| 22 | `banka_hesabi: false` | `hiçbir banka hesabım yok`, `banka hesabım yok`, `banka hesabım bulunmuyor` | hiç banka hesabı olmadığı beyanı |
| 23 | `tablet_acik: false` | `tabletimi hiç açmadım`, `tabletimi açmadım`, `tablet kapalı`, `tabletim kapalı` | tabletin kapalı olduğu/hiç açılmadığı beyanı |
| 24 | `bilgisayar_acik: false` | `bilgisayarımı hiç açmadım`, `bilgisayar kapalı`, `laptopumu hiç açmadım` | bilgisayarın kapalı olduğu/hiç açılmadığı beyanı |
| 25 | `kart_kullanimi: false` | `hiç kredi/banka kartım yok`, `hiç kartım yok`, `hiç kart kullanmadım`, `hiç kredi kartı kullanmadım` | kartı olmadığı/hiç kart kullanmadığı beyanı |
| 26 | `kardes_var: false` | `hiç kardeşim yok`, `kardeşim yok`, `tek çocuğum` | kardeşi olmadığı beyanı *(v2.3)* |
| 27 | `evli: false` | `bekarım`, `bekârım`, `hiç evlenmedim`, `evli değilim` | evli olmadığı/bekâr olduğu beyanı *(v2.3)* |
| 28 | `mikrofon_acik: false` | `mikrofonum kapalı`, `mikrofonum tamamen kapalı`, `mikrofon kapalı` | mikrofonun kapalı olduğu beyanı *(v2.4.2)* |
| 29 | `yakit_bitti: false` | `deposunu tamamen doldurdum`, `depo tamamen dolu`, `depoyu tamamen doldurdum` | deponun dolu olduğu beyanı *(v2.4.2)* |
| 30 | `gecikti: false` | `rötar yapmadan`, `vaktinde indi`, `zamanında indi` | uçuşun vaktinde indiği beyanı *(v2.4.2)* |
| 31 | `yagmur: false` | `yağmur damlası bile düşmedi`, `hiç yağmur yağmadı` | yağmur yağmadığı beyanı *(v2.4.2)* |
| 32 | `tuz: false` | `hiç tuz kullanmadım`, `hiç tuz atmadım` | hiç tuz kullanılmadığı beyanı *(v2.4.2)* |
| 33 | `pasaport_gecerli: false` | `pasaportumun süresi doldu`, `süresi geçen yıl doldu` | pasaport süresinin dolduğu beyanı *(v2.4.2)* |

## C.3. Ön Koşul (Gereksinim) Kuralları (31 Ön Koşul)

| # | Koşul (`beklenen: true`) | Çelişen Eylem Kalıpları | Özel İstisna (`eylem_haric`) |
|---:|---|---|---|
| 1 | `kar` | `kayak`, `kardan adam`, `kartopu`, `kızak`, `snowboard` | — |
| 2 | `elektrik` | `televizyon`, `fırın`, `çamaşır/bulaşık makinesi`, `ütü`, `süpürge`, `klima`, `asansör`, `mikrodalga` | `fırın`: ekmek/simit/pide/poğaça/taş/odun fırını |
| 3 | `internet` | `çevrimiçi`, `online`, `canlı yayın`, `görüntülü ara`, `video izle`, `youtube`, `whatsapp`, `instagram`, `zoom` | — |
| 4 | `su` | `duş al`, `banyo yap`, `çamaşır yıka`, `bulaşık yıka` | — |
| 5 | `telefon_acik` | `telefondan/telefonla ara`, `telefonla konuş/görüş`, `arama yap`, `mesaj at/gönder/yaz`, `konum attım`, `whatsapp`, `sms`, `telegram`, `eşimi/annemi/polisi/112'yi ara` | — |
| 6 | `para` | `satın al`, `nakit öde`, `alışveriş yap`, `ısmarla` | — |
| 7 | `yuruyebilir` | `koşuya çık`, `koştum`, `maraton`, `futbol oyna`, `dağa tırman` | — |
| 8 | `gorus_net` | `yüzünü/plakasını net gör`, `plakasını oku`, `yüzünü tanı/teşhis`, `eşkalini gör`, `rengini gör`, `metre öteden` | `metre öteden`: duydum/ses/bağır |
| 9 | `arac_surebilir` | `araba sürdüm`, `arabayı/aracı ben sürdüm`, `direksiyondaydım`, `araç kullandım`, `kendi arabamla/aracımla` | — |
| 10 | `uyanik` | `telefonla konuş`, `film/dizi/TV izle`, `kitap oku`, `dışarı çık`, `markete/işe/okula/bankaya git`, `yakıt al`, `net gör` | — |
| 11 | `kol_saglam` | `yumruk at`, `ağır eşya taşı`, `bavul taşı`, `kaldırdım` | — |
| 12 | `yuzebilir` | `denizde yüzdüm`, `havuzda yüzdüm`, `yüzerek geçtim` | — |
| 13 | `kamera_calisir` | `kamerada net görün`, `kamera görüntüsünde var`, `kamera kaydını izle/gör` | — |
| 14 | `temas` | `parmak izi/DNA/avuç/kan/biyolojik iz tespit`, `kasayı/kutuyu/kapıyı/zarfı/çantayı ben açtım` | — |
| 15 | `kumar` | `iddaa/bahis/rulet/poker/slot oyna`, `kumarhanede`, `casinoda` | — |
| 16 | `alkol` | `şarap/bira/rakı/viski/votka/şampanya iç`, `kadeh şarap/rakı/viski`, `şişe bira` | — |
| 17 | `kap_acik` | `içindeki`, `içinden al/çıkar`, `içini say/aç`, `bardak doldur`, `şişeden iç` | — |
| 18 | `yurt_disi` | `berlin`, `paris`, `londra`, `roma`, `viyana`, `amsterdam`, `münih`, `new york`, `moskova`, `atina`, `almanya`, `fransa`, `ingiltere`, `italya`, `ispanya`, `hollanda`, `amerika`, `yunanistan`, `bulgaristan`, `rusya` | `almanya/fransa/ingiltere/amerika`: `'dan geldi / 'dan aradı` |
| 19 | `arac_kullanilabilir` | `kendi aracımla/arabamla`, `arabamla git/çık`, `selektör yap`, `far yak`, `kontak çevir`, `direksiyona geç` | — |
| 20 | `banka_hesabi` | `maaş/banka hesabımdan`, `hesabımdan havale/eft/para/ödeme` | — |
| 21 | `tablet_acik` | `tabletimden`, `tabletten film/video/not/oyun/ders` | — |
| 22 | `bilgisayar_acik` | `bilgisayarımdan`, `laptopumdan`, `bilgisayardan film/oyun/çalış` | — |
| 23 | `kart_kullanimi` | `kredi/banka kartımla`, `kartımla/kartla öde/ödeme`, `kartımla çek`, `kredi kartıyla öde/ödeme` | — |
| 24 | `kardes_var` *(v2.3)* | `kardeşimle`, `abimle`, `ağabeyimle`, `ablamla`, `kız kardeşimle`, `erkek kardeşimle` | — |
| 25 | `evli` *(v2.3)* | `eşimle`, `karımla`, `kocamla`, `eşimi`, `karımı`, `kocamı` | — |
| 26 | `mikrofon_acik` *(v2.4.2)* | `sesli yanıtla`, `sesli cevapla`, `mikrofondan konuş` | — |
| 27 | `yakit_bitti` *(v2.4.2)* | `benzini bitti`, `yakıtı bitti`, `mazotu bitti` | — |
| 28 | `gecikti` *(v2.4.2)* | `saat geç indi`, `rötar yaptı`, `geç indiği için` | — |
| 29 | `yagmur` *(v2.4.2)* | `sırılsıklam döndüm`, `sırılsıklam oldum`, `şemsiyem kırıldı` | — |
| 30 | `tuz` *(v2.4.2)* | `tuzu fazla kaçırdım`, `çok tuzlu oldu` | — |
| 31 | `pasaport_gecerli` *(v2.4.2)* | `bu pasaportla yurt dışına`, `pasaportla yurt dışına çıktım` | — |

---

# EK-D: KURUMSAL KULLANICI EL KİTABI, CLI KOMUT REFERANSI VE SORUN GİDERME

## D.1. Son Kullanıcı Hızlı Başlangıç Rehberi (Windows `.exe`)

1. **Dosyaları Doğrula ve Aç:** `SorusturmaCeliskiTespiti.exe` ve `SorusturmaCeliskiTespiti.exe.sha256` dosyalarını aynı klasöre kopyalayın. BT birimi SHA-256 doğrulamasını yaptıktan sonra `.exe` dosyasına çift tıklayın. Python, pip veya yönetici izni gerekmez.
2. **Yerel Arayüz Açılışı:** Siyah bilgi penceresi açılır ve tarayıcınız otomatik olarak `http://127.0.0.1:8765` (doluysa sonraki boş yerel port) adresine yönlendirilir. **Bu pencereyi analiz bitene kadar kapatmayın.**
3. **Tutanak Yükleme:** `.txt`, `.docx`, UYAP `.udf` veya metin katmanlı `.pdf` dosyalarını sürükleyip bırakın ya da doğrudan metin alanına yapıştırın. Birden fazla dosya aynı anda yüklenebilir.
4. **KVKK Maskeleme Ayarları:** *KVKK Maskele* kutusu varsayılan açıktır. Gerekirse *Kişi adları* alanına virgülle ayırarak maskelemek istediğiniz ad/soyadları yazın (`Ahmet Yılmaz, Selim Demir`); metin içinde `[KİŞİ]` olarak gizlenir.
5. **Analiz ve İnceleme:** *ANALİZ ET* düğmesine basın. Sonuçlar 3 sınıflı özet bandında (*Güçlü Çelişki*, *İnceleme Gerekli*, *Tutarlı*) ve 5 kategoride (*Delil↔İfade*, *Tanık↔Şüpheli*, *Çapraz*, *Kendi-İçi*, *Risk*) gösterilir.
6. **Kart Etkileşimi ve Notlama:** Herhangi bir bulgu kartına tıkladığınızda sol panelde ilgili kaynak cümle vurgulanır. Kartları *Önemli*, *İncelendi* veya *Çelişki Değil* olarak işaretleyebilir ve kendi soruşturmacı notunuzu ekleyebilirsiniz.
7. **Ek İfade ve Vaka Sürekliliği (`YENİ` Rozeti):** Çalışmayı *Vaka Kaydet (`.json`)* ile saklayın. Günler sonra aynı dosyaya ek ifade geldiğinde önceki `.json` dosyasını yükleyip yeni metni ekleyerek analizi yenileyin; önceki notlarınız korunur, yalnız yeni çıkan tutarsızlıklar `YENİ` rozetiyle öne çıkar.
8. **Rapor Alma:** *HTML RAPOR AL* düğmesiyle tek başına açılabilen ve tarayıcıdan PDF olarak yazdırılabilen rapor dosyasını yerel diskinize kaydedin.

## D.2. Komut Satırı Arayüzü (`calistir.py`) Tam Parametre Referansı

| Bayrak / Parametre | Varsayılan | Açıklama ve Kullanım Notu |
|---|---|---|
| `[dosya1 dosya2 ...]` | `ornek_ifade.txt` | Desteklenen uzantılar: `.txt`, `.docx`, `.udf`, `.pdf`. Eski `.doc` veya `.json` Türkçe hata ile reddedilir (`exit 1`). |
| `--maskesiz` | Kapalı (maske açık) | Otomatik 8 kategorili kişisel veri maskelemesini kapatır. Yalnız anonimleştirilmiş test verilerinde kullanılmalıdır. |
| `--kisi "Ad1,Ad2"` | Boş | Belirtilen kişi adlarını metin boyunca `[KİŞİ]` olarak maskeler. |
| `--html rapor.html` | Yok | Tek başına açılabilir, yazdırılabilir HTML çalışma raporu üretir. |
| `--json sonuc.json` | Yok | Yapılandırılmış JSON analiz çıktısını kaydeder. |
| `--ai-yerel` | Kapalı | Çevrimdışı yerel LLM sunucusu (Ollama / LM Studio / `localhost`) kullanır; dış ağa çıkmaz. |
| `--ai-nli` | Kapalı | Çevrimdışı `mDeBERTa-v3` NLI cross-encoder katmanını açar (opsiyonel `torch`/`transformers`). |
| `--ai-nli-capraz` | Kapalı | `--ai-nli` ile birlikte kontrollü çapraz konuşmacı (Delil/Tanık↔Şüpheli) taramasını etkinleştirir. |
| `--berturk` | Kapalı | Çevrimdışı BERTurk ile riskli/masum referans örneği kosinüs benzerlik karşılaştırması yapar. |
| `--bilge` | Kapalı | Çevrimdışı BİLGE Embedding 1B ile son ifadeye konu bakımından benzer satırları listeler. |
| `--ai-model <ad>` | `gemma3:4b` | Yerel LLM veya NLI model adını belirler (ör. `qwen2.5:7b`). |
| `--ai-url <url>` | `http://127.0.0.1:11434` | Yalnız loopback adreslerine (`127.0.0.1`, `localhost`, `::1`) izin verir; harici URL reddedilir. |
| `--ai-min-guc <seviye>` | `orta` | AI bulgu filtresi: `yüksek` \| `orta` \| `düşük`. |
| `--nli-esik <float>` | `0.70` | NLI orta çelişki olasılık eşiği (`0.0` – `1.0` arası sayısal değer). |
| `--nli-min-yon <float>` | `0.40` | NLI zayıf yön minimum çelişki eşiği (`0.0` – `1.0` arası sayısal değer). |
| `--help`, `-h`, `/?` | — | Yardım metnini ve tüm seçenekleri ekrana yazar. |

> **Örnek CLI Kullanımı:** `python calistir.py delil.pdf tanik.udf supheli.docx --kisi "Ahmet Yılmaz" --html vaka_raporu.html --json vaka_cikti.json`

## D.3. Sunucu Başlatma ve Port Seçenekleri (`arayuz.py`)

- `python arayuz.py` → Varsayılan `8765` portunda (doluysa sonraki 20 porttan ilk boş olanda) başlatır ve tarayıcıyı açar.
- `python arayuz.py --port 9000` → Belirtilen portu (`1`–`65535`) kullanır. Eksik, sayısal olmayan (`abc`) veya aralık dışı değerlerde v2.3'ten itibaren anlaşılır Türkçe hata mesajıyla çıkış yapar.
- `python arayuz.py --no-browser` → Otomatik tarayıcı açmadan yalnızca yerel API/web sunucusunu başlatır (otomatik test ve BT kontrolleri için idealdir).

## D.4. Sık Karşılaşılan Hata / Uyarı Mesajları ve Çözüm Tablosu

| Görülen Mesaj / Durum | Olası Neden | Doğru Çözüm Adımı |
|---|---|---|
| `Windows SmartScreen / EDR uyarısı` | Tek dosya `.exe` henüz kurum sertifikasıyla imzalanmamıştır | `Get-FileHash` ile `.sha256` özetini doğrulayın; BT beyaz listesine ekletin veya `Baslat.bat` kullanın |
| `Eski Word (.doc) biçiminde` | `.doc` ikili (binary) eski Word biçimidir | Dosyayı Word'de açıp *Farklı Kaydet → `.docx`* seçin ve yeniden yükleyin |
| `Taranmış görüntü PDF uyarısı` | PDF içinde metin katmanı yerine yalnız taranmış resim vardır | Belgeyi kurumsal OCR aracıyla metin katmanlı PDF veya `.txt`/`.docx`'e çevirin |
| `İstek çok büyük (> 60 MB)` | Tek yükleme toplam boyutu güvenlik sınırını aşmıştır | Dosyaları bölün veya gereksiz yüksek çözünürlüklü ekleri ayıklayın |
| `Geçersiz port numarası` | `--port` parametresine tam sayı olmayan veya `1..65535` dışı değer verilmiştir | `--port 8765` biçiminde geçerli bir yerel port numarası girin |
| `BERTurk / BİLGE kutusu pasif` | Opsiyonel `torch` veya yerel model önbelleği kurulu değildir | Saf Python çekirdeği eksiksiz çalışır; istenirse hazırlık PC'sinden önbelleği `KURUMSAL_DAGITIM.md` adımlarıyla taşıyın |
| `Loopback dışı URL reddedildi` | Yerel LLM URL alanına harici internet adresi girilmiştir | Gizlilik gereği yalnız `http://127.0.0.1:...` veya `http://localhost:...` kullanılabilir |

---

# EK-E: VERİ GÜVENLİĞİ, KVKK/CMK UYUM DENETİM LİSTESİ VE BT ONAY FORMU

Kurumsal dağıtım öncesinde Bilgi Teknolojileri, Bilgi Güvenliği ve Hukuk/Pilot Koordinasyon sorumlularının aşağıdaki maddeleri doğrulayarak kayıt altına alması önerilir:

| # | Denetim Maddesi | Doğrulama Yöntemi | Beklenen Sonuç | Onay |
|---:|---|---|---|---|
| 1 | **Çalıştırılabilir Dosya Bütünlüğü** | `Get-FileHash .\SorusturmaCeliskiTespiti.exe -Algorithm SHA256` & `kur.ps1` | `.sha256` dosyasıyla birebir eşleşme (**`0a13f202...8e34`**) | ☑ |
| 2 | **Dış Ağ Bağlantısı Yokluğu** | `netstat -ano` ve güvenlik duvarı log kontrolü | Yalnız `127.0.0.1:<port>` dinleme; 0 giden internet paketi | ☐ |
| 3 | **Bulut LLM Kodu Bulunmaması** | `calistir.py --ai` denemesi ve kod denetimi | `--ai` bayrağı açık Türkçe hata ile reddedilir | ☐ |
| 4 | **Varsayılan KVKK Maskeleme** | Örnek TCKN/IBAN/plaka içeren test dosyası | Tüm 8 kategori analiz öncesi maskelenir ve sayaç gösterilir | ☐ |
| 5 | **Yorum Satırı Maske Hijyeni** | `#` yorumunda örnek plaka/TCKN bulunan dosya | Yorum verileri maske sayacına karışmaz (`# Tarih:` korunur) | ☐ |
| 6 | **Hukuki Feragat & Olasılık Yasağı** | Web UI başlığı ve indirilen HTML raporu | Sabit `UYARI_NOTU` görünür; yüzde/`yalan olasılığı` yoktur | ☐ |
| 7 | **Opsiyonel AI Çevrimdışı Kilit** | `HF_HUB_OFFLINE=1` + `local_files_only=True` | İnternet kablosu çekiliyken çekirdek ve önbellekli modeller çalışır | ☐ |
| 8 | **BİLGE Özel Kod Doğrulaması** | `yerel_nlp.py` sabit `KOD_SHA` kontrolü | Değiştirilmiş/bozuk model kodu çalıştırılmaz | ☐ |
| 9 | **Yerel Veri Saklama Disiplini** | Vaka `.json` ve HTML rapor kayıt yeri kontrolü | Dosyalar yalnız yetkili kullanıcının yerel şifreli klasöründedir | ☐ |
| 10 | **SmartScreen / EDR Beyaz Liste** | Kurumsal antivirüs taraması & politika kaydı | Temiz rapor ve kurumsal çalıştırma izni | ☐ |
| 11 | **Otomatik Test Kapısı** | `python -m unittest discover -p "testler*.py"` | **`436/436` OK** (0 hata, 0 atlama) | ☑ |
| 12 | **Gerçek Veri İzolasyonu (Depo)** | Git deposu içerik kontrolü | Depoda 0 gerçek ifade, TCKN, ad, plaka veya IBAN | ☑ |
| 13 | **Web/API & Arşiv Bomba Güvenliği (`v2.4.1`)** | `testler_arayuz.py` (`8/8 OK`) | CSRF `X-CSRF-Token`, loopback `Host`/`Origin`, `CSP`/`DENY`/`nosniff`, `25 MB` istek, `20 MB` ZIP / `10-40 MB` PDF bomba sınırları | ☑ |

---

# EK-F: BİLİNEN SINIRLAR (`LIMITATIONS.md`) VE 2. ETİKETLEYİCİ SAHA REHBERİ

## F.1. Şeffaf Teknik ve Ölçüm Sınırları (Dürüstlük İlkesi)

Sistemin güvenilirliği, ne yapabildiği kadar **ne yapamadığını** açıkça beyan etmesine dayanır:

1. **Yalan Dedektörü / Dolandırıcılık Tespit Aracı Değildir:** Olası tutarsızlık yalan anlamına gelmez; insanlar yanlış hatırlayabilir, sözünü düzeltebilir. *"Eşleşme gücü"* (`YÜKSEK/ORTA/DÜŞÜK`) kalibre edilmiş bir olasılık değildir ve yüzde olarak okunamaz.
2. **Açık Dünya Bilgisi:** Kural motoru eş anlamlılar, `anlam_kurallari.py` (20 kural) ve `bilgi_tabani.json` (33 durum / 31 ön koşul) ile güçlendirilmiştir; ancak tamamen beklenmedik ifadelerle kurulan örtük çelişkiler yalnızca kuralla kaçabilir.
3. **Yerel LLM (`--ai-yerel`) Parçalama Sınırı:** Uzun metinler örtüşmeli `60` satır / `9000` karakter parçalara bölünür. Çok uzak iki parça (ör. 1. satır ↔ 150. satır) arasındaki örtük ilişki LLM penceresinde kaçabilir; kural motoru tüm belgeyi birlikte taramayı sürdürür.
4. **NLI Cross-Encoder (`--ai-nli`) Aday Tavanı:** 40+ satırlı dosyalarda `O(N²)` patlamasını önleyen ters-indeks aday seçici (`400` çift) dışında kalan ve ortak terim taşımayan uzak çiftler NLI'ye girmeyebilir.
5. **Zamir Çözümleme Penceresi:** `zamir_coz()` aynı konuşmacının son **2 cümlelik** penceresinde çalışır. Gerçekten belirsiz tekil zamirler yanlış bağlanmaz ve şeffaf **Belirsiz Zamir Uyarıları** olarak raporlanır.
6. **Görüntü PDF ve Yazıyla Numaralar:** Taranmış resim PDF'ler dahili OCR içermez; yazıyla söylenen numaralar (*"sıfır beş yüz elli beş..."*) ve serbest lakaplar otomatik maskelenmez.
7. **Tarihsiz Göreli İfadeler:** `# Tarih:` veya UYAP `İfade Tarihi:` yoksa `"dün"` ile `"pazartesi"` kesin takvim eşleştirmesine bağlanamaz.
8. **Kurgusal Ölçüm Uyarısı:** Tüm `v1`–`v8`, `pilot_v12` ve `risk v1`–`v6` setleri kurgusaldır ve geliştirme sırasında görülmüş setlerdir. **Gerçek soruşturma dosyalarındaki performans ve bağımsız 2. etiketleyici uyumu (`kappa.py`) saha pilotunda ayrıca ölçülmelidir.**

## F.2. Risk Kategorileri Referans Tablosu (`risk.py` — İkincil Katman)

| Kategori | Örnek Tetikleyici Kalıplar | Yanlış Alarm Koruması (Kalkan) |
|---|---|---|
| **Acele Ettirme** | *"hemen şimdi"*, *"derhal"*, *"vaktiniz yok"*, *"dakikalar içinde"* | *"Acil servise gittik."* gibi masum sağlık/günlük acil tamlamaları |
| **Gizlilik İsteme** | *"kimseye söylemeyin"*, *"eşinize bile bahsetmeyin"*, *"aramızda kalsın"* | *"Sürpriz bozulmasın"* gibi masum bağlamlar |
| **Güven Telkini** | *"size özel işlem"*, *"endişelenmeyin paranız güvende"*, *"sistemimiz onaylı"* | Nötr bilgilendirme cümleleri |
| **Korkutma / Baskı** | *"hesabınız bloke olacak"*, *"savcılık/polis devreye girecek"*, *"hakkınızda işlem"* | Resmi prosedür anlatımı veya konuşmacının kendi şikâyeti |
| **Para / Şifre / Kod** | *"SMS kodunu iletin"*, *"şifrenizi söyleyin"*, *"güvenli hesaba aktarın"* | *"Bankanız asla şifre istemez"* (koruyucu uyarı), *"Kirayı EFT yaptım"* (`kendi_eylemi_mi`), *"Hesabıma [IBAN] para gelmedi"* (`kendi_hesap_gecmis`) |

## F.3. Bağımsız 2. Etiketleyici Saha Doğrulama Kontrol Listesi

1. **Etiketleme Paketinin Hazırlanması:** Geliştirici `python etiketleme_kiti.py` çalıştırarak yazar etiketlerinden arındırılmış `etiketleme_paketi.zip` dosyasını oluşturur.
2. **Bağımsızlık İlkesi:** 2. etiketleyici geliştirme ekibi dışından seçilir; sistemin çıktısını veya geliştiricinin etiketlerini görmeden çalışır.
3. **Sınıf Tanımları:** Her cümle çifti yalnız üç sınıftan biriyle işaretlenir: `celiski`, `tutarli` veya `baglam_yetersiz`.
4. **Uyum Hesabı ve Karar Kapısı:** `python kappa.py etiket_1.csv etiket_2.csv` çıktısında `κ ≥ 0,60` sağlanırsa kör `v9` seti sabitlenir ve kural/NLI eşik kalibrasyonu onaylanır.
5. **Anlaşmazlık Kaydı:** `κ < 0,60` çıkarsa her anlaşmazlık çifti not edilir, `ETIKETLEME_KILAVUZU.md` netleştirilir ve yeni bir kör alt setle ölçüm tekrarlanır.

---

# EK-G: GELECEK MİMARİ, ÖLÇEKLEME VE KURUMSAL EVRİM PLANI (`v2.4` – `v3.0`)

## G.1. Büyük Dosya Ölçekleme Stratejisi (500 → 2.000+ Satır)

v2.2'de tamamlanan 4 katmanlı `lru_cache` + alt-dize ön filtre optimizasyonuyla 500 satırlık çok rollü dosya **22,79 sn → 2,79 sn (~8,2x hızlanma)** seviyesine indirilmiştir. Daha büyük dava dosyalarına (`2.000+` satır) ölçeklenirken izlenecek mühendislik yol haritası:

| Ölçek Bandı | Beklenen Mevcut Darboğaz | Önerilen Teknik İyileştirme | Hedef Süre |
|---|---|---|---|
| **100 satır** | Yok (anlık) | Mevcut önbellekli boru hattı korunur | **< 0,2 sn** |
| **500 satır** | Yok (`cProfile` doğrulandı) | Mevcut `lru_cache` + `_metin_bul` ön filtresi | **~2,8 sn** |
| **1.000 satır** | Çapraz çift karşılaştırma `O(N²)` | Tarih/kişi/konu bloklamalı (blocking) ön aday seçici | **< 6,0 sn** |
| **2.000+ satır** | Bellek + tek iş parçacıklı tarama | Dosya/konuşmacı bazlı kademeli analiz ve ilerleme bildirimi (`SSE`/polling) | **< 15,0 sn** |

## G.2. Modüler Eklenti Sözleşmesi ve Yeni AI Değerlendirme Kriterleri

İlerleyen sürümlerde (v2.4–v3.0) yeni çevrimdışı Türkçe 8B–14B yerel LLM veya gömme modelleri eklendiğinde aşağıdaki 5 zorunlu kabul kriteri uygulanacaktır:

1. **Tam Çevrimdışı ve Loopback Garantisi:** Model yalnızca `127.0.0.1` / `localhost` / `::1` veya `local_files_only=True` ile çalışır; dış ağ çağrısı yapması durumunda reddedilir.
2. **Tedarik Zinciri Bütünlüğü:** Özel Python model kodu içeren ağırlıklarda (`trust_remote_code=True`), `yerel_nlp.py` içindeki `KOD_SHA` deseni gibi sabit **SHA-256** doğrulaması zorunludur.
3. **Kör Sette Yanlış Alarm Kısıtı:** Yeni model kalkanlı mimari altında `v1`–`v8`, `pilot_v12` ve gelecekteki kör `v9` setinde **0 yanlış alarm** (veya mevcut modelden daha iyi F1 / kesinlik dengesi) üretmeden varsayılan yapılmaz.
4. **Sıfır Çekirdek Bağımlılığı:** Opsiyonel paketler (`torch`, `transformers`, `sentencepiece`) `sorusturma_celiski.spec` hariç tutma listesinde kalmaya devam eder; taşınabilir `.exe` boyutu küçük (~8–12 MB) korunur.
5. **Belge Tekilleştirme & Çoklu Vaka Kıyaslama (v2.4):** Aynı tutanağın hem `.pdf` hem `.docx` kopyasının yanlışlıkla iki kez yüklenmesini algılayan parmak izi/benzerlik uyarısı ve gelişmiş UYAP üst bilgi varyantları öncelikli sıradadır.

## G.3. Uzun Vadeli Bakım ve Devir Teslim İlkeleri

- **Tek Kaynak Gerçeği:** Kod `C:\Users\MSİ\Projeler\celiski_projesi`, mimari/analiz kararları `Beynim/🏰 300-Projects/celiski-risk-tespiti/` altında tutulur.
- **Test-Önce (TDD) Disiplini:** Sahadan gelen her yeni kalıp önce kırmızı birim testine dönüştürülür; ardından kural eklenir ve tüm `435+` test + `kabul_denemesi.py` yeşile çekilir.
- **Sürüm Paketleme Riti:** Her kararlı sürümde `paketle_exe.bat` ile yeni `.exe` ve `.sha256` üretilir, `KURUMSAL_DAGITIM.md` ve bu Sistem Analizi PDF'i eşzamanlı güncellenir.
- **Onaylı Paylaşım:** Özel GitHub deposuna (`sorusturma-celiski-tespiti.git`) push işlemleri yalnızca proje sahibinin (Musti) açık onayıyla gerçekleştirilir.
