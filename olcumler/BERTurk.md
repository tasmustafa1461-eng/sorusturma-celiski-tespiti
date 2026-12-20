# BERTurk karşılaştırması · 20 Aralık 2026

53 kurgusal v1 risk örneği referans alındı. Model ağırlıkları değiştirilmedi.
Son katman vektörlerinin maskeli ortalaması ve kosinüs benzerliği kullanılır.
Fark, en yakın riskli örneğin benzerliğinden en yakın masum örneğin benzerliğinin çıkarılmasıdır.
Aşağıdaki deneyde pozitif farkı riskli saydık. Arayüzde bu otomatik karar uygulanmaz.
Tek kural bulgusu koruyucu uyarıysa fark gizlenir. Ölçüm bu filtreden öncedir.

| Test | Doğru pozitif | Yanlış pozitif | Doğru negatif | Kaçan |
|---|---:|---:|---:|---:|
| v2 |24|3|22|1|
| v3 |24|6|19|1|
| v4 |24|13|12|1|
| v5 |29|11|19|1|

Referansla birebir ortak satır yok. Benzer kalıplar olabilir. 105 masum cümlede 33 yanlış
alarm nedeniyle fark, inceleme amacıyla sunulur. Gerçek aramalar üzerinde sınanmadı.
Bu tablo birleşik sistemin başarısını ölçmez. Tekrar için kurulu ortamda python berturk_olc.py çalıştırın.
