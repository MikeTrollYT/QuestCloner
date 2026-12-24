<div align="center">

<img src="docs/assets/headset.png" alt="" width="128">

# QuestCloner

**Keep two copies of a Quest app on one headset.**

A Windows desktop app for preparing, installing and recovering Android app clones over USB.

[![Download latest release](https://img.shields.io/badge/Download-Windows_x64-0969da?style=for-the-badge&logo=github)](https://github.com/MikeTrollYT/QuestCloner/releases/latest/download/QuestCloner.exe)
[![Documentation](https://img.shields.io/badge/Read_the_guide-16456e?style=for-the-badge&logo=readthedocs&logoColor=white)](https://miketrollyt.github.io/QuestCloner/)

[Quick start](#your-first-clone) · [Clone ID](#choose-a-clone-id) · [Protect your progress](#protect-your-progress) · [Release history](https://github.com/MikeTrollYT/QuestCloner/releases)

</div>

QuestCloner copies an installed app over USB, assigns a new package ID and signs the clone on your PC. It works offline and includes Java and the Android tools.

[![QuestCloner library with a selected app, clone badges and the installation options](docs/assets/library.png)](https://miketrollyt.github.io/QuestCloner/#library)

## Your first clone

**Before you start** — Enable USB debugging, use a USB data cable and leave room for both copies. Only clone apps you have permission to modify.

1. **Connect.** Open [QuestCloner.exe](https://github.com/MikeTrollYT/QuestCloner/releases/latest/download/QuestCloner.exe), plug in your headset and accept the USB debugging prompt inside it.
2. **Choose an app.** Close it on the headset. Find it with <kbd>Ctrl</kbd> + <kbd>F</kbd>, check the **Clone ID** and select **Keep the original**.
3. **Prepare the copy.** Click **Prepare clone**. QuestCloner verifies the files and handles split APKs and expansion files (OBBs) automatically.
4. **Install and test.** Check the headset and both IDs before confirming. Open the clone from **Unknown Sources** and check your progress.

> [!TIP]
> Want to try the workflow first? Enable **Simulation** in **Settings**. QuestCloner prepares the files locally and skips installation and uploads.

## Choose a clone ID

Set a default in **Settings** or edit **Clone ID** for one app. The title stays the same.

| Position | Package ID |
| --- | --- |
| Original | `com.studio.game` |
| After `com` | `com.blue.studio.game` |
| End | `com.studio.game.blue` |

[Try the ID preview in your browser →](https://miketrollyt.github.io/QuestCloner/#library)

## Protect your progress

> [!WARNING]
> Keep the original until you've tested the clone. Uninstalling an app can erase its private saves. Some games require their original ID or signature.

| Option | Effect |
| --- | --- |
| **Copy external saves** | Copies accessible files and settings. Private saves and cloud accounts cannot be transferred. |
| **Undo** | Removes the last recorded clone on that headset, including its new progress. Restores the original from backup if needed. |
| **Delete originals from PC after install** | Removes original APKs, OBBs and temporary files after verification. Keeps the signed clone, its OBBs, backed-up saves and keys. **Disables Undo.** |
| **Red trash icon** | Uninstalls the selected app from the active headset profile after confirmation. PC backups stay intact. |

## Common questions

<details>
<summary><strong>Why can't I download the executable?</strong></summary>

Sign in to GitHub with an account that has access to this private repository. Open the [latest release](https://github.com/MikeTrollYT/QuestCloner/releases/latest) and select **QuestCloner.exe** under **Assets**. Windows may flag the unsigned executable.

</details>

<details>
<summary><strong>Why is the library locked or empty?</strong></summary>

Accept USB debugging inside the headset. If you denied access, reconnect the data cable and press <kbd>F5</kbd> when available. Choose the correct device if several are connected.

</details>

<details>
<summary><strong>How do I recognize or update a clone?</strong></summary>

Overlapping squares mark clones registered on this PC for the selected headset. To update one, reuse its ID and Windows profile. Keep the signing keys under <code>%APPDATA%\QuestCloner</code>.

</details>

<details>
<summary><strong>Can I switch languages?</strong></summary>

Choose English or Spanish in **Settings → Language** and save. The [web guide](https://miketrollyt.github.io/QuestCloner/) has its own language selector.

</details>

---

[Desktop entry point](main.py) · [Bundled tools](tools/) · [Guide source](website/) · [Published site](https://miketrollyt.github.io/QuestCloner/)
