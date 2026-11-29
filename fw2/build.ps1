# 知时 V2 固件编译：ESP-IDF 6.1 + xiaozhi-esp32，板型 zhishi-s3-eink，中文
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\myl\Claude_Work\projects\eink-thermo-clock\fw2\build.ps1
$ErrorActionPreference = "Continue"
foreach ($v in "MSYSTEM","MSYSTEM_PREFIX","MINGW_PREFIX","MSYSTEM_CHOST","MSYSTEM_CARCH","MINGW_CHOST","MINGW_PACKAGE_PREFIX") { Remove-Item "Env:$v" -ErrorAction SilentlyContinue }
$env:PATH = (($env:PATH -split ";") | Where-Object { $_ -notmatch "\\Git\\(usr|mingw64)"}) -join ";"
$env:IDF_TOOLS_PATH = "C:\esp\.espressif"
$env:IDF_PATH = "C:\esp\esp-idf-v6.1"
$log = Join-Path $PSScriptRoot "build.log"
. "$env:IDF_PATH\export.ps1" *> $log
Set-Location (Join-Path $PSScriptRoot "xiaozhi")
python scripts/build.py zhishi-s3-eink --language zh-CN *>> $log
$code = $LASTEXITCODE
Add-Content $log "BUILD_EXIT $code"
Get-Content $log -Tail 40
exit $code
