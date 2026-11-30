$ErrorActionPreference = 'Stop'

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw 'Python was not found on PATH. Install Python 3.12, reopen PowerShell, then run this script again.'
}

$repoRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'

if (-not (Test-Path $venvPython)) {
    python -m venv (Join-Path $repoRoot '.venv')
}

& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r (Join-Path $repoRoot 'requirements.txt')

Write-Host ''
Write-Host 'Setup finished. Activate the environment in this PowerShell window with:'
Write-Host '.\.venv\Scripts\Activate.ps1'
Write-Host 'Then copy .env.example to .env and add a UN Comtrade key only if you have one.'
