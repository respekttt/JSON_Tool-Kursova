# Збірка JSON Tool без Maven/Gradle: потрібен лише JDK 21.
# Результат: build\jar\JSONTool.jar і build\dist\JSONTool\JSONTool.exe (з вбудованим JRE).
param([switch]$NoExe)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force build\classes, build\test | Out-Null

$main = Get-ChildItem -Recurse src\main\java -Filter *.java | ForEach-Object FullName
javac -encoding UTF-8 --release 21 -d build\classes $main
if ($LASTEXITCODE) { throw 'Помилка компіляції' }

$tests = Get-ChildItem -Recurse src\test\java -Filter *.java | ForEach-Object FullName
javac -encoding UTF-8 -cp build\classes -d build\test $tests
if ($LASTEXITCODE) { throw 'Помилка компіляції тестів' }
java "-Dstdout.encoding=UTF-8" -cp "build\classes;build\test" ua.kpi.jsontool.AllTests
if ($LASTEXITCODE) { throw 'Тести не пройшли' }

New-Item -ItemType Directory -Force build\jar | Out-Null
jar --create --file build\jar\JSONTool.jar --main-class ua.kpi.jsontool.ui.App -C build\classes .
if ($NoExe) { exit 0 }

# --input має містити лише jar: jpackage копіює весь каталог у застосунок
jpackage --type app-image --name JSONTool --app-version 1.0 --vendor "KPI IA-44" `
    --input build\jar --main-jar JSONTool.jar --main-class ua.kpi.jsontool.ui.App `
    --add-modules java.desktop --dest build\dist --java-options "-Dfile.encoding=UTF-8"
if ($LASTEXITCODE) { throw 'jpackage не зміг зібрати застосунок' }
Copy-Item -Recurse samples build\dist\JSONTool\samples
Write-Host "Готово: build\dist\JSONTool\JSONTool.exe"
