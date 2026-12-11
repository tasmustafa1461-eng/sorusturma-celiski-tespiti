# Bulgular: v0.1.4 (morfolojik çözümleme)

Tarih: 2026-11-27. Kullanıcının seçimiyle, ikinci etiketleyicinin verisi beklenirken araya girdi
(CLAUDE.md "Yapılacaklar" 4. madde).

## Sıra (git geçmişinde)

| Adım | Commit | Ne |
|---|---|---|
| 0 | `b749f31` | Çelişki test seti v5 (100 çift) yazıldı, kaydedildi |
| 1 | `d1e02a9` | v0.1.3 kurallarıyla v5 ölçüldü; yalnız özet sayılar okundu, hata listesi okunmadı |
| 2 | `9fc6edb` | `testler_v014.py` (19 test; v0.1.3'te 11 kırmızı) |
| 3 | (sürüm commit'i) | `morfoloji.py` yazıldı; v1–v4'te (görülmüş) gerileme denetlendi; kod donduruldu, v5 en son ölçüldü |

Risk kuralları değişmediği için risk test seti yazılmadı. Risk ölçümleri v1–v4'te v0.1.3 ile
birebir aynı (`diff` ile denetlendi).

## Ne değişti

- `morfoloji.cozumle`: gövde + [olumsuzluk `-ma/-me`, şimdikide `-m` | olumlu yeterlilik `-abil`]
  + zaman (`-dı`, `-ıyor`, `-acak`) + kişi eki. Olumsuz yeterlilik (`yüzemedim`) olumsuzluk olarak
  çözülür; ünlüyle biten gövdede `-ya-ma-` soyulur (`arayamadım` → ara), soyulan gövde geçersizse
  soyulmaz (`boyamadım` → boya).
- Kök anahtarı: son ünlü düşer, sondaki d → t. `bekledim` = `bekliyorum`, `aradım` = `arıyorum`,
  `ettim` = `ediyorum`. Anahtar bilinen bir köke denk geliyorsa o kökün adı kullanılır.
- Birleşik geçmiş: `gidiyordum` (şimdiki + -dı) ve `görmüştüm` (-mış + -dı) geçmiş sayılır.
- Adla karışmaya karşı denetimler: ünsüz uyumu (sert ünsüzden sonra `-tı`), ünlü uyumu, anahtarda
  en az bir ünlü (`kedi` → "k" reddedilir), iki heceli `-ydı` ek-fiili (`hastaydım`), sıfat ekleri
  (`yorgundum`, `parasızdım`), `değil / yok / var`, küçük ad listesi (`yardım`, `Mardin`...).
- `celiski.eylem_ayrintili` önce çözümleyiciyi, tanımazsa eski kök listesini dener.

## Sonuçlar (`python degerlendir.py veri/celiski_<set>.csv`)

| Set | Durum | Duyarlılık v0.1.3 → v0.1.4 | F1 | Doğruluk (taban) | Yanlış alarm |
|---|---|---|---|---|---|
| v5 | görülmemiş | %25,5 → %60,8 | %40,6 → %75,6 | %58,7 → %78,3 (%55,4) | 0 → 0 |
| v4 | görülmüş | %42,3 → %57,7 | %59,5 → %73,2 | %67,0 → %75,8 (%57,1) | 0 → 0 |
| v3 | görülmüş | %47,4 → %56,1 | %64,3 → %71,9 | %67,7 → %73,1 (%61,3) | 0 → 0 |
| v2 | görülmüş | %42,1 → %45,6 | %59,3 → %62,7 | %63,7 → %65,9 (%62,6) | 0 → 0 |
| v1 | geliştirme | %50,0 → %50,0 | %66,7 → %66,7 | %72,9 → %72,9 (%54,2) | 0 → 0 |

v5 kategori bazında: zamansal 7/27 → 25/27, mekansal 6/6, anlamsal 3/21 (değişmedi), zor negatif
35/35, ilgisiz 3/3. Bağlam yetersiz çiftlerde "var" deme hiçbir sette değişmedi.

**Yeni hata (gerileme): beş sette 0.** v0.1.3'ün doğru bildiği hiçbir çift yanlışa dönmedi.

## Nasıl okunmalı

- v5'i yazan (yapay zekâ) çözümleyicinin yaklaşımını v5'ten önce tasarlamıştı. v5 sayısı iyimserdir.
  Daha temkinli işaret, çözümleyici düşünülmeden yazılmış v2 ve v3'teki artıştır (2 ve 5 çift).
- Kesinlik %100 sürüyor, ama genel çözümleyici gerçek dökümlerde daha çok kelimeyi fiil sayacak;
  yanlış alarm riski v0.1.3'ten yüksektir. Bu, ancak başkasının verisiyle ölçülebilir.
- Ölçüm bağımsız değildir (veri ve kurallar aynı yazardan).

## v5'te kalan zamansal hatalar (düzeltilmedi; v5 artık görülmüş)

| Çift | Neden |
|---|---|
| x25 "Dün gece erken uyudum" / "Dün gece hiç uyuyamadım" | Fiil tanınıyor; olumlu tarafta "erken" var, olumsuzda bağlam yok. Kural bunu farklı nesne sayıyor. |
| x44 "Ona hiç borç vermedim" / "Ona geçen ay beş bin lira borç verdim" | Bağlam penceresi 4 kelime: "ona" olumlu tarafta pencerenin dışında kalıyor, olumsuz "daha dar" sayılıp eleniyor. |

Kalan 18 anlamsal kaçırma anlam gerektiriyor (v0.4).

## Bilinen sınırlar

Geniş zaman (`içerim`), tek başına `-mış`, ulaç (`okuyup`) çözülmez. Ad + ek-fiil (`güzeldi`,
`açıktı`, `müdürdü`) fiil sanılır; olumsuz biçimi olmadığı için tek başına çelişki doğurmaz, ama
bağlam penceresini kısaltır. Ettirgen ve edilgen gövdeler (`yıkattım`, `yazıldım`) ayrı kök sayılır.
