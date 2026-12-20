# v1.3 · Yerel NLP deneyi

13 Aralık 2026. 559 kurgusal çiftin her birine iki yönde mDeBERTa NLI ve
BİLGE STS uygulandı. Aynı konuşmacının bağımsız çiftleri için kural sonucu
ile çakışmayan, zaman ve nesne denetiminden geçen, iki yönde de en az 0,90
çelişki puanına sahip ek adaylar sayıldı. Eşik bu veriler incelenirken seçildi.
Ölçüm bağımsız bir saha testi değildir. Bağlamı yetersiz çiftler tablo dışındadır.

| Küme | Kural yakalama | Ek doğru aday | Ek yanlış alarm | Çelişki olmayan çift |
|---|---:|---:|---:|---:|
| v1 | 43/52 | 2 | 6 | 44 |
| v2 | 29/57 | 18 | 6 | 34 |
| v3 | 38/57 | 13 | 3 | 36 |
| v4 | 34/52 | 14 | 2 | 39 |
| v5 | 40/51 | 7 | 5 | 41 |
| v1.2 pilot | 11/12 | 1 | 1 | 12 |
| v1.2 kontrol | 0/10 | 5 | 1 | 10 |

Kuralların bu kümelerde yanlış alarmı yoktu. Ek adaylar ayrı sunulur. Örneğin kişinin
yanındaki koltuğun boş olmasıyla vagonun dolu olmasını model bağdaşmaz sayabiliyor.
Kontrol kümesindeki ortalama BİLGE kosinüs benzerliği çelişkilerde 0,629, tutarlı
çiftlerde 0,620. Bu küçük farkı karar eşiği yapmak için dayanak yok.

## Yeniden ölçüm

`nlp_olc.py` dosyasını README'deki ortamla çalıştırın. Python 3.12.16,
torch 2.11.0+cu128, transformers 4.57.1, sentencepiece 0.2.3. RTX 5060 Laptop GPU.
İşlemci alternatifi sınanmadı.

- [mDeBERTa](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c)
  yerel klasör adı `mdeberta-xnli`. Safetensors SHA-256
  `65af59b1ff4450b09ecbf13ca35c840dbf038b26ff8e10e5ea89ca724828ed1e`.
- [BİLGE](https://huggingface.co/BILGEM-AI/Bilge-embedding-1B)
  yerel sürüm `fe3d333f21dca7dc28d62bffc9d9a8660f2efd16`. Özel model kodunun özeti
  yükleme öncesinde doğrulanır. STS yönergesi, maskeli ortalama, L2 normalizasyonu ve kosinüs kullanılır.
