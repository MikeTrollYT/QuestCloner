# Troubleshooting

[Español](es/help.md)

| Symptom | What to check |
| --- | --- |
| Empty device selector | Use a data cable, enable USB debugging and press F5. |
| Unauthorized | Controls stay locked until you accept USB debugging in the headset. If denied, reconnect the cable and press F5 if needed. |
| Decoding takes over 30 seconds | Large APKs may take several minutes. You can cancel processing manually. |
| Missing icon | Refresh the icon cache in Settings. Initials appear if the APK has no readable icon. |
| Missing simulation switch | Enable Simulation in Settings and save. |
| Signature mismatch | Use the original signing profile or a different clone ID. Do not delete the keys folder. |
| Failed OBB check | Compare the expected filename and byte count in Activity. Check free space and USB stability. |
| Timeout or cancellation | Inspect the headset before retrying. Cancel does not reverse commands already executed. |

If installation stopped after removing the original, keep the backup and follow [Undo](recovery.md). Redact personal paths and serial numbers before sharing logs.
