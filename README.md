<div align="center">

<img src="docs/assets/headset.png" alt="" width="128">

# QuestCloner

**Keep two copies of a Quest app on one headset.**

A Windows desktop app for preparing, installing and recovering Android app clones over USB.

[![Download latest release](https://img.shields.io/badge/Download-Windows_x64-0969da?style=for-the-badge&logo=github)](https://github.com/MikeTrollYT/QuestCloner/releases/latest/download/QuestCloner.exe)
[![Documentation](https://img.shields.io/badge/Read_the_guide-16456e?style=for-the-badge&logo=readthedocs&logoColor=white)](https://miketrollyt.github.io/QuestCloner/)

[Quick start](#quick-start) · [Features](#features) · [Saves and recovery](#saves-and-recovery) · [Release history](https://github.com/MikeTrollYT/QuestCloner/releases)

</div>

![QuestCloner library showing app icons, a clone badge and a selected package](docs/assets/library.png)

## Quick start

You need a Windows x64 PC, a USB data cable, a headset with USB debugging enabled and enough space for the original and the clone. The portable download includes the Android tools and Java.

1. [Download QuestCloner.exe](https://github.com/MikeTrollYT/QuestCloner/releases/latest/download/QuestCloner.exe) and open it. Windows may flag the unsigned executable.
2. Connect your headset and accept the USB debugging prompt inside it. Select the correct device if several are connected.
3. Pick an app, review its **Clone ID** and select **Keep the original**.
4. Choose **Prepare clone**. Review the headset and both IDs before confirming installation.
5. Launch the clone from **Unknown Sources** on Quest and check your progress.

> [!IMPORTANT]
> Use only apps you have permission to modify. Some apps require their original package ID or signature and may not run as clones.

## Features

| | What you can do |
| --- | --- |
| **Library** | Search names and IDs, sort by size and switch between grid and list. Cached icons and a double-square badge help identify known clones. |
| **Uninstall** | Select an app and use the red trash icon to remove it from the active headset profile. Local app data may be lost. PC backups stay intact. |
| **Custom IDs** | Insert text anywhere in the package name or edit the ID for a single clone. |
| **Installation** | Prepare single and split APKs, check downloaded files and transfer expansion files when present. |
| **Simulation** | Rehearse preparation locally without installing or uploading files to the headset. |
| **Language** | Switch between English and Spanish in Settings. |

## Saves and recovery

**Keep the original until you verify the clone.** Uninstalling an app can erase private saves. **Copy external saves** transfers accessible files only. Private storage and cloud accounts stay outside its reach.

Backups and signing keys stay under `%APPDATA%\QuestCloner`. Keep them for updates and recovery. **Undo** applies to the last recorded installation on each device and removes the clone, including new progress.

[Explore the full guide](https://miketrollyt.github.io/QuestCloner/) · [Troubleshooting](https://miketrollyt.github.io/QuestCloner/#help)

**Delete originals from PC after install** is off by default. Enabling it removes the original APKs, original OBBs and temporary build files after a verified installation. This disables Undo for that installation. The signed clone, its expansion files, saved game backups and keys remain.

## Repository

The desktop source lives at the repository root. Start with [main.py](main.py) and [interface.py](interface.py). [tools/](tools/) contains bundled dependencies, [docs/](docs/) contains the standalone website and [build.ps1](build.ps1) packages the Windows executable.

Executable downloads are published through [GitHub Releases](https://github.com/MikeTrollYT/QuestCloner/releases).
