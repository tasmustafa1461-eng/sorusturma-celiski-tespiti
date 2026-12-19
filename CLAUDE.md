# CLAUDE.md: Çelişki ve Risk Tespiti

Bu dosya projede çalışacak yapay zekâ ve insanlar için çalışma kurallarını, yapılanları ve
yapılacakları özetler. Ayrıntılı sayılar `README.md` ve `olcumler/` klasöründedir.

## Proje nedir

Türkçe konuşma dökümlerinde **olası tutarsızlıkları** ve **riskli ifade kalıplarını**
gerekçeleriyle işaretleyen, insan incelemesine yardımcı, kural tabanlı bir prototip. Saf Python,
ek kütüphane yok. Kaynak belge: `Celiski_ve_Risk_Tespiti_v0.1_ekler.pdf`.

## Değişmez kurallar

- **Yalan ya da dolandırıcılık tespit ettiği söylenmez.** Çıktı delil değildir, karar insana aittir.
- **Ölçülmeyen başarı iddia edilmez.** README'ye ve rapora yalnız `degerlendir.py` çıktısındaki
  sayılar yazılır; her sayının yanında komutu bulunur.
- **Gerçek kişisel veri yok (KVKK).** Depoya gerçek ad, IBAN, telefon, TC kimlik no eklenmez. Bütün
  veri kurgusaldır.
- **Herkese açık bir "döküm yapıştır" sitesi yapılmaz.** Araç %100 yerelde çalışır, dış ağa
  bağlanmaz. İsteğe bağlı anlamsal katman (`--ai-yerel`) yalnızca yerel geri döngü adreslerine
  (`127.0.0.1`, `localhost`, `::1`) bağlanır; bulut sağlayıcılar kodda kapalıdır.
- **Yol haritasının sırası değiştirilmez** (aşağıda). Kullanıcı açıkça seçmedikçe araya iş sokulmaz.
- **"Eşleşme gücü" (yüksek/orta/düşük) olasılık değildir;** yüzde olarak sunulmaz.
- **Depo özeldir.** Uzak depo: Musti'nin özel GitHub deposu
  (`https://github.com/tasmustafa1461-eng/sorusturma-celiski-tespiti.git`). Push yalnız Musti
  onayıyla yapılır; depo hiçbir zaman herkese açık yapılmaz.
- Proje Musti'nin bilgisayarında `C:\Users\MSİ\Projeler\celiski_projesi` klasöründedir. Notlar ve
  kararlar Obsidian kasasında (`Beynim/🏰 300-Projects/celiski-risk-tespiti/`), kod burada tutulur.

## Ölçüm disiplini (en önemli bölüm)

1. Kural değiştirmeden **önce** yeni bir test seti yaz ve commit'le. Sonra kabul testlerini yaz,
   en son kuralları değiştir. Sıra git geçmişinde görünmelidir.
2. Bir test setinin hata listesine bakarak kural değiştirildiyse o set artık **"görülmüş"**
   sayılır ve bir daha "görülmemiş veri" sonucu olarak raporlanmaz.
3. Bugünkü durum:
   - `veri/celiski_veri_v1.csv`, `veri/risk_veri_v1.csv`: geliştirme seti.
   - `veri/*_test_v2.csv`: görülmüş (v0.1.2 düzeltmeleri bunun hatalarından çıkarıldı).
   - `veri/*_test_v3.csv`: görülmüş (v0.1.2'yi ölçtü; v0.1.3 düzeltmeleri bunun hatalarından çıkarıldı).
   - `veri/*_test_v4.csv`: görülmüş (v0.1.3'ü ölçtü; hata listesi okundu).
   - `veri/celiski_test_v5.csv`: görülmüş (v0.1.4'ü ölçtü; hata listesi okundu). Risk v5 yok.
   - **Bir sonraki sürümü ölçmek için yeni veri gerekir**, tercihen başka bir kişinin yazdığı ya
     da etiketlediği.
4. Veriyi ve kuralları aynı yazar (yapay zekâ) yazdı; ölçüm bağımsız değildir. Bu kısıt her
   raporda açıkça yazılır.
5. Yeni sürümden sonra hata listeleri eski sürümle karşılaştırılır; yeni hata (gerileme) varsa
   raporlanır.
6. Etiket tanımları: `veri/ETIKETLEME_KILAVUZU.md`. `baglam_yetersiz` ikili skora girmez, ayrı
   raporlanır.

## Çalıştırma

Bu bilgisayarda `python` komutu doğrudan çalışır (Python 3.12). `py` başlatıcısı çalışmaz.

Türkçe çıktı için PowerShell'de `$env:PYTHONIOENCODING='utf-8'`, Git Bash'te
`PYTHONIOENCODING=utf-8` ayarlanır.

```
python calistir.py [dosya] [--maskesiz] [--ai-yerel] [--ai-model gemma3:4b] [--ai-url ...] [--ai-min-guc orta]
python arayuz.py [--port 8765] [--no-browser]               # yerel web çalışma tezgâhı (127.0.0.1)
python degerlendir.py                                       # geliştirme setinde ölçüm (çelişki + risk)
python degerlendir.py veri/celiski_test_v5.csv              # yalnız kural motoru ölçümü
python degerlendir.py veri/celiski_test_v5.csv --ai-yerel   # kural + çevrimdışı yerel LLM hibrit ölçümü
python degerlendir.py --risk veri/risk_test_v4.csv
python -m unittest discover -p "testler*.py"                # tüm birim testleri
python kabul_denemesi.py                                    # belge 7. bölüm tablosu (0 kırmızı beklenir)
python rapor_olustur.py --pdf                               # sürüm raporu üretimi
python etiketleme_kiti.py olustur | karsilastir <csv>       # ikinci etiketleyici ve kappa
python etiketleme_kiti.py paket                             # etiketleme/etiketleme_paketi.zip (ikinci kişiye)
python etiketleme_kiti.py kontrol <csv>                     # geri gelen yeni veriyi denetle
```

Depo yerel git'tir (`core.autocrlf false`). Etiketler: `v0.1.1`, `v0.1.2`, `v0.1.3`, `v0.1.4`. PDF'ler ve zip gitignore'dadır.

## Dosya haritası

| Dosya | Görevi |
|---|---|
| `celiski.py`, `capraz_analiz.py`, `anlam_kurallari.py`, `mantik.py`, `bilgi_tabani.json` | İddia çıkarma, çapraz/delil/tanık-şüpheli çelişkileri ve sembolik kurallar |
| `morfoloji.py` | Sözlüksüz fiil çözümleyici ve kök anahtarı |
| `zaman.py` | Zaman ifadeleri, göreli tarih sabitleme ve karşılaştırma anahtarı |
| `risk.py` | Riskli kalıplar, koruyucu uyarı, kendi eylemi kuralı |
| `anlamsal.py` | %100 çevrimdışı yerel LLM istemcisi (Ollama / OpenAI-uyumlu localhost, `num_ctx`, örtüşmeli parçalama) |
| `boru_hatti.py`, `sorusturma_ek.py` | Ortak analiz boru hattı, kural↔AI tekilleştirme, zamir çözümleme, takip sorusu, ifade farkı, zaman boşluğu, varlık özeti |
| `on_isleme.py` | Dosya okuma (`.txt` UTF-16/UTF-8/cp1254, `.docx`, UYAP `.udf`, `.pdf`), UYAP `SORULDU/CEVABEN`, cümle bölme |
| `sorusturma_celiski.spec`, `paketle_exe.bat` | Taşınabilir tek dosya Windows `.exe` paketleyici (PyInstaller) |
| `calistir.py`, `arayuz.py`, `web/index.html`, `rapor_html.py` | CLI, yerel `127.0.0.1` web arayüzü ve yazdırılabilir HTML rapor |
| `cizelge.py`, `duzeltme.py`, `maskeleme.py` | Zaman çizelgesi, düzeltme etiketi, kişisel veri maskeleme |
| `degerlendir.py`, `kappa.py`, `etiketleme_kiti.py` | Kural + `--ai-yerel` hibrit ölçüm, etiketleyiciler arası uyum |
| `testler*.py`, `kabul_denemesi.py` | Birim ve kabul testleri |
| `rapor_olustur.py` | Sürüm raporu (önceki sürümün sayılarını `olcumler/` kayıtlarından okur; `ONCEKI`) |
| `veri/`, `olcumler/`, `rapor/`, `etiketleme/` | Veri, kayıtlı ölçüm çıktıları, raporlar, boş etiketleme sayfası |
| `etiketleme/paket/` | İkinci kişi için yönerge (`BENI_OKU.txt`) ve boş yeni veri şablonları |

## Yapılanlar

### v0.1.1 (2026-11-27), etiket `v0.1.1`

- Belgenin 7. bölümündeki 9 adımlık plan ve 8. bölüm (büyük harfli IBAN, kendini düzeltme
  etiketi, kişisel veri maskeleme) uygulandı. Önce kabul testleri yazıldı (v0.1'de 26/39 kırmızı).
- Zaman: iki zaman da belliyse yalnız eşitler karşılaştırılır; yazıyla saat, hafta/ay/yıl, yan
  cümle düzeyinde zaman.
- Soru, tahmin ve tırnak içi söz iddia sayılmaz. Geçmiş/gelecek ve kişi eki ayrıldı. "O" öznesi
  atlanır. Tamlama ("Ali'nin kardeşi") tek başına "Ali" sayılmaz. Dar inkâr elenir.
- Risk modülü kelime (token) eşleşmesine geçti; ı/i katlama, "değil/yok", koruyucu uyarı ayrımı.
- Okuma: konuşmacı adı büyük/küçük harf duyarsız, kısaltmalarda bölünmez, atlanan satır ve
  kodlama uyarısı.
- Veri v1 (112 çift, 53 risk cümlesi), etiketleme kılavuzu, yeni `degerlendir.py`.
- Test seti v2 kurallar dondurulduktan sonra yazıldı. İkinci etiketleyici kiti (212 çift) hazırlandı.
- Sonuç: yanlış alarm geliştirmede 18 → 0, v2'de 10 → 0. Duyarlılık artmadı. Risk F1'i
  geliştirmede %82, v2'de %29 (kalıp listesi geliştirme setine fazla uymuş).

### v0.1.2 (2026-11-27), etiket `v0.1.2`

- Önce test seti v3 yazılıp commit'lendi, sonra `testler_v012.py` (v0.1.1'de 14/23 kırmızı),
  en son kurallar değişti.
- Evrensel inkâr ("kimse, hiçbir yer/şey") olumsuz iddiada her olumlu bağlamı kapsar.
- Geniş zaman zarfları ("yıllardır, uzun zamandır, hiçbir zaman") bağlam sayılmaz, zaman devralmaz.
- Yönlü zaman: olumsuzun zamanı olumluyu kapsıyorsa karşılaştırılır (güç en fazla "orta").
- Yeterlilik eki: "bulamadım" olumsuz, "bulabildim" olumlu.
- Risk: konuşmacı kendi eylemini anlatıyorsa (son kelime 1. kişi fiil, hitap/istek yok) kalıplar
  puan vermez.
- Sonuç (v3): çelişki duyarlılığı %33,3 → %43,9, F1 %50,0 → %61,0, doğruluk %65,6 (taban
  %61,3), yanlış alarm 0. Risk yanlış alarmı 8 → 3, duyarlılık %28 (değişmedi). Üç sette yeni
  hata yok. #72 gerilemesi sürüyor.
- Bilerek yapılmayanlar: kök listesini büyütmek (v3'ü şişirirdi), yer ↔ eylem kuralı
  ("kafedeydim" / "kafeye gitmedim"), "olay günü" zamanı.
- Ayrıntı: `olcumler/BULGULAR_v0.1.2.md`.

### v0.1.3 (2026-11-27), etiket `v0.1.3` (kullanıcının seçimiyle araya girdi)

- Önce test seti v4 (100 çift, 50 risk) commit'lendi (`50e12e2`), sonra `testler_v013.py` (v0.1.2'de
  15/24 kırmızı, `8769017`), en son kurallar değişti.
- Hafta → gün kapsaması (`zaman.gun_kapsar`): "hafta sonu" ⊇ cumartesi/pazar, "hafta içi" ⊇
  pazartesi–cuma, "geçen hafta" ⊇ "geçen hafta salı". Yeni gün türleri: "hafta günü", "hafta kısmı".
- Geniş zarflı şimdiki olumsuz geçmiş olumluyu kapsar (`celiski.kip_uyumlu`); tekil süre zarfları
  ("gündür, aydır"); kısa süre yalnız dün/bugün.
- "henüz" geniş zarf; alıcı eşleşmesi `ALICI` ("size" = "hesabınıza") → #72 düzeldi.
- Risk: tuş adı istek değil (`tus_adlarini_ayikla`); koruyucu: "istemez/sormaz" tek başına, kart/CVV.
- Sonuç (v4): çelişki duyarlılığı %25,0 → %42,3, F1 %40,0 → %59,5, doğruluk %57,1 → %67,0 (taban
  %57,1), yanlış alarm 0. v3'te (görülmüş) duyarlılık %43,9 → %47,4. Risk yanlış alarmı v4 1 → 0,
  v3 3 → 0; duyarlılık değişmedi. Dört sette yeni hata yok.
- v4'te kalan 8 zamansal hatanın 8'i sözlükte olmayan fiil. Kök listesi bilerek büyütülmedi.
- Ayrıntı: `olcumler/BULGULAR_v0.1.3.md`.

### v0.1.4 (2026-11-27), etiket `v0.1.4` (kullanıcının seçimiyle araya girdi)

- Önce çelişki test seti v5 (100 çift) commit'lendi (`b749f31`), v0.1.3 ile ölçüldü (`d1e02a9`, yalnız
  özet okundu), sonra `testler_v014.py` (v0.1.3'te 11/19 kırmızı, `9fc6edb`), en son çözümleyici.
- `morfoloji.py`: gövde + [olumsuzluk / yeterlilik] + geçmiş/şimdiki/gelecek + kişi; birleşik geçmiş;
  kök anahtarı (son ünlü düşer, d → t). Ad/sıfat elemesi: ünsüz ve ünlü uyumu, "-ydı", sıfat ekleri,
  `ADLAR`. `celiski.eylem_ayrintili` önce çözümleyiciyi, sonra eski `KOKLER`'i dener.
- Sonuç (v5): duyarlılık %25,5 → %60,8, F1 %40,6 → %75,6, doğruluk %58,7 → %78,3 (taban %55,4), yanlış
  alarm 0. v4 (görülmüş) %42,3 → %57,7; v3 %47,4 → %56,1; v2 %42,1 → %45,6. Beş sette yeni hata yok.
  Risk değişmedi.
- v5'te kalan 2 zamansal hata morfoloji değil: bağlam kuralı ("erken uyudum" / "uyuyamadım") ve 4
  kelimelik bağlam penceresi. Ayrıntı: `olcumler/BULGULAR_v0.1.4.md`.

### v2.0 – v2.0.6 + Çevrimdışı Yerel LLM (2026-12, kullanıcının seçimiyle araya girdi)

- Soruşturma çalışma tezgâhı (`boru_hatti.py`, `arayuz.py`, `web/index.html`, `rapor_html.py`,
  `sorusturma_ek.py`): `.docx` ve UYAP `.udf` okuma, Delil↔İfade / Tanık↔Şüpheli / Çapraz ifade
  karşılaştırması, Ön↔Ek ifade farkı, zaman boşluğu, varlık özeti, zamir çözümleme, vaka kaydet/yükle.
- Türkçe dil incelikleri (v2.0.4–v2.0.6): kural motoru görülmüş setlerde `v1` %100.0, `v2` %54.4,
  `v3` %70.2, `v4` %69.2, `v5` %70.6 duyarlılığa ulaştı (tüm setlerde %100.0 kesinlik / 0 yanlış
  alarm; **v2–v5 görülmüş setlerdir, bağımsız yeni ölçüm yerine geçmez**).
- %100 çevrimdışı yerel LLM katmanı (`anlamsal.py`): saf Python (sıfır pip paketi), yalnız
  loopback (`127.0.0.1` / `localhost` / `::1`), Ollama (`/api/chat`, dinamik `num_ctx`) ve
  OpenAI-uyumlu yerel sunucular (`/v1/chat/completions`), örtüşmeli uzun tutanak parçalama,
  kural↔AI çift kart tekilleştirme (`ai_teyitli`), AI kart kimliği/takip sorusu ve
  `degerlendir.py --ai-yerel` hibrit ölçüm desteği. Bulut (`--ai` / Gemini) seçeneği gizlilik
  sınırı gereği tamamen kaldırıldı.
- **Canlı ölçüm notu:** Gerçek yerel Türkçe model (`gemma3:4b` / `qwen2.5:7b`) ile canlı hibrit
  ölçüm henüz tamamlanmadı; yerel LLM için başarı yüzdesi iddia edilmez.

## Yapılacaklar (öncelik sırasıyla)

1. **Canlı yerel LLM hibrit ölçümü ve eşik kalibrasyonu.** Ollama üzerinde `gemma3:4b` / `qwen2.5:7b`
   indirmesi tamamlandığında `python degerlendir.py veri/celiski_test_v5.csv --ai-yerel --ai-min-guc orta`
   ile gerçek kesinlik/duyarlılık ve yanlış alarm sayısı ölçülür.
2. **İkinci etiketleyici (bağımsız değerlendirmenin ön şartı).** Başka bir kişi
   `etiketleme/etiketleme_sayfasi.csv` dosyasını doldurur; `python etiketleme_kiti.py karsilastir <csv>`
   ile Cohen's kappa hesaplanır (hedef ≥ 0,6).
3. **Yeni görülmemiş veri (v6 / v0.2).** Başka kişilerden 150–300 yeni kurgusal çelişki çifti ve
   risk cümlesi. Gelen veri kural/prompt değiştirilmeden **önce** test seti olarak commit'lenir.
4. **v0.3: NumPy sınıflandırıcı** ve **v0.4: NLI-TR / PyTorch** (yeterli bağımsız veri toplandıktan
   sonra; kurallar gereği ölçülmemiş başarı iddia edilmez).

Her yeni sürümde: README tabloları ve `rapor_olustur.py` güncellenir, ölçüm çıktıları
`olcumler/vX_kurallari_<set>.txt` olarak kaydedilir, git etiketi atılır, temiz klonla yeniden
üretilebilirlik kontrol edilir.
