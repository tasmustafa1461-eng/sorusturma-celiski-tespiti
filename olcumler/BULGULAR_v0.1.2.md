# v0.1.2 bulguları

## Sıra (git geçmişinde görülebilir)

1. `4613309` Test seti **v3** yazıldı (103 çift, 50 risk cümlesi) ve kural değişikliğinden **önce**
   kaydedildi. v0.1.1 kurallarıyla yalnız özet sayılar okundu, hata listesine bakılmadı
   (`v0.1.1_kurallari_test_v3.txt`).
2. `ff4d95a` v0.1.2 kabul testleri yazıldı (`testler_v012.py`, v0.1.1'de 14/23 kırmızı). Cümleler
   uydurmadır; v3'e bakılarak yazılmadı.
3. Kurallar değişti. Yalnız `BULGULAR_test_v2.md` dosyasında önceden listelenen genel nedenler
   düzeltildi. Listedeki "sözlükte olmayan fiil", "yer ↔ eylem" ve "olay günü" maddeleri **bilerek
   yapılmadı** (aşağıya bakın).
4. Üç sette ölçüldü. Bu ölçümden sonra kurallar değiştirilmedi.

**Durum:** v2 artık "görülmüş" bir settir; düzeltmeler onun hatalarından çıkarıldı. v3 bu sürüm
için görülmemiş settir. Bu dosyayı yazmak için v3 hata listesi okundu; bir sonraki sürüm için v3 de
"görülmüş" sayılır.

**Önemli kısıt:** v3'ü yazan (yapay zekâ), hangi düzeltmelerin planlandığını biliyordu. v3'te geniş
inkâr içeren çiftler doğal olarak var ("Kimseye mesaj göndermedim"), ama yazarın bu türü
seçerken etkilenmediği kanıtlanamaz. v3 kazancı bu yüzden iyimser okunmalıdır.

## Ne değişti

| Değişiklik | Örnek |
|---|---|
| Evrensel inkâr: "kimse, hiç kimse, hiçbir yer/şey/kişi" bağlam sayılmaz; olumsuz iddia her olumlu bağlamı kapsar. Kalan bağlam yine olumludakinin alt kümesi olmalı. | "Kitabı kimseye vermedim" / "Hakan'a kitabı verdim" → var; "Kimseye para vermedim" / "Ali'ye kitap verdim" → yok |
| Geniş zaman zarfı: "yıllardır, aylardır, uzun zamandır, hiçbir zaman" bağlam sayılmaz; yan cümle önceki yan cümlenin zamanını devralmaz. | "Ali'yi yıllardır görmedim" / "Ali'yi geçen hafta gördüm" → var |
| Yönlü zaman: olumsuzun zamanı olumluyu kapsıyorsa karşılaştırılır (güç en fazla "orta"). Tersi karşılaştırılmaz. | "Dün Hakan'ı aramadım" / "Dün öğlen aradım" → orta; "Dün gördüm" / "Dün akşam görmedim" → yok (değişmedi) |
| Yeterlilik eki: "bulamadım, göremedim, arayamadım" olumsuz; "bulabildim" olumlu. | "Dün anahtarı buldum" / "bulamadım" → yüksek |
| Risk: konuşmacı kendi eylemini anlatıyorsa (son kelime 1. kişi fiil, cümlede hitap ya da istek yok) kalıplar puan vermez. Güven telkini muaf. | "EFT ile kirayı gönderdim" → 0; "Parayı yanlışlıkla hesabınıza gönderdim" → 3 |

## Sonuçlar (çelişki)

| Set | Sürüm | Doğruluk (taban) | Kesinlik | Duyarlılık | F1 | Y.alarm / kaçırılan |
|---|---|---|---|---|---|---|
| v1 geliştirme (96) | v0.1.1 | %69,8 (%54,2) | %100,0 | %44,2 | %61,3 | 0 / 29 |
| | v0.1.2 | %71,9 | %100,0 | %48,1 | %64,9 | 0 / 27 |
| v2 görülmüş (91) | v0.1.1 | %57,1 (%62,6) | %100,0 | %31,6 | %48,0 | 0 / 39 |
| | v0.1.2 | %63,7 | %100,0 | %42,1 | %59,3 | 0 / 33 |
| **v3 görülmemiş (93)** | v0.1.1 | %59,1 (%61,3) | %100,0 | %33,3 | %50,0 | 0 / 38 |
| | **v0.1.2** | **%65,6** | **%100,0** | **%43,9** | **%61,0** | **0 / 32** |

Bağlam yetersiz çiftlerde "var" deme: v1 3/16 → 3/16, v2 1/9 → 1/9, v3 5/10 → 5/10 (değişmedi).

**Yeni hata yok:** Üç sette de v0.1.1'in doğru bildiği hiçbir çift v0.1.2'de yanlışa dönmedi
(hata listeleri `comm` ile karşılaştırıldı).

- v1'de düzelen: #23 ("yıllardır görmedim", v0.1.1 gerilemesiydi), #63. #72 ("Size para
  göndermedik") gerilemesi sürüyor.
- v2'de düzelen: t3, t43, t49, t50, t82, t97.
- v3'te düzelen: u10, u12, u17, u31, u47 (evrensel inkâr), u52 (yönlü zaman).

## Sonuçlar (risk, eşik puan ≥ 2)

| Set | v0.1.1 K / D / F1, y.alarm | v0.1.2 K / D / F1, y.alarm |
|---|---|---|
| v1 geliştirme (53) | %80,8 / %84,0 / %82,4, 5 | %87,5 / %84,0 / %85,7, 3 |
| v2 görülmüş (50) | %37,5 / %24,0 / %29,3, 10 | %54,5 / %24,0 / %33,3, 5 |
| **v3 görülmemiş (50)** | %46,7 / %28,0 / %35,0, 8 | **%70,0 / %28,0 / %40,0, 3** |

Risk kuralı yalnız yanlış alarmı azaltır; duyarlılık hiçbir sette değişmedi. Görülmemiş veride
risk duyarlılığı %28'dir: 25 riskli cümlenin 18'i kaçırılıyor.

## v3'te kalan hatalar (düzeltilmedi, bir sonraki sürüm için not)

- **Haftanın içi:** u11 "hafta sonu" ⊇ "cumartesi", u33 "geçen hafta" ⊇ "geçen hafta çarşamba".
  Yönlü zaman yalnız gün → dilim → saat düzeyinde çalışıyor; hafta → gün ilişkisi yok.
- **Sözlükte olmayan fiil:** u14 "yıkatmadım", u39 "çekmedim", u40 "görüşmedim", u45 "dans
  etmedim", u51 "içmedim". Kök listesi bilerek büyütülmedi: v3'ü yazan kişi bu fiilleri bildiği
  için listeyi büyütmek v3 sayısını şişirirdi. Belgedeki plan morfolojik çözümleyicidir (v0.2+).
- **Kip:** u44 "yıllardır görmüyorum" (şimdiki) / "geçen ay gördüm" (geçmiş). Kip farklı olduğu
  için karşılaştırılmıyor.
- **Bağlamdaki zarf:** u42 "henüz kimseye göndermedim": "henüz" bağlam sayılıyor.
- **Farklı nesne/yer, aynı olay:** u27 "evden hiç çıkmadım" / "markete çıktım".
- **Anlam:** anlamsal kategoride 28 çiftin 22'si kaçırılıyor (NLI işi, v0.4).
- **Risk, yanlış alarm:** s29 "tekrar gönder tuşuna bastım" ("gönder" istek sayılıyor), s36
  "şifre veya kod istemez" ve s46 "kimseye kart bilgisi vermeyin" koruyucu uyarı olarak
  tanınmıyor.
- **Risk, kaçırma:** kalıp başka kelimelerle söylendiğinde yakalanmıyor. Bu bir kelime listesinin
  sınırıdır; v0.3 sınıflandırıcısının işidir.

## Sonuç

- v0.1.2 görülmemiş v3'te çelişki duyarlılığını %33,3'ten %43,9'a, F1'i %50,0'dan %61,0'a çıkardı.
  Doğruluk ilk kez çoğunluk tabanının üstüne çıktı (%65,6, taban %61,3). Yanlış alarm 0'da kaldı.
- Risk kuralı v3'te yanlış alarmı 8'den 3'e indirdi; duyarlılık değişmedi.
- Bu sayılar küçük (93 çift; bir çift ≈ 1,1 puan) ve bağımsız olmayan veriden geliyor. v3'ü
  ve kuralları aynı yazar yazdı ve yazar planlanan düzeltmeleri biliyordu.
