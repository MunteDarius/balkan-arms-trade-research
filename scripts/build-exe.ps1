param(
    [ValidateSet('onedir', 'onefile')]
    [string]$Mode = 'onedir'
)

$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot

# Qt's Windows wheels contain deeply nested QML paths. Map long checkout paths
# to an unused drive letter temporarily to avoid Windows' legacy MAX_PATH limit.
if ($projectRoot.Length -gt 100 -and -not $env:BALKAN_BUILD_SHORT_PATH) {
    $driveLetter = @('R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z') |
        Where-Object { -not (Get-PSDrive -Name $_ -ErrorAction SilentlyContinue) } |
        Select-Object -First 1
    if ($driveLetter) {
        $driveName = $driveLetter + ':'
        $shortRoot = $driveName + '\'
        & subst.exe $driveName $projectRoot
        if ($LASTEXITCODE -ne 0) { throw 'Could not create a temporary short drive path for the build.' }
        try {
            $env:BALKAN_BUILD_SHORT_PATH = '1'
            & (Join-Path $shortRoot 'scripts\build-exe.ps1') -Mode $Mode
            if ($LASTEXITCODE -ne 0) { throw "Short-path build failed with exit code $LASTEXITCODE." }
        }
        finally {
            Remove-Item Env:BALKAN_BUILD_SHORT_PATH -ErrorAction SilentlyContinue
            & subst.exe $driveName /D
        }
        return
    }
}

$venvPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
$venvPyInstaller = Join-Path $projectRoot '.venv\Scripts\pyinstaller.exe'

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw 'Python 3.12 was not found on PATH. Install it, open a new PowerShell window, then retry.'
}

if (-not (Test-Path $venvPython)) {
    python -m venv (Join-Path $projectRoot '.venv')
}

& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not upgrade pip in the project environment.' }
& $venvPython -m pip install -r (Join-Path $projectRoot 'requirements-app.txt')
if ($LASTEXITCODE -ne 0) { throw 'Could not install desktop app dependencies.' }

if (-not (Test-Path $venvPyInstaller)) {
    throw 'PyInstaller was not installed into the project environment.'
}

Push-Location $projectRoot
try {
    $bundleFlag = "--$Mode"
    & $venvPyInstaller --noconfirm --clean $bundleFlag --windowed --name BalkanArmsResearch (Join-Path $projectRoot 'app.py')
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE. Review the build output for missing package resources."
    }
}
finally {
    Pop-Location
}
