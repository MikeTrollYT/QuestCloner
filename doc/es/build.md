# Compilar desde el código

[English](../build.md)

Usa Windows x64, Python 3.12 y el lanzador de Python. Instala las dependencias una vez o usa archivos wheel locales. Las herramientas de ejecución están en `herramientas`.

```powershell
git clone https://github.com/MikeTrollYT/QuestCloner.git
Set-Location QuestCloner
py -3.12 -m pip install PyQt6==6.11.0 PyInstaller==6.22.3
.\build.ps1
Start-Process .\dist\QuestCloner.exe -ArgumentList '--autoprueba' -Wait
Get-Content .\QuestCloner-autoprueba.txt -Encoding UTF8
```

La compilación ejecuta las pruebas unitarias y una integración con APK dividido. La autoprueba utiliza archivos sintéticos y una clave temporal sin acceder al visor.

## Documentación

Instala Zensical en un entorno compatible de Python. Ejecuta `zensical serve` desde la raíz para obtener una vista previa o `zensical build` para generar el sitio en `site/`. Mantén los mismos nombres de archivo en `doc/` y `doc/es/`.
