# Windows PowerShell: .\scripts\setup.ps1 [--all|--blender|--fonts|--system|--dev]
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) { & py -3 scripts/setup.py @args; exit $LASTEXITCODE }
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { Write-Host "Instale Python 3.10+: winget install Python.Python.3.13"; exit 1 }
& python scripts/setup.py @args
exit $LASTEXITCODE
