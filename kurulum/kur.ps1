# Burki Yaz (internetsiz Türkçe sesle yazma): kurulum (Windows 10 / 11)
# KUR.bat bunu çalıştırır. Yalnız bu klasöre ve senin kullanıcı hesabına kurar; sistem ayarına dokunmaz.
#   -Dene          : hiçbir şey indirmeden ne yapılacağını gösterir
#   -Model base    : hızlı küçük model (145 MB); small (484 MB, varsayılan); medium (1,5 GB, doğru ama yavaş)
#   -Sessiz        : hiçbir şey sormaz (Python yoksa kurmadan durur, sonda programı açmaz)
param([switch]$Dene, [ValidateSet("base", "small", "medium")][string]$Model = "small", [switch]$Sessiz)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Kok = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Kok ".venv"
$Adim = 0
function Baslik($t) { $script:Adim++; Write-Host ""; Write-Host "[$script:Adim/5] $t" -ForegroundColor Yellow }
function Tamam($t) { Write-Host "   + $t" -ForegroundColor Green }
function Bilgi($t) { Write-Host "   $t" }
function Sor($t) { if ($Sessiz) { Bilgi "(sessiz kip) soru: $t -> hayır"; return $false }; if ($Dene) { Bilgi "(deneme) soru: $t -> evet sayıldı"; return $true }; $c = Read-Host "   $t [E/H]"; return $c -match '^[eEyY]' }

Write-Host "Burki Yaz · internetsiz Türkçe sesle yazma · kurulum" -ForegroundColor Cyan
Write-Host "Klasör: $Kok"
if ($Dene) { Write-Host "DENEME KİPİ: hiçbir şey indirilmeyecek, kurulmayacak." -ForegroundColor Magenta }

# ------------------------------------------------------------------ 1. bilgisayar
Baslik "Bilgisayar denetleniyor"
$os = Get-CimInstance Win32_OperatingSystem
$ram = [math]::Round($os.TotalVisibleMemorySize / 1MB)
$disk = [math]::Round((Get-PSDrive ($Kok.Substring(0, 1))).Free / 1GB)
Bilgi "Bellek: $ram GB · bu diskte boş yer: $disk GB"
if ($ram -lt 8) { Write-Host "   ! 8 GB'tan az bellek: base modeli önerilir (KUR.bat -Model base)." -ForegroundColor Red }
if ($disk -lt 4) { Write-Host "   ! En az 4 GB boş yer gerekiyor." -ForegroundColor Red; if (-not $Dene) { exit 1 } }
Tamam "uygun"

# ------------------------------------------------------------------ 2. Python
Baslik "Python aranıyor (3.11 – 3.14)"
$Py = $null
foreach ($s in "3.12", "3.13", "3.11", "3.14") {
    try { $y = & py "-$s" -c "import sys;print(sys.executable)" 2>$null; if ($LASTEXITCODE -eq 0 -and $y) { $Py = $y.Trim(); break } } catch {}
}
if (-not $Py) {
    try { $y = & python -c "import sys;print(sys.executable) if (3,11)<=sys.version_info[:2]<=(3,14) else None" 2>$null; if ($y -and $y.Trim() -ne "None") { $Py = $y.Trim() } } catch {}
}
if (-not $Py) {
    Bilgi "Python bulunamadı."
    if (Sor "Python 3.12 senin hesabına kurulsun mu? (winget, python.org'un resmi paketi, ~30 MB)") {
        if (-not $Dene) {
            winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
            $Py = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"
        }
    } else { Write-Host "Python olmadan kurulum sürmez. python.org'dan 3.12 kurup yeniden çalıştır." -ForegroundColor Red; exit 1 }
}
Tamam "Python: $Py"

# ------------------------------------------------------------------ 3. Python paketleri
Baslik "Python ortamı ve paketler (torch işlemci sürümü + whisper, ~400 MB)"
$VPy = Join-Path $Venv "Scripts\python.exe"
if ($Dene) { Bilgi "(deneme) $Venv kurulacak; torch (işlemci) ve requirements.txt paketleri yüklenecek" }
else {
    if (-not (Test-Path $VPy)) { & $Py -m venv $Venv }
    & $VPy -m pip install --upgrade pip --quiet
    & $VPy -m pip install torch --index-url https://download.pytorch.org/whl/cpu --quiet
    & $VPy -m pip install -r (Join-Path $Kok "requirements.txt") --quiet
    if ($LASTEXITCODE -ne 0) { Write-Host "Paketler kurulamadı. İnternet bağlantını kontrol edip yeniden dene." -ForegroundColor Red; exit 1 }
}
Tamam "paketler hazır"

# ------------------------------------------------------------------ 4. ses modeli
Baslik "Ses modeli: whisper $Model (MIT lisanslı; bir kez iner, sonra internet gerekmez)"
$Onbellek = Join-Path $env:USERPROFILE ".cache\whisper\$Model.pt"
if (Test-Path $Onbellek) { Bilgi "zaten var: $Onbellek" }
elseif ($Dene) { Bilgi "(deneme) indirilecek: whisper $Model -> $Onbellek" }
else {
    & $VPy -c "import whisper; whisper.load_model('$Model', device='cpu')"
    if ($LASTEXITCODE -ne 0) { Write-Host "Model indirilemedi." -ForegroundColor Red; exit 1 }
}
Tamam "ses modeli hazır"

# ------------------------------------------------------------------ 5. kısayollar ve ayar
Baslik "Masaüstü ve Başlat menüsü kısayolu"
$Pyw = Join-Path $Venv "Scripts\pythonw.exe"
$Uyg = Join-Path $Kok "burki_yaz\uygulama.py"
$Simge = Join-Path $Kok "burki_yaz\simgeler\hazir.ico"
$Yerler = @([Environment]::GetFolderPath("Desktop"), (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"))
if (Sor "Bilgisayar açılınca Burki Yaz da kendiliğinden açılsın mı?") { $Yerler += (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup") }
foreach ($y in $Yerler) {
    $lnk = Join-Path $y "Burki Yaz.lnk"
    if ($Dene) { Bilgi "(deneme) kısayol: $lnk"; continue }
    $s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
    $s.TargetPath = $Pyw; $s.Arguments = "`"$Uyg`""; $s.WorkingDirectory = (Join-Path $Kok "burki_yaz")
    $s.IconLocation = $Simge; $s.Description = "Burki Yaz: internetsiz Türkçe sesle yazma"; $s.Save()
}
if (-not $Dene) {
    $Veri = Join-Path $env:APPDATA "BurkiYaz"
    New-Item -ItemType Directory -Force $Veri | Out-Null
    $AyarYol = Join-Path $Veri "ayarlar.json"
    if (-not (Test-Path $AyarYol)) { [IO.File]::WriteAllText($AyarYol, "{`"model`": `"$Model`"}") }
}
Tamam "masaüstünde 'Burki Yaz' kısayolu"

Write-Host ""
Write-Host "KURULUM BİTTİ." -ForegroundColor Green
Write-Host "Açmak için: masaüstündeki 'Burki Yaz' simgesine çift tıkla."
Write-Host "Yazmak için: imleci yazacağın yere koy, Ctrl + Shift + Y'ye BASILI TUT, konuş, bırak."
Write-Host "Bundan sonra internet gerekmez; sesin bilgisayarından çıkmaz."
if (-not $Dene -and (Sor "Şimdi açılsın mı?")) { Start-Process $Pyw -ArgumentList "`"$Uyg`"" -WorkingDirectory (Join-Path $Kok "burki_yaz") }
