param([string]$Destino = "$PSScriptRoot\dist")
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $env:PYINSTALLER_CONFIG_DIR = "$PSScriptRoot\build\cache"
    py -3.12 -m unittest discover -v
    if ($LASTEXITCODE -ne 0) { throw 'Fallo en las pruebas' }
    py -3.12 -m unittest tests.integracion -v
    if ($LASTEXITCODE -ne 0) { throw 'Fallo en la prueba de APK' }
    py -3.12 -m PyInstaller --onefile --windowed --noupx --noconfirm --clean --name QuestCloner --icon herramientas\QuestCloner.ico --add-data "herramientas;herramientas" --distpath $Destino main.py
    if ($LASTEXITCODE -ne 0) { throw 'Fallo en el empaquetado' }
} finally {
    Pop-Location
}
