param([string]$Destination = "$PSScriptRoot\dist")
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $env:PYINSTALLER_CONFIG_DIR = "$PSScriptRoot\build\cache"
    py -3.12 -m PyInstaller --onefile --windowed --noupx --noconfirm --clean --name QuestCloner --icon tools\QuestCloner.ico --add-data "tools;tools" --distpath $Destination main.py
    if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }
} finally {
    Pop-Location
}
