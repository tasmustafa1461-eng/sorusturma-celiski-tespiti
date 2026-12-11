# Etiketleme kılavuzu (veri sürümü v1)

Bu kılavuz `celiski_veri_v1.csv` ve `risk_veri_v1.csv` dosyalarındaki etiketlerin nasıl
verildiğini anlatır. Bütün cümleler **kurgusaldır**: gerçek kişi, kurum, ad, IBAN veya telefon
yoktur. Gerçek bir döküm veri setine eklenmez (KVKK).

## 1. Çelişki veri seti (`celiski_veri_v1.csv`)

Her satır **aynı konuşmacının** söylediği iki cümledir. Sütunlar:
`id, cumle_1, cumle_2, etiket, kategori, not`.

### Etiketler

Sorulacak soru: *Konuşmacı ikisini de doğru söylüyor olabilir mi?*

| Etiket | Ne zaman verilir | Örnek |
|---|---|---|
| `celiski` | Cümlelerin olağan okunuşunda ikisi **birlikte doğru olamaz**. Ek bir varsayım gerekmez. | "Dün Ali'yi gördüm." / "Dün Ali'yi hiç görmedim." |
| `baglam_yetersiz` | Bir okunuşta çelişir, başka **makul** bir okunuşta çelişmez. Hangisinin doğru olduğu metinden anlaşılmaz. | "Ali'yi hiç görmedim." / "Ali'yle konuştum." (telefonda konuşmuş olabilir) |
| `tutarli` | Konu ortak, ama ikisi de aynı anda doğru olabilir. | "Dün sabah işteydim." / "Dün akşam evdeydim." |
| `ilgisiz` | İki cümle aynı konuyu konuşmuyor. | "Ali'yi gördüm." / "Hava çok soğuktu." |

Karar kuralları:

1. **Zaman.** İki cümlede farklı zaman varsa (dün / bugün, sabah / akşam, saat 8 / saat 9)
   çelişki değildir. Biri daha genişse ("dün" / "dün akşam") ve olumlu iddia genişte, olumsuz
   iddia dardaysa, ikisi de doğru olabilir. Bu durum `baglam_yetersiz` olur.
2. **Geniş inkâr.** "Hiç görmedim", "kimseyi görmedim", "yıllardır görmedim" gibi geniş bir
   inkâr, daha özel bir olumlu iddiayı kapsar. Bu durum `celiski` olur.
3. **Aralık.** "Dün akşam evdeydim" / "Dün akşam işteydim": akşam birkaç saattir, ikisi de
   doğru olabilir. Bu durum `baglam_yetersiz` olur. Saat aynıysa `celiski` olur.
4. **Özne.** Özne farklıysa ya da belirsizse ("O dün geldi" / "O dün gelmedi") çelişki
   verilmez. Belirsizlik varsa `baglam_yetersiz`, özne açıkça farklıysa `tutarli` verilir.
5. **Soru, aktarma ve tahmin.** Soru bir iddia değildir. Tırnak içindeki söz konuşmacının değil
   aktarılan kişinin sözüdür. "Sanırım" ile kurulan cümle kesin bir iddia değildir. Soru ve aktarma
   için `tutarli`, tahmin ile inkâr için `baglam_yetersiz` verilir.
6. **Kendini düzeltme.** "Dün evdeydim." / "Dün evde değildim, işteydim aslında." etiketi yine
   `celiski` olur. Düzeltme yalan anlamına gelmez, ama iki ifade birlikte doğru değildir. Raporda
   bu çift "olası düzeltme" diye ayrıca işaretlenir.
7. **Gerçek dünya bilgisi** yalnız herkesin bildiği kadar kullanılır. Kafede olmak dışarı
   çıkmayı gerektirir. Ankara'dan İstanbul'a aynı saatte olunmaz.

### Kategoriler

- `zamansal`: zamana bağlı olumlu ve olumsuz iddialar
- `mekansal`: yer bildiren iddialar
- `anlamsal`: farklı kelimelerle anlamca çelişme ("güvende" / "tehlikede")
- `dolandiricilik`: arayan kişinin kendi sözleri arasındaki tutarsızlıklar
- `zor_negatif`: kelimeleri benzeyen ama çelişmeyen çiftler, yani yanlış alarm tuzakları

### Puanlama

Sistem yalnız "tutarsızlık var" ya da "yok" der. `celiski` pozitif sayılır. `tutarli` ve
`ilgisiz` negatif sayılır. `baglam_yetersiz` ikili skora **girmez**. Bu çiftler ayrı bir satırda,
sistemin kaçında "var" dediği yazılarak raporlanır.

## 2. Risk veri seti (`risk_veri_v1.csv`)

Her satır bir cümledir. `riskli=1`, cümle dolandırıcılıkta sık görülen bir baskı ya da istek
kalıbı içeriyorsa verilir: acele ettirme, gizlilik isteme, para / şifre / kod isteme, korkutma,
güven telkini. Bankaların kullandığı **koruyucu uyarılar** ("Şifrenizi kimseyle paylaşmayın")
`riskli=0` alır. Masum bağlamda geçen anahtar kelimeler de `riskli=0` alır ("Hemen eve geldim",
"Defteri unuttum").

Sistemin "riskli" kararı iki eşikte raporlanır: **puan ≥ 2** (ORTA ve üstü) ve **puan ≥ 1**
(herhangi bir kalıp).

## 3. Bilinen zayıflık

Veri setini ve kuralları aynı kişi (yapay zekâ) yazdı. Ölçüm bu yüzden **bağımsız değildir**.
v0.2'de ikinci bir kişinin veriyi bağımsız etiketlemesi ve uyumun Cohen's kappa ile ölçülmesi
(`kappa.py`) planlanıyor. Kappa 0,6'nın altındaysa model eğitilmeden önce bu kılavuz
düzeltilir.
