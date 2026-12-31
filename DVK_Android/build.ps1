param([switch]$InitKey,
      [string]$Sdk = $env:ANDROID_HOME,
      [string]$Jdk = $env:JAVA_HOME,
      [string]$KeyDir = (Join-Path $env:LOCALAPPDATA 'DVK\signing'))
$ErrorActionPreference = 'Stop'
if (!$Sdk) { $Sdk = "${env:ProgramFiles(x86)}\Android\android-sdk" }
if (!$Jdk) { $Jdk = "$env:ProgramFiles\Java\jdk-18.0.1.1" }
$bt = "$Sdk\build-tools\35.0.0"
$android = "$Sdk\platforms\android-35\android.jar"
$java = "$Jdk\bin\java.exe"
$ks = Join-Path $KeyDir 'dvk-release.p12'
$pw = Join-Path $KeyDir 'password.dpapi'
function Run([string]$exe) {
    & $exe @args
    if ($LASTEXITCODE -ne 0) { throw "$exe failed ($LASTEXITCODE)" }
}
if ($InitKey) {
    if (Test-Path $ks) { throw "Signing identity already exists. Refusing to overwrite." }
    New-Item -ItemType Directory -Force $KeyDir | Out-Null
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $env:DVK_SIGN_PASS = [Convert]::ToBase64String($bytes)
    try {
        if (Test-Path $pw) {
            $secret = Get-Content $pw | ConvertTo-SecureString
            $env:DVK_SIGN_PASS = [Net.NetworkCredential]::new('', $secret).Password
        } else {
            ConvertTo-SecureString $env:DVK_SIGN_PASS -AsPlainText -Force | ConvertFrom-SecureString | Set-Content $pw
        }
        Run "$Jdk\bin\keytool.exe" -genkeypair -storetype PKCS12 -keystore $ks -alias dvk -keyalg RSA -keysize 3072 -validity 12000 -dname 'CN=DVK Android Release' '-storepass:env' DVK_SIGN_PASS -noprompt
    } finally { Remove-Item Env:DVK_SIGN_PASS -ErrorAction SilentlyContinue }
    Write-Host "Created signing identity in $KeyDir. Keep a secure backup."
    return
}
if (!(Test-Path $ks)) { throw 'Missing signing key. Restore it or use -InitKey for the first release only.' }
Push-Location $PSScriptRoot
try {
    foreach ($file in 'index.html','app.js','style.css','input.js','engine.js','temperature-labels.js','mainplots.js','polar.js','zij.js','project.js','heatmap.js','exports.js') {
        if (!(Test-Path "assets\$file")) { throw "Missing asset $file" }
    }
    [xml]$manifest = Get-Content AndroidManifest.xml -Raw
    $name = "DVK_GUI_Android_$($manifest.manifest.versionName).apk"
    $work = Join-Path $PSScriptRoot ('.build\' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path "$work\classes","$work\dex",'release' | Out-Null
    Run "$bt\aapt2.exe" compile --dir res -o "$work\res.zip"
    Run "$bt\aapt2.exe" link -I $android --manifest AndroidManifest.xml -A assets -o "$work\raw.apk" "$work\res.zip"
    Run "$Jdk\bin\javac.exe" -encoding UTF-8 -source 8 -target 8 -bootclasspath "$bt\core-lambda-stubs.jar;$android" -d "$work\classes" src/MainActivity.java src/UpdateCheck.java
    Run "$Jdk\bin\jar.exe" cf "$work\classes.jar" -C "$work\classes" .
    Run $java -cp "$bt\lib\d8.jar" com.android.tools.r8.D8 --release --min-api 26 --lib $android --output "$work\dex" "$work\classes.jar"
    Push-Location "$work\dex"
    try { Run "$bt\aapt.exe" add "$work\raw.apk" classes.dex } finally { Pop-Location }
    Run "$bt\zipalign.exe" -f 4 "$work\raw.apk" "$work\aligned.apk"
    $secret = Get-Content $pw | ConvertTo-SecureString
    $env:DVK_SIGN_PASS = [Net.NetworkCredential]::new('', $secret).Password
    try {
        Run $java -jar "$bt\lib\apksigner.jar" sign --ks $ks --ks-key-alias dvk --ks-pass env:DVK_SIGN_PASS --v4-signing-enabled false --out "$work\$name" "$work\aligned.apk"
    } finally { Remove-Item Env:DVK_SIGN_PASS -ErrorAction SilentlyContinue }
    Run "$bt\zipalign.exe" -c 4 "$work\$name"
    Run $java -jar "$bt\lib\apksigner.jar" verify --verbose --print-certs "$work\$name"
    Run "$bt\aapt.exe" dump badging "$work\$name"
    Copy-Item "$work\$name" "release\$name" -Force
    "$((Get-FileHash "release\$name").Hash.ToLowerInvariant())  $name" | Set-Content release/SHA256SUMS.txt -Encoding ascii
    $archive = [IO.Path]::ChangeExtension($name, '.zip')
    $examples = New-Item -ItemType Directory -Path "$work\examples"
    Copy-Item -LiteralPath '..\examples\R1.csv','..\examples\R2.csv','..\examples\lab_field.csv','..\examples\temperatures.csv' -Destination $examples.FullName
    Compress-Archive -LiteralPath @("release\$name", 'release\SHA256SUMS.txt',
        'release\INSTALL.txt', $examples.FullName) -DestinationPath "release\$archive" -Force
    Write-Host "Distribution ready: $PSScriptRoot\release\$archive"
} finally { Pop-Location }




