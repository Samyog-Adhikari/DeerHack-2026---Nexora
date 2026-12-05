<#
.SYNOPSIS
    Start the SAJAK API on Windows.

.DESCRIPTION
    Creates apps/api/.venv only when it is missing, installs
    apps/api/requirements.txt only when it changed, then serves the API and the
    static site at http://127.0.0.1:8000/.

    This script never writes or overwrites environment files. Put local
    overrides in your shell or in .env files you create yourself.

.PARAMETER Port
    TCP port for Uvicorn. Default 8000.

.PARAMETER HostAddress
    Bind address. Default 127.0.0.1 (loopback only).

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\start-sajak.ps1
#>
[CmdletBinding()]
param(
    [int]$Port = 8000,
    [string]$HostAddress = "127.0.0.1"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$venvPath = Join-Path $root "apps/api/.venv"
$python = Join-Path $venvPath "Scripts/python.exe"
$requirements = Join-Path $root "apps/api/requirements.txt"
$appDir = Join-Path $root "apps/api"

if (-not (Test-Path $requirements)) {
    throw "Missing $requirements. Run this script from the repository root."
}

if (-not (Test-Path $python)) {
    $basePython = Get-Command python -ErrorAction SilentlyContinue
    if (-not $basePython) {
        throw "Python 3 is required but 'python' was not found on PATH."
    }
    Write-Host "Creating virtual environment at apps/api/.venv ..."
    & python -m venv $venvPath
    if ($LASTEXITCODE -ne 0) { throw "Could not create the virtual environment." }
}

$stamp = Join-Path $venvPath ".requirements.stamp"
$needsInstall = $true
if ((Test-Path $stamp) -and (Test-Path $requirements)) {
    $needsInstall = (Get-Item $requirements).LastWriteTimeUtc -gt (Get-Item $stamp).LastWriteTimeUtc
}

if ($needsInstall) {
    Write-Host "Installing API dependencies from apps/api/requirements.txt ..."
    $pipExe = Join-Path $venvPath "Scripts/pip.exe"
    if (Test-Path $pipExe) {
        & $python -m pip install --upgrade pip --quiet
        & $python -m pip install -r $requirements
    }
    else {
        & python -m uv pip install --python $python -r $requirements
    }
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
    Set-Content -Path $stamp -Value (Get-Date -Format o)
}
else {
    Write-Host "API dependencies are up to date."
}

$baseUrl = "http://${HostAddress}:$Port"
Write-Host ""
Write-Host "SAJAK API starting on $baseUrl"
Write-Host "  service root:     $baseUrl/"
Write-Host "  health:          $baseUrl/health"
Write-Host "  status:          $baseUrl/api/v1/status"
Write-Host "  Next.js app:     http://127.0.0.1:3000  (run 'pnpm dev' separately, optional)"
Write-Host ""

& $python -m uvicorn app.main:app --app-dir $appDir --host $HostAddress --port $Port
exit $LASTEXITCODE
