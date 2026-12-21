# Soruşturma Çelişki ve Delil Analizi — Kullanıcı Bazlı Windows Kurulum Betiği
# Yönetici izni gerektirmez. Hedef: %LOCALAPPDATA%\Programs\SorusturmaCeliskiTespiti

param(
    [string]$HedefKlasor = (Join-Path $env:LOCALAPPDATA "Programs\SorusturmaCeliskiTespiti")
)

$ErrorActionPreference = "Stop"

$KaynakKlasor = Split-Path -Parent $MyInvocation.MyCommand.Path
$ExeKaynak = Join-Path $KaynakKlasor "dist\SorusturmaCeliskiTespiti.exe"
$ShaKaynak = Join-Path $KaynakKlasor "dist\SorusturmaCeliskiTespiti.exe.sha256"
$IkonKaynak = Join-Path $KaynakKlasor "web\uygulama.ico"
$KilavuzKaynak = Join-Path $KaynakKlasor "KURUMSAL_DAGITIM.md"
$KaldirKaynak = Join-Path $KaynakKlasor "kaldir.ps1"

if (-not (Test-Path $ExeKaynak)) {
    Write-Error "Bulunamadı: $ExeKaynak. Önce paketle_exe.bat çalıştırın."
}

# Uygulama çalışıyorsa nazikçe durdur
Get-Process -Name "SorusturmaCeliskiTespiti" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 300

# Hedef klasörü oluştur ve dosyaları kopyala
New-Item -ItemType Directory -Force -Path $HedefKlasor | Out-Null

$ExeHedef = Join-Path $HedefKlasor "SorusturmaCeliskiTespiti.exe"
$ShaHedef = Join-Path $HedefKlasor "SorusturmaCeliskiTespiti.exe.sha256"
$IkonHedef = Join-Path $HedefKlasor "uygulama.ico"
$KaldirHedef = Join-Path $HedefKlasor "kaldir.ps1"

Copy-Item -Force -Path $ExeKaynak -Destination $ExeHedef
if (Test-Path $ShaKaynak) { Copy-Item -Force -Path $ShaKaynak -Destination $ShaHedef }
if (Test-Path $IkonKaynak) { Copy-Item -Force -Path $IkonKaynak -Destination $IkonHedef }
if (Test-Path $KilavuzKaynak) { Copy-Item -Force -Path $KilavuzKaynak -Destination (Join-Path $HedefKlasor "KURUMSAL_DAGITIM.md") }
if (Test-Path $KaldirKaynak) { Copy-Item -Force -Path $KaldirKaynak -Destination $KaldirHedef }

# Sürüm bilgisini boru_hatti.py dosyasından oku (yoksa 2.3)
$Surum = "2.3"
$BoruYolu = Join-Path $KaynakKlasor "boru_hatti.py"
if (Test-Path $BoruYolu) {
    $eslesme = Select-String -Path $BoruYolu -Pattern '^SURUM\s*=\s*"([^"]+)"' | Select-Object -First 1
    if ($eslesme) { $Surum = $eslesme.Matches[0].Groups[1].Value }
}

# Kısayol oluşturucu
$WshShell = New-Object -ComObject WScript.Shell
$KisayolAdi = "Soruşturma Çelişki Tespiti.lnk"
$MasaustuYolu = Join-Path ([Environment]::GetFolderPath("Desktop")) $KisayolAdi
$BaslatMenusuKlasor = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$BaslatMenusuYolu = Join-Path $BaslatMenusuKlasor $KisayolAdi

foreach ($yol in @($MasaustuYolu, $BaslatMenusuYolu)) {
    $kisayol = $WshShell.CreateShortcut($yol)
    $kisayol.TargetPath = $ExeHedef
    $kisayol.WorkingDirectory = $HedefKlasor
    $kisayol.Description = "Soruşturma Çelişki ve Delil Analizi (v$Surum)"
    if (Test-Path $IkonHedef) {
        $kisayol.IconLocation = "$IkonHedef,0"
    } else {
        $kisayol.IconLocation = "$ExeHedef,0"
    }
    $kisayol.Save()
}

# Windows Ayarlar > Uygulamalar (HKCU Uninstall) kaydı
$RegYolu = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\SorusturmaCeliskiTespiti"
New-Item -Path $RegYolu -Force | Out-Null
$BoyutKB = [int][math]::Ceiling((Get-Item $ExeHedef).Length / 1KB)
$KaldirKomut = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$KaldirHedef`""

Set-ItemProperty -Path $RegYolu -Name "DisplayName" -Value "Soruşturma Çelişki ve Delil Analizi"
Set-ItemProperty -Path $RegYolu -Name "DisplayVersion" -Value $Surum
Set-ItemProperty -Path $RegYolu -Name "Publisher" -Value "Soruşturma Çelişki Tespiti"
Set-ItemProperty -Path $RegYolu -Name "DisplayIcon" -Value $ExeHedef
Set-ItemProperty -Path $RegYolu -Name "InstallLocation" -Value $HedefKlasor
Set-ItemProperty -Path $RegYolu -Name "InstallDate" -Value (Get-Date -Format "yyyyMMdd")
Set-ItemProperty -Path $RegYolu -Name "UninstallString" -Value $KaldirKomut
Set-ItemProperty -Path $RegYolu -Name "NoModify" -Value 1 -Type DWord
Set-ItemProperty -Path $RegYolu -Name "NoRepair" -Value 1 -Type DWord
Set-ItemProperty -Path $RegYolu -Name "EstimatedSize" -Value $BoyutKB -Type DWord

Write-Host "Kurulum tamamlandı!"
Write-Host "  Uygulama   : $ExeHedef"
Write-Host "  Sürüm      : v$Surum ($BoyutKB KB)"
Write-Host "  Masaüstü   : $MasaustuYolu"
Write-Host "  Başlat     : $BaslatMenusuYolu"
Write-Host "  Kaldırma   : Windows Ayarlar > Uygulamalar > Soruşturma Çelişki ve Delil Analizi"
