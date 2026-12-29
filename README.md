# FragPrint

Turn CS2 demos into first-person highlights on Windows. Pick a player and let FragPrint find the best moments.

## [Watch the full reel on the FragPrint website ↗](https://zhop0rez.github.io/FragPrint/#showcase)

[![Play the full FragPrint showcase on the website, 1080p at 60 FPS, 1 minute 14 seconds](docs/showcase.jpg)](https://zhop0rez.github.io/FragPrint/#showcase)

**Showcase music** · [LONOWN & Asenssia — addiction](https://www.youtube.com/watch?v=0G3xwKGlfoc) · ℗ 2026 ARCADIA · Written by Steve Starkoff and Anastasia Lazareva.

**[Open FragPrint ↗](https://zhop0rez.github.io/FragPrint/)** · [Download for Windows x64](https://github.com/Zhop0rez/FragPrint/releases) · [Installation](#install-on-windows-x64)

**v0.1.0 Public Beta** · English · Русский · Українська

<details>
<summary>First launch</summary>

![First launch](docs/start.png)

</details>

## Known limitations

- The Windows installer is unsigned. Check the SHA-256 checksum on the [release page](https://github.com/Zhop0rez/FragPrint/releases/tag/v0.1.0).
- Capture requires a replay that your installed CS2 build can open. Game updates can break replay playback or HLAE compatibility.
- The beta has been tested on one PC. Hardware encoding and virtual display support depend on your GPU and drivers.
- Close CS2 before recording. FragPrint launches a separate local replay session with `-insecure`. Fully exit that session before playing online.

[Report a bug](https://github.com/Zhop0rez/FragPrint/issues/new?template=bug_report.md) with your Windows version, GPU, CS2 build and steps to reproduce. Remove personal data from logs and screenshots.

## License

The original FragPrint application, launcher, installer and VapourSynth adapter are licensed under the [GNU General Public License, version 3 only](LICENSE) (SPDX `GPL-3.0-only`). FragPrint is provided without warranty. Third-party components retain their [own licenses](THIRD_PARTY.md).

The matching source archive, including build scripts, is available as `FragPrint-public-source.zip` beside the release installer and inside the installed folder.

## Install on Windows x64

Download FragPrint-Setup.exe from the release, open it and choose a new writable local folder. Allow 4 GB of free space for installation and an internet connection for the component downloads. The destination defaults to a FragPrint folder beside Setup. It includes a private Python runtime. Start FragPrint.exe in the destination on subsequent launches.

The first-run check detects Steam libraries and connected displays, tests video encoders, and lets you choose an export folder. Select cs2.exe manually if needed. Install Steam and CS2 separately. Close regular CS2 before recording. Use the recording session only for local demos. Optional virtual displays require a separate Windows driver confirmation in Camera.

Setup downloads HLAE, FFmpeg via imageio-ffmpeg, Node.js, csgo-sharecode, DemoTools2, and the f0e/blur libraries from upstream and checks their SHA-256 hashes. See [component notices](THIRD_PARTY.md). When a dependency download fails, check connectivity and retry. Setup refuses to overwrite an existing folder. Save any recordings, profiles and demos before removing an installation folder.

## Build the online installer

From Windows with Python 3.14 and the .NET Framework 4 compiler, run `py -3.14 -B installer/build.py`. The output is FragPrint-Setup.exe. Setup supports `--install-only "D:\New Folder"` for a clean install without launching the GUI. The manual dependency instructions below apply to development checkouts.

## Run from source

1. Use a writable local folder on any drive. Install Python 3.14 x64 with the Windows Python launcher, and the .NET Framework 4 compiler.
2. Run `.\build.ps1` from PowerShell in the project directory. It creates a local virtual environment, installs the pinned Python dependencies and builds the Windows launcher.
3. Start `FragPrint.exe`. To use the Python entry point directly, run `.\runtime\Scripts\python.exe -B app.py`.
4. Drag a local CS2 demo into the window. Demo analysis works without launching the game. Use the globe menu to override the Windows UI language. Restart to apply.

## Recording requirements

- Install Steam and Counter-Strike 2. Open **Files** to select the export directory or point to the installed game/bin/win64/cs2.exe if Steam discovery fails.
- Extract a compatible [HLAE release](https://github.com/advancedfx/advancedfx/releases) to tools/hlae so HLAE.exe and x64/AfxHookSource2.dll are present. Install Node.js and run `npm install --no-save --no-package-lock --ignore-scripts csgo-sharecode@7.0.1` in the project directory to decode player crosshairs.
- Close CS2 before recording. FragPrint starts a separate local replay session with `-insecure`. Never use the recording session for online play. Exit it fully before playing normally.
- The external tools, game, recordings and user profiles are excluded from this source distribution. Compatibility depends on your CS2 and HLAE builds.

## Optional tools

- For motion blur, install [f0e/blur](https://github.com/f0e/blur/releases/tag/v2.45) in tools/blur. Keep the included app/lib/fragprint.vpy adapter next to blur.py. VSPipe.exe must be under app/lib/vapoursynth. Choose 600 FPS for native samples or uncheck it to restore interpolation. Output is 60 FPS.
- For local cosmetic overrides, use the matching [DemoTools2](https://github.com/janglijoshi/DemoTools2) 2.3 DLL in tools/DemoTools2. The verified hash is in skins.py. Place catalog.gen.h and extras.gen.h from the matching source under temp/dt and run `.\runtime\Scripts\python.exe skins.py` to generate items.json. The application uses HLAE for capture and disables DTRecord for the session.
- NVIDIA hardware acceleration is optional. Available codecs depend on the FFmpeg build and driver.

## Background capture

In Camera, choose a physical monitor or an existing extended Windows display, including one set up for Moonlight. The list updates as displays connect or disconnect.

Under Camera, choose **Install driver** once and confirm the Parsec installer in Windows. Enable **Temporary Parsec VDD display** to create an extended monitor during capture. FragPrint controls the adapter directly and releases its monitor when capture finishes or stops. The installer is downloaded into the project temp folder and verified against its pinned SHA-256 before opening.

## Storage

**Final video only** produces one Highlights file without separate clips, CSV or JSON. Turn it off to restore the previous export mode. Choose a marked timeline if you intend to split the result later.

**Files** controls deletion of new intermediate clips after verification. A separate opt-in retention setting removes recognized cache videos and capture leftovers older than 1, 7 or 30 days at startup. Exports, original demos, plans and other files are outside this cleanup. Deleting cache may require fresh capture.

## Checks

Run `.\runtime\Scripts\python.exe -B tests.py` for offline tests. The test suite does not start CS2. To check the GUI without a visible window, run `.\runtime\Scripts\python.exe -B app.py --test`. The screenshot goes to temp/ui.png.

Keep your local configuration, logs, demos, exports and downloaded tools out of commits. Inspect staged changes before publishing.
