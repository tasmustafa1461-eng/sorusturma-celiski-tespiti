# Görülmemiş test seti (v2) bulguları

v0.1.1 kuralları `git tag v0.1.1` ile donduruldu. Test seti ondan **sonra** yazıldı ve ölçümden
önce kaydedildi (git geçmişi: "Görülmemiş test seti v2…" commit'i ölçümden öncedir). Aşağıdaki
hatalar test çıktısından okundu. **Kurallar bunlara göre değiştirilmedi.** Değiştirilirse v2
artık test seti sayılmaz; ölçüm için yeni ve tercihen başka bir kişinin yazdığı veri gerekir.

Tam çıktılar: `v0.1.1_kurallari_test_v2.txt`, `v0.1_kurallari_test_v2.txt`.

## Çelişki: genel nedenli kaçırmalar (kural düzeltmesine aday)

| Neden | Örnek (test id) | Olası düzeltme |
|---|---|---|
| **Evrensel inkâr** görülmüyor | t43 "Yarın hiçbir yere gitmeyeceğim", t49 "Telefonumu kimseye vermedim", t50 "Kimseyle konuşmadım", t82, t15 | "hiçbir yer / kimse" içeren olumsuz bağlam her olumlu bağlamı kapsar |
| **Yönlü zaman** yok | t3 "Dün öğlen aradım" / "Dün aramadım" | Olumsuz iddianın zamanı olumluyu kapsıyorsa ("dün" ⊇ "dün öğlen") karşılaştır. Tersi (olumlu geniş, olumsuz dar) karşılaştırılmaz; bu, belge 7 / kapı 1 ile uyumludur. |
| **Zaman zarfı bağlam sayılıyor** | t8 "uzun zamandır görmedim", dev #23 "yıllardır görmedim" | "yıllardır, uzun zamandır, hiçbir zaman" bağlam değil, zaman (geniş inkâr) sayılmalı |
| **Yeterlilik olumsuzu** (-ama/-eme) | t97 "bulamadım" / "buldum" | Olumsuz ek listesine "-ama/-eme" eklenmeli |
| **Sözlükte olmayan fiil** | t100 "kızdım", t95 "kavga ettik", t19 "içtim", t94 "uyudum" | Kök listesini büyütmek ya da morfolojik çözümleyici (belge: v0.2+) |
| **Tür geçişi** (yer ↔ eylem) | t67 "kafedeydim" / "kafeye gitmedim" | "X'te idim" ile "X'e gitmedim" ilişkisini kurmak: yeni kural türü |
| **Zaman yok ama aynı olay** | t12 "Olay günü İzmir'deydim" / "Olay günü Ankara'daydım" | "olay günü / o gün" bir zaman ifadesi sayılabilir; dikkat: "o gün" bağlamdan devralınır |

## Çelişki: kelime kuralıyla görülemeyenler

t9, t10, t18, t20, t21, t27, t46–t48, t51–t60, t69, t70, t79, t89, t99: bu çiftler anlam
gerektirir ("arabayla / otobüsle", "geç kaldım / zamanında geldim", "Adım Murat / Ben Kemal").
Bunlar NLI işidir (belge: v0.4).

## Risk: kelime listesinin sınırı

- **Kaçırılan (19/25):** Kalıp başka kelimelerle söylendiğinde yakalanmıyor. "altı haneyi okur
  musunuz" kod demeden kod istiyor. "yakalama kararı", "askıya alınır" korkutuyor. "linke tıklayıp
  bilgilerinizi girin" bilgi istiyor. "bankanızla görüşmeyin" gizlilik istiyor. "Vaktimiz çok az"
  acele ettiriyor.
- **Yanlış alarm (10/25):** Anahtar kelime masum bağlamda geçiyor. "İcra dairesinin önünden
  geçtim", "Kargo bugün içinde gelecekmiş", "Şifreli dolap", "Parola olarak doğum tarihimi
  kullanmıyorum", "EFT ile kirayı gönderdim" (kişinin kendi işlemi), "Dava süreci uzun sürdü".
- Kelime listesini bu örneklerle büyütmek test setini ezberlemek olur. Bir sonraki adım belgede
  yazıldığı gibi bir sınıflandırıcıdır (v0.3: NumPy ile kelime sayılarına dayalı). Bunun için
  önce daha fazla ve başkasının etiketlediği risk cümlesi gerekir.

## Sonuç

- v0.1.1'in yanlış alarm kesintisi **genelleşiyor**: geliştirmede 18'den 0'a, testte 10'dan 0'a.
- Duyarlılık **artmadı**. Çelişki doğruluğu testte çoğunluk tabanının altında kaldı (%57,1, taban
  %62,6).
- Risk modülünün geliştirme sayısı (%82 F1) **yanıltıcı**. Görülmemiş veride %29 F1 ölçüldü.
