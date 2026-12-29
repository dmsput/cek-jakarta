# Bangun APK Cek Jakarta tanpa Android Studio. Perlu: JDK, Python, dan di folder alat\
# isi build-tools (aapt2, d8, zipalign, apksigner) serta platform (android.jar).
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Invoke-Alat($program, [string[]]$isian) {
    & $program @isian
    if ($LASTEXITCODE -ne 0) { throw "$program gagal ($LASTEXITCODE)" }
}

$bt = (Get-ChildItem alat -Recurse -Filter aapt2.exe | Select-Object -First 1).DirectoryName
$jar = (Get-ChildItem alat -Recurse -Filter android.jar | Select-Object -First 1).FullName
if (-not $bt -or -not $jar) { throw 'Alat Android belum ada di folder alat\' }
$jdk = Split-Path (Get-Command javac).Source

if (-not (Test-Path res\values\strings.xml)) { throw 'Jalankan dulu: py -3 siapkan_wifi.py' }

Remove-Item keluar -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force keluar\gen, keluar\kelas, keluar\dex | Out-Null

Invoke-Alat "$bt\aapt2.exe" @('compile', '--dir', 'res', '-o', 'keluar\res.zip')
Invoke-Alat "$bt\aapt2.exe" @('link', '-I', $jar, '--manifest', 'AndroidManifest.xml', '-o', 'keluar\mentah.apk',
    '--min-sdk-version', '26', '--target-sdk-version', '34', '--version-code', '2', '--version-name', '1.1',
    '--java', 'keluar\gen', 'keluar\res.zip')
$sumber = @(Get-ChildItem src, keluar\gen -Recurse -Filter *.java | ForEach-Object FullName)
Invoke-Alat "$jdk\javac.exe" (@('--release', '17', '-encoding', 'utf-8', '-classpath', $jar, '-d', 'keluar\kelas') + $sumber)
$kelas = @(Get-ChildItem keluar\kelas -Recurse -Filter *.class | ForEach-Object FullName)
Invoke-Alat "$jdk\java.exe" (@('-cp', "$bt\lib\d8.jar", 'com.android.tools.r8.D8', '--lib', $jar, '--min-api', '26',
    '--output', 'keluar\dex') + $kelas)
# Ditambahkan dengan zipfile supaya isi lain (resources.arsc) tetap tidak dikompres.
Invoke-Alat 'py' @('-3', '-I', '-c', "import zipfile; z = zipfile.ZipFile('keluar/mentah.apk', 'a', zipfile.ZIP_DEFLATED); z.write('keluar/dex/classes.dex', 'classes.dex'); z.close()")
Invoke-Alat "$bt\zipalign.exe" @('-f', '-p', '4', 'keluar\mentah.apk', 'keluar\rata.apk')

# Kunci tanda tangan dibuat sekali; dengan kunci yang sama APK baru bisa menimpa yang lama di HP.
if (-not (Test-Path kunci.jks)) {
    -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 24 | ForEach-Object { [char]$_ }) |
        Set-Content kunci.sandi -Encoding ascii -NoNewline
    Invoke-Alat "$jdk\keytool.exe" @('-genkeypair', '-keystore', 'kunci.jks', '-storepass:file', 'kunci.sandi',
        '-keypass:file', 'kunci.sandi', '-alias', 'cek', '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000',
        '-dname', 'CN=Cek Jakarta pribadi')
}
Invoke-Alat "$jdk\java.exe" @('-jar', "$bt\lib\apksigner.jar", 'sign', '--ks', 'kunci.jks', '--ks-pass', 'file:kunci.sandi',
    '--out', 'CekJakarta.apk', 'keluar\rata.apk')
Invoke-Alat "$jdk\java.exe" @('-jar', "$bt\lib\apksigner.jar", 'verify', 'CekJakarta.apk')
Invoke-Alat "$bt\aapt2.exe" @('dump', 'badging', 'CekJakarta.apk')
"APK jadi: $PSScriptRoot\CekJakarta.apk ({0:N0} KB)" -f ((Get-Item CekJakarta.apk).Length / 1KB)
