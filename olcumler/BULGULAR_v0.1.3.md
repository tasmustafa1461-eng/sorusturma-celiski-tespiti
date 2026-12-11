# v0.1.3 bulguları

## Sıra (git geçmişinde görülebilir)

1. `50e12e2` Test seti **v4** yazıldı (100 çift, 50 risk cümlesi) ve kural değişikliğinden **önce**
   kaydedildi. v0.1.2 kurallarıyla yalnız özet sayılar okundu, hata listesine bakılmadı
   (`v0.1.2_kurallari_test_v4.txt`).
2. `8769017` v0.1.3 kabul testleri yazıldı (`testler_v013.py`, v0.1.2'de 15/24 kırmızı). Cümleler
   uydurmadır; v4'e bakılarak yazılmadı.
3. Kurallar değişti. Yalnız CLAUDE.md "Yapılacaklar" 3. maddede önceden listelenen genel nedenler
   düzeltildi. Kök listesi bilerek büyütülmedi.
4. Dört sette ölçüldü. Bu ölçümden sonra kurallar değiştirilmedi.

**Sıradan bir sapma:** `testler_v013.py` commit'lendikten sonra bir test cümlesi değiştirildi
(sürüm commit'i `1a231b8` içinde). İlk cümle "Onay kodu gelmeyince yeniden gönder düğmesine
bastım." idi; "gelmeyince" kelimesi hitap desenine takıldığı için test, düzeltilen hatadan
(tuş adı) bağımsız bir nedenle kırmızı kalıyordu. Cümle "Onay kodu gelmedi, yeniden gönder
düğmesine bastım." oldu. Hitap kusuru düzeltilmedi, aşağıda "kalan hatalar"da listelendi.

**Durum:** v4 bu sürüm için görülmemiş settir. Bu dosyayı yazmak için v4 hata listesi okundu; bir
sonraki sürüm için v4 de "görülmüş" sayılır. v2 ve v3 zaten görülmüştü.

**Önemli kısıt:** v4'ü yazan (yapay zekâ), hangi düzeltmelerin planlandığını biliyordu ve v4'te
bu türden çiftler var (hafta sonu / cumartesi, "henüz", "aylardır görmüyorum"). Yazar aynı türden
tuzakları da (hafta sonu / cuma, farklı hafta) ekledi, ama seçimin etkilenmediği kanıtlanamaz. v4
kazancı v3'tekinden de iyimser okunmalıdır. Daha az iyimser sayı v3'tür: v3 bu düzeltmeler
planlanmadan önce yazıldı (ama hataları okunduktan sonra düzeltmeler ondan çıkarıldı).

## Ne değişti

| Değişiklik | Örnek |
|---|---|
| Hafta → gün kapsaması: "hafta sonu" ⊇ cumartesi/pazar, "hafta içi" ⊇ pazartesi–cuma, "geçen hafta" ⊇ "geçen hafta salı". Yalnız olumsuz geniş olduğunda (yönlü zaman kuralının devamı). | "Hafta sonu kimseyi görmedim" / "Cumartesi Tolga'yı gördüm" → orta; "Hafta sonu aramadım" / "Perşembe aradım" → yok |
| Zaman: "hafta sonu", "hafta içi", "geçen hafta salı" tek zaman olarak okunur; "sonu/içi" bağlam sayılmaz. | `geçen hafta salı`, `hafta sonu` |
| Geniş zarflı şimdiki olumsuz geçmiş olumluyu kapsar. Tekil süre zarfları da tanınır ("gündür, aydır, yıldır, saattir"). Kısa süre ("üç gündür") yalnız dün, bugün ya da zamanı belirsiz olumluyu kapsar. | "Selin'i aylardır görmüyorum" / "geçen ay gördüm" → var; "Üç gündür aramıyorum" / "Geçen yıl aradım" → yok |
| "henüz" geniş zarf gibi okunur, bağlam sayılmaz. | "Dosyayı henüz göndermedim" / "Dosyayı dün gönderdim" → var |
| Alıcı: "size" = "hesabınıza", "bana" = "hesabıma", "bize" = "hesabımıza". | #72 düzeldi |
| Risk: istek fiilinden sonra "tuş, düğme, buton" geliyorsa fiil tuşun adıdır. | "tekrar gönder tuşuna bastım" → 0 |
| Risk: koruyucu uyarı "asla" olmadan da tanınır ("şifre istemez", "kod sormaz"); kart ve CVV kimlik bilgisi sayılır. | "Kimseye kart bilgilerinizi vermeyin" → 1 (koruyucu) |

## Sonuçlar (çelişki)

| Set | Sürüm | Doğruluk (taban) | Kesinlik | Duyarlılık | F1 | Y.alarm / kaçırılan |
|---|---|---|---|---|---|---|
| v1 geliştirme (96) | v0.1.2 | %71,9 (%54,2) | %100,0 | %48,1 | %64,9 | 0 / 27 |
| | v0.1.3 | %72,9 | %100,0 | %50,0 | %66,7 | 0 / 26 |
| v2 görülmüş (91) | v0.1.2 | %63,7 (%62,6) | %100,0 | %42,1 | %59,3 | 0 / 33 |
| | v0.1.3 | %63,7 | %100,0 | %42,1 | %59,3 | 0 / 33 |
| v3 görülmüş (93) | v0.1.2 | %65,6 (%61,3) | %100,0 | %43,9 | %61,0 | 0 / 32 |
| | v0.1.3 | %67,7 | %100,0 | %47,4 | %64,3 | 0 / 30 |
| **v4 görülmemiş (91)** | v0.1.2 | %57,1 (%57,1) | %100,0 | %25,0 | %40,0 | 0 / 39 |
| | **v0.1.3** | **%67,0** | **%100,0** | **%42,3** | **%59,5** | **0 / 30** |

Bağlam yetersiz çiftlerde "var" deme: v1 3/16 → 3/16, v2 1/9 → 1/9, v3 5/10 → 4/10, v4 3/9 → 2/9.

Komutlar: `python degerlendir.py`, `python degerlendir.py veri/celiski_test_vN.csv`. Tam çıktı:
`v0.1.3_kurallari_*.txt`.

**Yeni hata yok:** Dört sette de v0.1.2'nin doğru bildiği hiçbir çift ya da cümle v0.1.3'te yanlışa
dönmedi (hata listeleri `comm` ile karşılaştırıldı).

- v1'de düzelen: #72 (v0.1.1'den beri süren gerileme).
- v3'te düzelen: u33 (geçen hafta ⊇ geçen hafta çarşamba), u42 ("henüz"). u11 düzelmedi: fiil
  sözlükte değil.
- v4'te düzelen: w4, w6, w14, w19 (hafta → gün), w7 değil (fiil yok); w8, w18, w25 (şimdiki geniş
  inkâr), w20, w60 ("henüz").

## Sonuçlar (risk, eşik puan ≥ 2)

| Set | v0.1.2 K / D / F1, y.alarm | v0.1.3 K / D / F1, y.alarm |
|---|---|---|
| v1 geliştirme (53) | %87,5 / %84,0 / %85,7, 3 | %87,5 / %84,0 / %85,7, 3 |
| v2 görülmüş (50) | %54,5 / %24,0 / %33,3, 5 | %54,5 / %24,0 / %33,3, 5 |
| v3 görülmüş (50) | %70,0 / %28,0 / %40,0, 3 | %100,0 / %28,0 / %43,8, 0 |
| **v4 görülmemiş (50)** | %90,9 / %40,0 / %55,6, 1 | **%100,0 / %40,0 / %57,1, 0** |

Komut: `python degerlendir.py --risk veri/risk_test_vN.csv`. Risk kuralları yine yalnız yanlış
alarmı azalttı; duyarlılık hiçbir sette değişmedi. v4'te 25 riskli cümlenin 15'i kaçırılıyor.

## v4'te kalan hatalar (düzeltilmedi)

- **Sözlükte olmayan fiil (zamansal kaçırmaların 8'i de):** w5 "attım", w7 "teslim ettim", w13
  "ödedim", w15 "sattım", w23 "kaybettim", w26 "bitirdim", w29 "katıldım", w100 "yedim". Hafta,
  "henüz" ve "hiç" kuralları bu çiftlerde doğru çalışıyor, ama fiil tanınmadığı için iddia çıkmıyor.
  Kök listesi bilerek büyütülmedi; plan morfolojik çözümleyicidir (Yapılacaklar 4).
- **Yer ↔ eylem:** w16 "evden hiç çıkmadım" / "eczaneye gittim".
- **Anlam:** anlamsal kategoride 27 çiftin 22'si kaçırılıyor (sıfat yüklem "yorgundum / yorgun
  değildim" dahil). NLI işi (v0.4).
- **Risk, kaçırma:** kalıp başka kelimelerle söyleniyor ("teyit eder misiniz", "teslim edin",
  "bırakın", "gözaltı"). Koşul kipindeki istek ("kodu söylerseniz") istek sayılmıyor.
- **Bilinen küçük kusur (veride hata üretmedi):** risk modülündeki hitap deseni "gelmeyince"
  kelimesini "söylemeyin" gibi hitap sayıyor; bu "kendi eylemi" kuralını gereksiz yere kapatabilir.
- **Araç notu:** `etiketleme_kiti.py kontrol` yalnız boş şablon başlığını (`cumle_1,cumle_2,etiket,not`)
  kabul ediyor; `id` ve `kategori` sütunlu iç setleri tanımıyor. Gelen veri için doğru davranış,
  iç setler için uygun değil.

## Sonuç

- v0.1.3 görülmemiş v4'te çelişki duyarlılığını %25,0'dan %42,3'e, F1'i %40,0'dan %59,5'e çıkardı.
  Doğruluk tabanla eşitken (%57,1) tabanın 10 puan üstüne çıktı (%67,0). Yanlış alarm 0'da kaldı.
- v3'te (düzeltmeler planlanmadan yazılmış set) kazanç daha küçük: duyarlılık %43,9 → %47,4.
- Risk yanlış alarmı v3'te 3 → 0, v4'te 1 → 0; duyarlılık değişmedi.
- Bu sayılar küçük (91 çift; bir çift ≈ 1,1 puan) ve bağımsız olmayan veriden geliyor. v4'ü ve
  kuralları aynı yazar yazdı ve yazar planlanan düzeltmeleri biliyordu.
- Kalan zaman hatalarının tamamı fiil sözlüğünden kaynaklanıyor. Kural tabanlı yaklaşımda bir
  sonraki büyük kazanç morfolojik çözümleyiciden gelir; ama önce başka bir kişinin verisi gerekir.
