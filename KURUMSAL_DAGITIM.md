# Kurumsal Dağıtım ve Kapalı Ağ Kılavuzu

Bu belge, `sorusturma-celiski-tespiti` uygulamasının kurumsal Windows bilgisayarlarında ve
internet bağlantısı olmayan (kapalı ağ / air-gapped) ortamlarda güvenli biçimde dağıtılması için
hazırlanmıştır.

## 1. Kapalı Ağ (İnternetsiz) Standart Dağıtım — Saf Python Çekirdek

Kurumsal soruşturma bilgisayarlarına **Python, pip veya yönetici izni gerekmez**. Yalnızca şu iki
dosyayı hedef bilgisayara kopyalamanız yeterlidir:

1. `dist\SorusturmaCeliskiTespiti.exe`
2. `dist\SorusturmaCeliskiTespiti.exe.sha256`

### Bütünlük Doğrulama (BT / Güvenlik Birimi)

PowerShell ile dosyanın SHA-256 özetini doğrulayın:

```powershell
Get-FileHash .\SorusturmaCeliskiTespiti.exe -Algorithm SHA256
Get-Content .\SorusturmaCeliskiTespiti.exe.sha256
```

### SmartScreen / Kurumsal Antivirüs (EDR) Notu

- PyInstaller ile üretilen tek dosya `.exe` kurumsal kod imzalama sertifikası olmadan imzasızdır;
  Windows SmartScreen veya kurumsal EDR ilk çalıştırmada uyarı verebilir.
- **Önerilen kurumsal yöntem:** BT birimi `.exe` dosyasını kurumun kod imzalama sertifikasıyla
  imzalar veya yukarıdaki SHA-256 özetini antivirüs beyaz listesine ekler.
- Alternatif: Python 3.9+ kurulu makinelerde `Baslat.bat` ile doğrudan kaynak koddan çalıştırılabilir.

### Ağ ve Gizlilik Garantisi

- Uygulama yalnızca `127.0.0.1` (yerel geri döngü) üzerinde çalışır; dış ağ bağlantısı kurmaz.
- Varsayılan olarak 8 kategorili kişisel veri maskeleme (TCKN, IBAN, kart, telefon, e-posta, plaka,
  adres + isteğe bağlı kişi adları) açıktır.
- Vaka `.json` dosyaları ve HTML raporlar yalnızca kullanıcının seçtiği yerel klasöre kaydedilir.

## 2. Opsiyonel Çevrimdışı AI Katmanları (BERTurk / mDeBERTa NLI / BİLGE / Yerel LLM)

- **Not:** `BERTurk.cmd` ve `berturk_kur.py` ilk kurulumda internetten PyTorch ve model ağırlığı
  indirir; kapalı ağdaki hedef bilgisayarda doğrudan çalıştırılamaz.
- **Kapalı ağa taşıma yöntemi:**
  1. İnternete açık bir hazırlık bilgisayarında `BERTurk.cmd` veya `python berturk_kur.py` ile
     modelleri yerel önbelleğe indirin.
  2. `%USERPROFILE%\.cache\huggingface\hub` ve `%LOCALAPPDATA%\CeliskiNLP` klasörlerini kapalı ağdaki
     hedef bilgisayara aynı konuma kopyalayın.
  3. Hedef bilgisayarda çalışma zamanında `HF_HUB_OFFLINE=1` ve `local_files_only=True` zorunludur;
     hiçbir ifade metni dışarı gönderilmez.
- Kurulu olmayan AI katmanları web arayüzünde otomatik olarak pasif gösterilir.

## 3. Bağımsız Saha Doğrulaması (2. Etiketleyici Protokolü)

Saha kullanımına geçiş öncesinde kurgusal test setleri dışında bağımsız doğrulama için:

1. `python etiketleme_kiti.py` ile anonimleştirilmiş `etiketleme_paketi.zip` paketini üretin.
2. Bağımsız 2. etiketleyici `ETIKETLEME_KILAVUZU.md` yönergesine göre etiketlemeyi tamamlasın.
3. `python kappa.py etiket_1.csv etiket_2.csv` ile Cohen's κ uyumu raporlansın.
