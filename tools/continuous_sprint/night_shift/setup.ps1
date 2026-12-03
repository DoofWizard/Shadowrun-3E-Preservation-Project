# Setup only; does not invoke Codex or Work, download sources or change Git.
param(
    [Parameter(Mandatory=$true)][string]$SourceDir,
    [string]$StateDir = (Join-Path $env:LOCALAPPDATA "SR3NightShift"),
    [string]$LlamaServer = "",
    [string]$ModelFile = "",
    [string]$Endpoint = "",
    [string]$ModelName = "local",
    [string]$AcceptanceInputs = "",
    [switch]$EnableOCR
)
$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$SourceDir = (Resolve-Path $SourceDir).Path
if ($AcceptanceInputs) { $AcceptanceInputs = (Resolve-Path $AcceptanceInputs).Path }
$StateDir = [IO.Path]::GetFullPath($StateDir)
$repoPrefix = $repo.TrimEnd('\') + '\'
if ($StateDir.Equals($repo,[StringComparison]::OrdinalIgnoreCase) -or
    $StateDir.StartsWith($repoPrefix,[StringComparison]::OrdinalIgnoreCase)) { throw "State must be outside the repo." }
if (($LlamaServer -eq "") -ne ($ModelFile -eq "")) { throw "Provide both LlamaServer and ModelFile, or neither." }
if ($LlamaServer) {
    $LlamaServer = (Resolve-Path $LlamaServer).Path
    $ModelFile = (Resolve-Path $ModelFile).Path
    if (-not $Endpoint) { $Endpoint = "http://127.0.0.1:8088/v1" }
}
if ($Endpoint -and $Endpoint -notmatch '^http://(127\.0\.0\.1|localhost|\[::1\]):\d+/v1/?$') { throw "Only loopback model endpoints are allowed." }
New-Item -ItemType Directory -Force -Path $StateDir | Out-Null
$venv = Join-Path $StateDir "venv"
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
    py -3.12 -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "Install Python 3.12 and the Python launcher first." }
}
$python = Join-Path $venv "Scripts\python.exe"
& $python -m pip install -r (Join-Path $PSScriptRoot "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
& $python -m unittest discover -s (Join-Path $repo "tools\continuous_sprint") -p "test_night_shift.py" -v
if ($LASTEXITCODE -ne 0) { throw "Night Shift contract tests failed." }
$modelIdentity = if ($ModelFile) { (Get-FileHash $ModelFile -Algorithm SHA256).Hash.ToLowerInvariant() } else { "external-local-unqualified" }
@{
    repo=$repo; source_dir=$SourceDir; state_dir=$StateDir; python=$python;
    llama_server=$LlamaServer; model_file=$ModelFile; model_identity=$modelIdentity;
    endpoint=$Endpoint; model=$ModelName; acceptance_inputs=$AcceptanceInputs; ocr=[bool]$EnableOCR; tables=$true;
    cpu_workers=3; min_free_gb=5; gpu_layers=99; context_size=16384; max_input_bytes=32000
} | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $StateDir "config.json")
Write-Host "Configured: $StateDir"
Write-Host "Run start.ps1 -StateDir '$StateDir' -InventoryOnly before the overnight campaign."
if (-not $Endpoint) { Write-Warning "No local model configured: extraction-only. Configure a local llama-server/GGUF or loopback endpoint for proposals." }
