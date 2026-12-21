# Soruşturma Çelişki ve Delil Analizi — Kullanıcı Bazlı Kaldırma Betiği

$ErrorActionPreference = "Continue"

$HedefKlasor = Join-Path $env:LOCALAPPDATA "Programs\SorusturmaCeliskiTespiti"
$KisayolAdi = "Soruşturma Çelişki Tespiti.lnk"
$MasaustuYolu = Join-Path ([Environment]::GetFolderPath("Desktop")) $KisayolAdi
$BaslatMenusuYolu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$KisayolAdi"
$RegYolu = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\SorusturmaCeliskiTespiti"

# Çalışan süreç varsa kapat
Get-Process -Name "SorusturmaCeliskiTespiti" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 300

# Kısayolları ve kayıt defteri girdisini sil
foreach ($yol in @($MasaustuYolu, $BaslatMenusuYolu)) {
    if (Test-Path $yol) {
        Remove-Item -Force -Path $yol -ErrorAction SilentlyContinue
    }
}

if (Test-Path $RegYolu) {
    Remove-Item -Recurse -Force -Path $RegYolu -ErrorAction SilentlyContinue
}

# Kurulum klasörünü temizle (kendi içinden çalıştırıldıysa kısa gecikmeli sil)
if (Test-Path $HedefKlasor) {
    $cmd = "ping -n 2 127.0.0.1 >nul & rmdir /s /q `"$HedefKlasor`""
    Start-Process -FilePath "cmd.exe" -ArgumentList "/c $cmd" -WindowStyle Hidden
}

Write-Host "Soruşturma Çelişki ve Delil Analizi kaldırıldı."
