# 编译固件：powershell -NoProfile -ExecutionPolicy Bypass -File build.ps1
$env:IDF_TOOLS_PATH = "C:\esp\.espressif"
$env:IDF_PATH = "C:\esp\esp-idf-v5.5.1"
$env:IDF_GITHUB_ASSETS = "dl.espressif.cn/github_assets"
. "$env:IDF_PATH\export.ps1" | Out-Null
Set-Location $PSScriptRoot
idf.py set-target esp32c3 2>&1 | Select-Object -Last 3
idf.py build 2>&1 | Tee-Object -FilePath build.log | Select-Object -Last 25
