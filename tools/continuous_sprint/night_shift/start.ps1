# Local-only supervisor. Keeps the PC awake while this session is running.
param(
    [string]$StateDir = (Join-Path $env:LOCALAPPDATA "SR3NightShift"),
    [ValidateRange(0.01,24)][double]$Hours = 8,
    [string[]]$Source = @(),
    [switch]$InventoryOnly,
    [switch]$ExtractOnly,
    [switch]$RetryBlocked,
    [ValidateRange(0,100000)][int]$MaxJobs = 0
)
$ErrorActionPreference = "Stop"
$config = Get-Content -Raw (Join-Path $StateDir "config.json") | ConvertFrom-Json
$runner = Join-Path $config.repo "tools\continuous_sprint\night_shift.py"
$started = [DateTime]::UtcNow
$server = $null
$code = 0
$lockPath = Join-Path $StateDir "launcher.lock"
$launcherLock = [IO.File]::Open($lockPath,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
if (-not ("NightShiftPower" -as [type])) {
    Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class NightShiftPower {
    [DllImport("kernel32.dll")]
    public static extern uint SetThreadExecutionState(uint flags);
}
"@
}
try {
    [void][NightShiftPower]::SetThreadExecutionState([uint32]2147483649)
    Remove-Item (Join-Path $StateDir "STOP") -ErrorAction SilentlyContinue
    if ($config.llama_server -and -not $ExtractOnly -and -not $InventoryOnly) {
        $uri = [uri]$config.endpoint
        if ($uri.Host -notin @("127.0.0.1","localhost","[::1]","::1")) { throw "Nonlocal endpoint refused" }
        $modelHash = (Get-FileHash $config.model_file -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($modelHash -ne $config.model_identity) { throw "Model changed; rerun setup and qualification." }
        $healthy = $false
        try { Invoke-RestMethod -Uri ($config.endpoint.TrimEnd('/') + "/models") -TimeoutSec 3 | Out-Null; $healthy=$true } catch {}
        if ($healthy) { throw "Configured port already in use. Use an explicit external local endpoint configuration or stop the other server." }
        $serverArgs = @("-m",('"' + $config.model_file + '"'),"--host","127.0.0.1","--port",$uri.Port,"-ngl",$config.gpu_layers,"-c",$config.context_size,"--parallel","1","--alias",$config.model)
        $server = Start-Process -FilePath $config.llama_server -ArgumentList $serverArgs -PassThru -WindowStyle Hidden -RedirectStandardOutput (Join-Path $StateDir "llama-stdout.log") -RedirectStandardError (Join-Path $StateDir "llama-stderr.log")
        $until = [DateTime]::UtcNow.AddSeconds(90)
        do {
            if ($server.HasExited) { break }
            try { Invoke-RestMethod -Uri ($config.endpoint.TrimEnd('/') + "/models") -TimeoutSec 3 | Out-Null; $healthy=$true } catch { Start-Sleep -Seconds 2 }
        } until ($healthy -or [DateTime]::UtcNow -ge $until)
        if (-not $healthy) { Write-Warning "Local model unavailable; supervisor will preserve extraction-only output." }
    }
    $attempt=0
    do {
        $remaining=$Hours-([DateTime]::UtcNow-$started).TotalHours
        if ($remaining -le 0) { break }
        $argsList=@($runner,"run","--repo",$config.repo,"--source-dir",$config.source_dir,
                    "--state-dir",$config.state_dir,"--hours",([string]::Format([Globalization.CultureInfo]::InvariantCulture,"{0}",$remaining)),
                    "--cpu-workers",$config.cpu_workers,"--min-free-gb",$config.min_free_gb,
                    "--max-input-bytes",$config.max_input_bytes,"--max-jobs",$MaxJobs,
                    "--model",$config.model,"--model-identity",$config.model_identity)
        if ($config.endpoint) { $argsList+=@("--endpoint",$config.endpoint) }
        if ($config.acceptance_inputs) { $argsList+=@("--acceptance-inputs",$config.acceptance_inputs) }
        if ($config.ocr) { $argsList+="--ocr" }
        if ($config.tables) { $argsList+="--tables" }
        if ($InventoryOnly) { $argsList+="--inventory-only" }
        if ($ExtractOnly) { $argsList+="--extract-only" }
        if ($RetryBlocked -and $attempt -eq 0) { $argsList+="--retry-blocked" }
        foreach ($s in $Source) { $argsList+=@("--source",$s) }
        & $config.python @argsList
        $code=$LASTEXITCODE
        if ($code -eq 0) { break }
        $attempt++
        if ($attempt -lt 2) { Write-Warning "Supervisor exited $code; resuming once from SQLite."; Start-Sleep -Seconds 3 }
    } while ($attempt -lt 2 -and -not (Test-Path (Join-Path $StateDir "STOP")))
    if ($code -ne 0) { throw "Supervisor failed; see console and private state." }
    Write-Host "Report: $(Join-Path $StateDir 'morning-report.json')"
} finally {
    if ($server -and -not $server.HasExited) { Stop-Process -Id $server.Id -ErrorAction SilentlyContinue }
    [void][NightShiftPower]::SetThreadExecutionState([uint32]2147483648)
    $launcherLock.Dispose()
}
