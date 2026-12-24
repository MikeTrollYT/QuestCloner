# Saves and recovery

[Español](es/recovery.md)

**Keep the original until you have tested the clone.** Uninstalling an app can erase its private saves. QuestCloner cannot transfer private storage or cloud accounts.

## Copy accessible files

Select **Copy external saves**. QuestCloner lists the contents of `/sdcard/Android/data/<package>/files` and enables **Keep the original**. The count includes settings and other files. Only the game can confirm whether a save works.

If the folder is unreadable or empty, transfer stops. If files change during preparation or a destination file conflicts, close both apps and use a fresh clone ID. Avoid sharing the local backup.

## Local storage

Open **My backups**. The following folders are under `%APPDATA%\QuestCloner`.

| Folder | Contents |
| --- | --- |
| Copias | Original APKs, signed builds, OBBs and optional Partidas backups |
| Iconos | Cached metadata and thumbnails |
| keys | Signing keys and Windows-protected passwords |
| recuperacion | Last recovery record and known clone IDs per device |
| logs | Command history that can contain private paths and serial numbers |

## Undo

Reconnect the same headset. **Undo** removes the clone and its newer progress. If you kept the original it stays in place. Otherwise the app reinstalls the original APKs, OBBs and backed-up external files. Only the last recorded installation per headset is available. Deleting its backup removes this option.
