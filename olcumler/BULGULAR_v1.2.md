# v1.2 ölçüm raporu · 13 Aralık 2026

Tüm cümleler kurgusal. Ölçümde dış servis kullanılmadı. Aynı konuşmacıya ait ikililerde
en az bir inceleme adayı üretmek pozitif sayıldı. Beyanlar arası çapraz inceleme bu ölçüme dahil değil.

| Veri | v1.1 yakalanan | v1.2 yakalanan | v1.2 yanlış alarm |
|---|---:|---:|---:|
| v5 puanlanan çiftler | 33/51 | 40/51 | 0/41 |
| v5 içindeki anlamsal alt grup | 1/18 | 8/18 | 0/3 |
| 24 çiftlik geliştirme pilotu | 1/12 | 11/12 | 0/12 |
| 20 çiftlik son kontrol | ölçülmedi | 0/10 | 0/10 |

## Yorum

v5 örnekleri geliştirme sırasında görüldü. Sekiz bağlamı yetersiz örnek v5 puanına
girmedi. Bunlardan biri işaretlendi. Opus 5.5 tarafından oluşturulan pilot ilk çalıştırmada
3/12 yakalama ve 1 yanlış alarm verdi. Hatalar incelendikten sonra kurallar değiştirildi.
Bu nedenle 11/12 sonucu yeni ifadelere genellenemez.

Aynı modelin ayrı bir oturumda ürettiği son kontrol çiftleri, kurallar sabitlendikten
sonra açıldı. Sistem tüm çiftleri atladı. Örneğin yalnız yolculuk ile yanında oturan
akrabasıyla sohbet etme ifadelerini ilişkilendiremedi. Etiketler insan denetiminden
geçmedi. Bazılarında aynı sefer, kişi veya zamanın kastedildiği belirsiz olabilir.
Gerçek bir soruşturmada kullanım başarısı gösterilmedi.

## Yeniden çalıştırma

Proje klasöründe aşağıdaki komutları kullanın.

```powershell
python -m unittest discover -p "testler*.py" -q
python degerlendir.py veri/celiski_test_v5.csv
python degerlendir.py veri/celiski_pilot_v12.csv
python degerlendir.py veri/celiski_kontrol_v12.csv
```

Sonraki karşılaştırmada bu üç set de geliştirme verisi olarak ele alınmalı.
Yeni ölçüm için farklı bir yazarın kurgusal örnekleri ve bağımsız etiket kontrolü önerilir.
