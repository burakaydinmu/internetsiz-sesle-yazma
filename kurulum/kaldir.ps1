# Burki Yaz: kaldırma. Her adım sorulur; Python'a dokunulmaz.
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Kok = Split-Path -Parent $PSScriptRoot
function Sor($t) { (Read-Host "$t [E/H]") -match '^[eEyY]' }

Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$Kok*" } | Stop-Process -Force
$lnkler = @((Join-Path ([Environment]::GetFolderPath("Desktop")) "Burki Yaz.lnk"),
            (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Burki Yaz.lnk"),
            (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup\Burki Yaz.lnk"))
foreach ($l in $lnkler) { if (Test-Path $l) { Remove-Item $l; Write-Host "kaldırıldı: $l" } }

if (Sor "Python ortamı (.venv, ~1 GB) silinsin mi?") {
    Remove-Item (Join-Path $Kok ".venv") -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "silindi."
}
if (Sor "Ayarlar, sözlük ve günlük (%APPDATA%\BurkiYaz) silinsin mi?") {
    Remove-Item (Join-Path $env:APPDATA "BurkiYaz") -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "silindi."
}
Write-Host "Ses modelleri başka programlarca da kullanılabildiği için silinmedi: $env:USERPROFILE\.cache\whisper"
Write-Host "Bitti. Bu klasörü artık silebilirsin."
