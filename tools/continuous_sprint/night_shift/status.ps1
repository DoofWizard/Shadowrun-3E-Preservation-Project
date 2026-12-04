param([string]$StateDir = (Join-Path $env:LOCALAPPDATA "SR3NightShift"))
$report = Get-Content -Raw (Join-Path $StateDir "morning-report.json") | ConvertFrom-Json
$report | Select-Object stop_reason,elapsed_seconds,model_status,formal_acceptance,canonical_records_accepted,routine_codex_calls,work_mode_calls | Format-List
$report.job_counts | Format-List
Write-Host "Detailed report: $(Join-Path $StateDir 'morning-report.json')"
