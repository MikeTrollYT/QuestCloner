# Partidas y recuperación

[English](../recovery.md)

**Conserva el original hasta probar el clon.** Desinstalar una app puede borrar las partidas privadas. QuestCloner no puede transferir el almacenamiento privado ni las cuentas en la nube.

## Copiar archivos accesibles

Marca **Copiar partidas externas**. QuestCloner consulta `/sdcard/Android/data/<paquete>/files` y activa **Conservar el original**. El recuento incluye configuraciones y otros archivos. Solo el juego puede confirmar si reconoce la partida.

Si la carpeta está vacía o es inaccesible, se detiene la transferencia. Si cambian los archivos o hay un conflicto en destino, cierra las dos aplicaciones y usa otro ID. Evita compartir el respaldo.

## Almacenamiento local

Abre **Mis copias**. Estas carpetas están en `%APPDATA%\QuestCloner`.

| Carpeta | Contenido |
| --- | --- |
| Copias | APK originales, compilaciones firmadas, OBB y respaldos opcionales en Partidas |
| Iconos | Miniaturas y metadatos |
| keys | Claves y contraseñas protegidas por Windows |
| recuperacion | Última recuperación e identificadores de clones por visor |
| logs | Historial de comandos con posibles rutas privadas y números de serie |

## Deshacer

Conecta el mismo visor. **Deshacer** elimina el clon y su progreso posterior. Si conservaste el original, permanece intacto. En caso contrario se reinstalan los APK originales, los OBB y los archivos externos respaldados. Solo está disponible la última instalación registrada por visor. Borrar su copia elimina esta opción.
