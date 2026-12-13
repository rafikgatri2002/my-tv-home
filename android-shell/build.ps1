# Build + sign the my-tv-home APK (manual pipeline: aapt2 -> javac -> d8 -> zipalign -> apksigner).
# No Gradle/AGP, so it is unaffected by the JDK version. Keystore persists for updates.
$ErrorActionPreference = "Stop"
$ROOT = "C:\Users\rgatr\Downloads\my-tv-home"
$SH   = "$ROOT\android-shell"
$SDK  = "$ROOT\tools\android-sdk"
$BT   = "$SDK\build-tools\34.0.0"
$PLAT = "$SDK\platforms\android-34\android.jar"
$JDK = (Get-ChildItem "$ROOT\tools\jdk17" -Directory -ErrorAction SilentlyContinue | Where-Object { Test-Path "$($_.FullName)\bin\javac.exe" } | Select-Object -First 1).FullName
if (-not $JDK) { $JDK = "C:\Program Files\Java\jdk-26" }
$env:JAVA_HOME = $JDK
$javac     = "$JDK\bin\javac.exe"
$keytool   = "$JDK\bin\keytool.exe"
$aapt2     = "$BT\aapt2.exe"
$zipalign  = "$BT\zipalign.exe"
$apksigner = "$BT\apksigner.bat"
$d8        = "$BT\d8.bat"

$BUILD = "$SH\build"
Remove-Item -Recurse -Force $BUILD -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$BUILD\gen","$BUILD\classes","$BUILD\dex","$BUILD\assets" | Out-Null

Write-Output "1/8 copy web assets"
Copy-Item -Recurse -Force "$ROOT\app\*" "$BUILD\assets\"

Write-Output "2/8 aapt2 compile"
& $aapt2 compile --dir "$SH\res" -o "$BUILD\res.zip"
if ($LASTEXITCODE) { throw "aapt2 compile failed" }

Write-Output "3/8 aapt2 link"
& $aapt2 link -o "$BUILD\base.apk" -I "$PLAT" --manifest "$SH\AndroidManifest.xml" `
    --java "$BUILD\gen" --min-sdk-version 23 --target-sdk-version 30 `
    --version-code 1 --version-name 1.0 -A "$BUILD\assets" "$BUILD\res.zip"
if ($LASTEXITCODE) { throw "aapt2 link failed" }

Write-Output "4/8 javac"
$srcs = @("$BUILD\gen\com\mytvhome\app\R.java", "$SH\src\com\mytvhome\app\MainActivity.java")
& $javac -source 17 -target 17 -encoding UTF-8 -classpath "$PLAT" -d "$BUILD\classes" $srcs
if ($LASTEXITCODE) { throw "javac failed" }

Write-Output "5/8 d8 -> dex"
$classes = Get-ChildItem -Recurse "$BUILD\classes" -Filter *.class | ForEach-Object { $_.FullName }
& $d8 --min-api 23 --lib "$PLAT" --output "$BUILD\dex" $classes
if ($LASTEXITCODE) { throw "d8 failed" }

Write-Output "6/8 add classes.dex to apk"
py "$ROOT\tools\adddex.py" "$BUILD\base.apk" "$BUILD\dex\classes.dex"
if ($LASTEXITCODE) { throw "add dex failed" }

Write-Output "7/8 zipalign"
& $zipalign -f 4 "$BUILD\base.apk" "$BUILD\aligned.apk"
if ($LASTEXITCODE) { throw "zipalign failed" }

Write-Output "8/8 sign"
$ks = "$SH\debug.keystore"
if (-not (Test-Path $ks)) {
    & $keytool -genkeypair -keystore $ks -alias mytvhome -keyalg RSA -keysize 2048 `
        -validity 10000 -storepass android -keypass android -dname "CN=my-tv-home, O=my-tv-home"
}
& $apksigner sign --ks $ks --ks-pass pass:android --key-pass pass:android --out "$BUILD\my-tv-home.apk" "$BUILD\aligned.apk"
if ($LASTEXITCODE) { throw "apksigner failed" }
& $apksigner verify "$BUILD\my-tv-home.apk"
if ($LASTEXITCODE) { throw "apksigner verify failed" }

$apk = Get-Item "$BUILD\my-tv-home.apk"
Write-Output ("OK: " + $apk.FullName + "  (" + [math]::Round($apk.Length/1KB) + " KB)")
