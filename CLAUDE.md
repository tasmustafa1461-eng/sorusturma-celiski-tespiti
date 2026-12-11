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
- **Herkese açık bir "döküm yapıştır" sitesi yapılmaz.** Araç yerelde çalışır, ağa bağlanmaz.
- **Yol haritasının sırası değiştirilmez** (aşağıda). Kullanıcı açıkça seçmedikçe araya iş sokulmaz.
- **"Eşleşme gücü" (yüksek/orta/düşük) olasılık değildir;** yüzde olarak sunulmaz.
- **Depo yereldir.** Şu an uzak depo (GitHub vb.) yok; push yapılmaz. Musti kendi özel deposunu
  açarsa bu satır güncellenir. Depo hiçbir zaman herkese açık yapılmaz.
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
python calistir.py [dosya] [--maskesiz]        # rapor (maskeleme varsayılan açık)
python degerlendir.py                          # geliştirme setinde ölçüm (çelişki + risk)
python degerlendir.py veri/celiski_test_v5.csv # bir çelişki setinde ölçüm
python degerlendir.py --risk veri/risk_test_v4.csv
python -m unittest testler testler_ekler testler_kabul testler_v012 testler_kit testler_v013 testler_v014
python kabul_denemesi.py                       # belge 7. bölüm tablosu (0 kırmızı beklenir)
python rapor_olustur.py --pdf                  # rapor/Celiski_ve_Risk_Tespiti_v0.1.4.{html,pdf}
python etiketleme_kiti.py olustur | karsilastir <csv>   # ikinci etiketleyici ve kappa
python etiketleme_kiti.py paket                 # etiketleme/etiketleme_paketi.zip (ikinci kişiye)
python etiketleme_kiti.py kontrol <csv>         # geri gelen yeni veriyi denetle (etiket, tekrar, kişisel veri)
                                                # not: yalnız şablon başlığını kabul eder; id/kategori sütunlu iç setleri değil
```

Depo yerel git'tir (`core.autocrlf false`). Etiketler: `v0.1.1`, `v0.1.2`, `v0.1.3`, `v0.1.4`. PDF'ler ve zip gitignore'dadır.

## Dosya haritası

| Dosya | Görevi |
|---|---|
| `celiski.py` | İddia çıkarma ve olası tutarsızlık kuralları |
| `morfoloji.py` | Sözlüksüz fiil çözümleyici ve kök anahtarı (v0.1.4) |
| `zaman.py` | Zaman ifadeleri ve karşılaştırma anahtarı |
| `risk.py` | Riskli kalıplar, koruyucu uyarı, kendi eylemi kuralı |
| `on_isleme.py` | Dosya okuma (UTF-8 / cp1254), cümle bölme, kelimeler |
| `calistir.py`, `cizelge.py`, `duzeltme.py`, `maskeleme.py` | Çıktı, zaman çizelgesi, düzeltme etiketi, maskeleme |
| `degerlendir.py`, `kappa.py`, `etiketleme_kiti.py` | Ölçüm, etiketleyiciler arası uyum |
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

## Yapılacaklar (öncelik sırasıyla)

1. **İkinci etiketleyici (v0.2'nin ön şartı).** Başka bir kişi `etiketleme/etiketleme_sayfasi.csv`
   dosyasını yapay zekânın etiketlerini görmeden doldurur. `python etiketleme_kiti.py karsilastir
   <csv>` ile Cohen's kappa hesaplanır. Kappa 0,6'nın altındaysa önce kılavuz düzeltilir. Bu adım
   kullanıcıya bağlıdır; yapay zekâ yapamaz. Gönderilecek paket hazır: `python etiketleme_kiti.py
   paket` (sayfa, kılavuz, yönerge, yeni veri şablonları).
2. **Yeni veri (v0.2).** Başka kişilerden 150–300 yeni çelişki çifti ve risk cümlesi. Hem yeni
   görülmemiş test seti, hem v0.3 için eğitim verisi olur. Veri kurgusal kalır. Gelen dosya önce
   `python etiketleme_kiti.py kontrol <csv>` ile denetlenir; yapay zekâ gelen veriyi okuyup kural
   ayarlamadan ÖNCE onu test seti olarak commit'ler.
3. **Küçük kural düzeltmeleri** (v0.1.3'te yapıldı; kalanlar yeni test seti olmadan ölçülemez):
   - koşul kipinde istek ("kodu söylerseniz") istek sayılmıyor;
   - hitap deseni "gelmeyince"yi "söylemeyin" sanıyor (`risk._HITAP`);
   - ay → gün kapsaması ("geçen ay" ⊇ "geçen ayın on beşi");
   - yer ↔ eylem ("evden çıkmadım" / "eczaneye gittim").
4. **Morfoloji sonrası küçük işler** (v0.1.4'te çözümleyici yapıldı; yeni test seti olmadan ölçülemez):
   - bağlam penceresi 4 kelime; uzun nesne öbeğinde baştaki kelime düşüyor;
   - olumlu taraftaki zarf ("erken uyudum") bağlamı farklı nesne sanılıyor;
   - geniş zaman ("içerim"), tek başına -mış, ulaç ("okuyup") çözülmüyor.
5. **v0.3: NumPy sınıflandırıcı.** Kelime sayılarına dayalı; önce risk (görülmemiş veride risk
   duyarlılığı %28). Yeterli ve başkasının etiketlediği veri olmadan başlanmaz.
6. **v0.4: NLI-TR / PyTorch.** Ön eğitimli model, kendi verisiyle ince ayar. Kaçırılan çelişkilerin
   çoğu anlam gerektiriyor (v3'te anlamsal 28 çiftin 22'si kaçırılıyor).

Her yeni sürümde: README tabloları ve `rapor_olustur.py` güncellenir, ölçüm çıktıları
`olcumler/vX_kurallari_<set>.txt` olarak kaydedilir, git etiketi atılır, temiz klonla yeniden
üretilebilirlik kontrol edilir.
