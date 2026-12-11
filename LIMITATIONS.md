# Sınırlar (LIMITATIONS)

Bu araç bir **prototiptir**. Ne yapamadığını bilmek, ne yaptığını bilmek kadar önemlidir.

## Ne değildir

- **Yalan dedektörü değildir.** Olası tutarsızlık yalan anlamına gelmez. İnsanlar yanlış
  hatırlar, sözünü düzeltir, aynı şeyi farklı anlatır. Dürüst insanlar da çelişir.
- **Dolandırıcılık tespit aracı değildir.** Riskli kalıp listesi yalnızca sık görülen sözleri
  arar. Kalıp bulunmaması güvenli olduğu anlamına gelmez. Kalıp bulunması da dolandırıcılık
  olduğu anlamına gelmez.
- **Delil üretmez.** Çıktı bir insanın neye bakması gerektiğini gösterir. Karar insana aittir.
- **"Eşleşme gücü" bir olasılık değildir.** YÜKSEK, ORTA ve DÜŞÜK yalnız kuralın kaç koşulunun
  tuttuğunu gösterir. Kalibre edilmemiştir; yüzde olarak okunmamalıdır.

## Teknik sınırlar

- **Anlamı görmez.** "Hesabınız güvende" ile "Hesabınız tehlikede" anlamca çelişir ama farklı
  kelimeler kullanır, bu yüzden yakalanmaz. Ölçümde kaçırılan çiftlerin çoğu bu türdendir.
- **Fiiller ek zincirinden tanınır** (v0.1.4, `morfoloji.py`): üç dilbilgisel zaman (-dı, -yor,
  -acak), birleşik geçmiş (-yordu, -mıştı), olumsuzluk ve yeterlilik. Geniş zaman (-r), tek başına
  -mış, -malı ve ulaç ("okuyup") tanınmaz. Çözümleyici sözlüksüz olduğu için ad + ek-fiil
  ("güzeldi", "açıktı") fiil sanılabilir; olumsuz biçimi olmadığı için tek başına çelişki doğurmaz
  ama bağlam penceresini kısaltır. Ettirgen / edilgen ("yıkadım" / "yıkattım") farklı kök sayılır.
- **Bağlam penceresi 4 kelimedir.** Uzun nesne öbeklerinde ("ona geçen ay beş bin lira borç verdim")
  baştaki kelime dışarıda kalır ve çift "olumsuz daha dar" sayılıp elenir.
- **Özne çözülmez.** Kişi eki karşılaştırılır ("gördüm" ile "gördü" ayrı kişidir). Ama
  "Ali dün geldi" ile "O dün geldi" cümlelerinin aynı kişiden söz edip etmediği bilinmez. "O"
  öznesiyle kurulan cümleler atlanır.
- **Bağlam penceresi** eylemden önceki en fazla 4 kelimedir. Uzun cümlelerde nesne kaçabilir.
- **Zaman cümleler arasında devralınmaz.** "Saat sekiz gibi." cümlesi önceki "dün akşam"a
  bağlanmaz. Yan cümleler arasında ise devralınır: "Dün akşam evdeydim, dışarı çıkmadım".
- **Göreli ve mutlak zaman kıyaslanmaz.** "Pazartesi" ile "dün" aynı gün olabilir ama bugünün
  hangi gün olduğu bilinmediği için ikisi farklı sayılır.
- **Dar inkâr kuralı bazen fazla eler.** Olumsuz ifadenin bağlamında olumlu ifadede olmayan bir
  kelime varsa çift elenir ("evden hiç çıkmadım" / "eczaneye gittim"). "yıllardır, uzun zamandır",
  "kimse, hiçbir yer" (v0.1.2), "henüz" ve alıcı eşleşmesi ("size" = "hesabınıza", v0.1.3) bu
  kuraldan muaftır. "hesabına" gibi kişisi belirsiz alıcılar eşleştirilmez.
- **Yönlü zaman gün içinde ve hafta → gün düzeyinde çalışır** (v0.1.3). "Hafta sonu" ⊇
  "cumartesi", "geçen hafta" ⊇ "geçen hafta salı". Ay → gün ("geçen ay" / "ayın on beşi") ve
  haftası belirsiz gün ile haftası belli kısım ("geçen hafta sonu" / "cumartesi") karşılaştırılmaz.
- **Geniş zarflı şimdiki zaman** ("aylardır görmüyorum") yalnız geçmiş olumluyla karşılaştırılır.
  Kısa süre ("üç gündür") yalnız dün, bugün ya da zamanı belirsiz olumluyu kapsar; "geçen hafta"
  gibi aradaki tarihler kapsanmaz.
- **Kendi eylemi kuralı kabadır.** Yalnız son kelimeye ve hitap sözlerine bakar; uzun bir cümlenin
  ortasındaki istek kaçabilir. Hitap deseni "gelmeyince" gibi kelimeleri "söylemeyin" sanabilir.
  Tuş adı ("gönder tuşuna") v0.1.3'ten beri istek sayılmaz.
- **Risk modülü bağlamı sınırlı görür.** "Kimseye bahsetmeyin, sürpriz bozulmasın" (masum
  gizlilik), "EFT saatleri dokuzda başlıyor" (bilgi verme) ve "Dava açmayı düşünmüyorum"
  cümleleri hâlâ işaretlenir. "Kartınızın arkasındaki üç haneyi söyler misiniz?" gibi dolaylı
  istekler ve koşul kipindeki istekler ("kodu söylerseniz") kaçırılır.
- **Maskeleme** kişi adlarını, adresleri, yazıyla söylenen numaraları ("sıfır beş yüz elli
  beş…") ve araya kelime girmiş numaraları yakalamaz.

## Ölçümün sınırları

- Veri setlerini ve kuralları **aynı kişi (yapay zekâ)** yazdı. Ölçüm bağımsız değildir;
  sayılar iyimserdir.
- Veri küçüktür: geliştirme seti 112 çift ve 53 risk cümlesi; test setleri v2–v5 yaklaşık
  100 çift (v2–v4'te ayrıca 50 risk cümlesi). Bir örnek yüzdeyi yaklaşık 1 puan oynatır.
- v2, v3 ve v4 "görülmüş" setlerdir. v5 v0.1.4 için görülmemişti, ama yazarı çözümleyicinin
  yaklaşımını önceden tasarlamıştı ve hata listesi bu sürümün raporu için okundu; bir sonraki sürüm
  için v5 de görülmüştür.
- Bütün veriler kurgusaldır. **Gerçek konuşmalardaki başarı ölçülmemiştir.**
- Etiketler ikinci bir kişi tarafından bağımsız olarak kontrol edilmedi. Bu iş v0.2 için
  planlanıyor (`kappa.py`).

## Gizlilik

- Depoda gerçek ifade, ad, IBAN veya telefon yoktur. Yoksa da eklenmemelidir.
- Araç yerelde çalışır ve ağ bağlantısı kurmaz. Herkese açık bir "döküm yapıştır" sitesi olarak
  yayımlanması planlanmıyor (KVKK).

## Bilinçli olarak eklenmeyenler

- **Ses ve yüz ifadesi.** Bunlardan yalan anlaşılabileceği iddiası bilimsel olarak
  tartışmalıdır. Araç böyle bir iddiada bulunmaz.
- **Arayüz.** Erken bir arayüz, aracı olduğundan daha güvenilir gösterir.
