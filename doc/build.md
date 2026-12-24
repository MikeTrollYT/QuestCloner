# Build from source

[Español](es/build.md)

Use Windows x64, Python 3.12 and the Python launcher. Install dependencies once or use a local wheel directory. Runtime tools are in `herramientas`.

```powershell
git clone https://github.com/MikeTrollYT/QuestCloner.git
Set-Location QuestCloner
py -3.12 -m pip install PyQt6==6.11.0 PyInstaller==6.22.3
.\build.ps1
Start-Process .\dist\QuestCloner.exe -ArgumentList '--autoprueba' -Wait
Get-Content .\QuestCloner-autoprueba.txt -Encoding UTF8
```

The build runs the unit suite and a split APK integration test. The self-test uses synthetic files and a temporary signing key without touching a headset.

## Documentation

Install Zensical in a compatible Python environment. Run `zensical serve` from the repository root for live preview or `zensical build` for static output in `site/`. Keep matching English and Spanish filenames under `doc/` and `doc/es/`.
