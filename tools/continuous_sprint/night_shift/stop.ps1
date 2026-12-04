param([string]$StateDir = (Join-Path $env:LOCALAPPDATA "SR3NightShift"))
New-Item -ItemType File -Force -Path (Join-Path $StateDir "STOP") | Out-Null
Write-Host "Stop requested. The supervisor will finish its current bounded operation and checkpoint."
