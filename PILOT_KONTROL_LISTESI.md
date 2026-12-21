# Temiz Windows PC Pilot Kurulum ve Doğrulama Kontrol Listesi (v2.4)

**Sürüm:** `v2.4` (`a2ea569` + v2.4 güvenlik, semantik & yerel Ollama güncellemeleri)  
**Tarih:** 2026-12-21  
**Amaç:** Python kurulu olmayan, tercihen kapalı ağdaki temiz bir Windows 10/11 bilgisayarında uygulamanın kurulumunu, güvenliğini ve temel işlevlerini doğrulamak.

---

## 1. Hedef Bilgisayara Taşınacak Dosyalar

Yönetici izni, Python veya pip **gerekmez**.

### Seçenek A — Taşınabilir Çalıştırma (Önerilen Hızlı Pilot)
1. `dist\SorusturmaCeliskiTespiti.exe` (`8.684.262` bayt)
2. `dist\SorusturmaCeliskiTespiti.exe.sha256`

### Seçenek B — Masaüstü Uygulaması Kurulumu
Yukarıdaki iki dosyaya ek olarak:
3. `Kur.bat`
4. `kur.ps1`
5. `kaldir.ps1`
6. `web\uygulama.ico`
7. `KURUMSAL_DAGITIM.md`

*(Beklenen SHA-256: `ee39d8167c88f008643255510a02b37fac548a6165a44252142a14ec12076e92`)*

---

## 2. Kurulum ve Bütünlük Kontrolü

- [ ] **SHA-256 Doğrulaması** (PowerShell):
  ```powershell
  Get-FileHash .\SorusturmaCeliskiTespiti.exe -Algorithm SHA256
  Get-Content .\SorusturmaCeliskiTespiti.exe.sha256
  ```
  İki değer birebir eşleşmelidir.
- [ ] **SmartScreen / Antivirüs (EDR) Gözlemi:** İlk çalıştırmada uyarı çıkıp çıkmadığını not alın (çıkarsa BT birimine SHA-256 beyaz liste veya kurum sertifikalı imzalama talebi iletilir).
- [ ] *(Seçenek B)* `Kur.bat` çalıştırılarak `%LOCALAPPDATA%\Programs\SorusturmaCeliskiTespiti\` altına kurulum yapılır:
  - [ ] Masaüstü kısayolu oluştu (`Soruşturma Çelişki Tespiti.lnk`)
  - [ ] Başlat Menüsü kısayolu oluştu
  - [ ] **Windows Ayarlar → Uygulamalar** listesinde `Soruşturma Çelişki ve Delil Analizi (v2.4)` görünüyor

---

## 3. İşlevsel Duman Testi (10 Dakika)

- [ ] **Açılış & İkon:** Kısayola çift tıklayınca konsol başlığı `Soruşturma Çelişki ve Delil Analizi (v2.4)` olarak açılıyor ve varsayılan tarayıcıda sekme ikonuyla (lacivert-altın terazi) arayüz geliyor.
- [ ] **Tek-Örnek Kontrolü:** Uygulama açıkken kısayola ikinci kez tıklanınca yeni sunucu/port açmak yerine mevcut arayüz tarayıcıda açılıyor.
- [ ] **Sağlık Ucu:** `http://127.0.0.1:8765/api/saglik` adresinde `"durum": "ok"` ve `"surum": "2.4"` dönüyor.
- [ ] **Ağ İzolasyonu:** İnternet bağlantısı kapalıyken (uçak modu / kapalı ağ) tüm çekirdek özellikler eksiksiz çalışıyor.
- [ ] **Örnek Dosya Testleri:**
  - [ ] `ornek_ifade.txt` → **0 çelişki, 0 risk** (tutarlı ifade, yanlış alarm yok)
  - [ ] `ornek_dolandiricilik.txt` → **4 risk** (aciliyet, kod isteme, gizleme/bloke)
  - [ ] `ornek_sorusturma_dosyasi.pdf` → **PLAKA/ADRES maskeli**, **11 Delil-İfade**, **7 Tanık-Şüpheli**
  - [ ] `ornek_sorusturma_calisma_formu.docx` → PDF ile birebir aynı sonuç
  - [ ] `deneme_metinleri.txt` → **2 Delil-İfade**, **2 Tanık-Şüpheli**
- [ ] **Rapor Dışa Aktarım:** `HTML Rapor İndir` düğmesi yerel klasöre `sorusturma_raporu.html` kaydediyor ve tarayıcıda sorunsuz açılıyor.
- [ ] **Maskeleme Kontrolü:** Varsayılan maskeleme açıkken TCKN, IBAN, telefon, plaka ve adres alanları raporda `[PLAKA]`, `[ADRES]` vb. biçiminde gizleniyor.

---

## 4. Kaldırma Testi *(Seçenek B)*

- [ ] **Windows Ayarlar → Uygulamalar** → `Soruşturma Çelişki ve Delil Analizi` → **Kaldır**
  - [ ] Masaüstü ve Başlat Menüsü kısayolları silindi
  - [ ] `%LOCALAPPDATA%\Programs\SorusturmaCeliskiTespiti\` klasörü temizlendi
  - [ ] Windows Uygulamalar listesinden kalktı

---

## 5. Pilot Sonuç ve Geri Bildirim Formu

| Alan | Değer / Not |
| --- | --- |
| Test Bilgisayarı (Windows sürümü) | |
| Python kurulu muydu? | Evet / Hayır |
| Ağ durumu | Kapalı ağ / İnternet açık |
| SmartScreen / EDR uyarısı | Yok / Var (detay: ...) |
| İlk açılış süresi | ... sn |
| Örnek test sonuçları | Tümü geçti / Sorun var (hangisi: ...) |
| Kaldırma testi | Geçti / Sorun var / Uygulanmadı |
| Kullanıcı gözlemi / öneri | |
