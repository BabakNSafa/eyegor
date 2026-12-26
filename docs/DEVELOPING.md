# Developing Eyegor

Eyegor is one Python file, `eyegor.pyw`, that uses only the standard library (tkinter + ctypes). It's packaged with PyInstaller.

## Layout

```
eyegor.pyw                  the whole app
assets/                     icons and the Safa Lab logo (bundled into the app)
scripts/                    build, install and uninstall scripts; daily refresh prompt
docs/                       user guide, research list, refresh docs
tests/                      automatic tests (python tests/run_all.py)
.github/workflows/build.yml CI: tests and builds the Windows, macOS and Linux apps
.github/workflows/publish.yml publishes a tagged version from those builds
```

## Run from source

- Windows: `pythonw eyegor.pyw` (or `python eyegor.pyw` to see errors).
- macOS: `python3 eyegor.pyw`. Use the python.org installer: its Tk supports transparent windows.

## Build

- Windows: `.\scripts\build-windows.ps1` builds `dist\Eyegor.exe`. Then run `.\scripts\install-windows.ps1` to install it.
- macOS: `sh scripts/build-mac.sh` builds `dist/Eyegor.app`.
- Linux: `sh scripts/build-linux.sh` builds `dist/Eyegor`.
- CI: every push to `main` tests and builds all three apps (see *Actions → artifacts*).

## Tests

- `python tests/run_all.py` runs everything at the same time, in under a minute. It uses throwaway settings and a fake PubMed, so your own Eyegor isn't touched. `test_look.py` also needs Pillow.
- `Eyegor --self-test report.txt` (or `python eyegor.pyw --self-test report.txt`) runs the real app for a few seconds and draws every character, outfit and action.
- GitHub runs both on Windows, a Mac and Linux for every push. On Linux each test gets its own virtual screen (`EYEGOR_XVFB=1`). A download is only published if it passed. Results appear as notes on the run's page.
- Several monitors are tested with simulated screens.

## How it works

- **Window:** a borderless, always-on-top, transparent window. On Windows, magenta pixels are transparent (`-transparentcolor`); on macOS the window uses `systemTransparent`. X11 has no see-through colour, so on Linux `WindowShape` redraws each canvas item into a 1-bit mask and cuts the window to it (X Shape extension). Clicks on transparent pixels pass through to whatever is underneath.
- **Movement:** Eyegor has a ground point (`x`, `gy`) on the desktop and a height `z` for hops and throws. The window follows the feet and stays on screen; the drawing and the speech bubble shift inside it near the screen edges.
- **Activity:** `idle_seconds()` uses `GetLastInputInfo` on Windows and `CGEventSourceSecondsSinceLastEventType` on macOS. On Linux it uses the X screen-saver extension, or GNOME's idle monitor under Wayland. Work intensity is the share of 4 Hz samples with new input over the last 5 minutes. A value above 0.45 counts as intense.
- **Hiding:** `screen_is_busy()` (Windows) asks `SHQueryUserNotificationState`, looks for a PowerPoint slide-show window, and checks whether the window in front covers the whole screen without a title bar. On Linux it reads the active window's full-screen state. Starting Eyegor again writes `eyegor.show`, which the running copy reads as "come back".
- **Screens:** `monitors()` lists every screen (`EnumDisplayMonitors`). `use_screen()` picks the one Eyegor lives on.
- **Looks:** `LOOKS` and `OUTFITS` are small tables; add a row to add a character.
- **Errors:** `log_error()` writes each error once per run to `eyegor_errors.log`, without the home folder's name.
- **Single instance:** a named mutex on Windows, and an `flock` lock file on macOS and Linux.
- **Start at login:** a Startup-folder shortcut on Windows, and a LaunchAgent plist on macOS, and an autostart `.desktop` file on Linux.
- **Research:** see [DAILY_RESEARCH_REFRESH.md](DAILY_RESEARCH_REFRESH.md).

## Known limitations

- The macOS build is tested only by GitHub's machines, not by a person on their own Mac. Likely rough spots: transparency on some Tk versions, and the Dock-height estimate (75 px). It uses only the main screen and doesn't detect full-screen apps.
- The Linux build is also tested only by GitHub's machines (X11, virtual screen). Under Wayland it runs through XWayland: only GNOME reports idle time, and full-screen Wayland apps aren't detected.
- Screen sharing isn't detected on any system.
- No build is code-signed (see below).
- Adding new findings to the built-in list (`SEED_FACTS`) needs the same PubMed check and a person's sign-off.

## Releasing

1. Bump `VERSION` in `eyegor.pyw` and add a line to `CHANGELOG.md`.
2. Write the release notes in `release-notes/vX.Y.Z.md`. The workflow uses that file as the GitHub Release text. Eyegor's updater shows it before installing.
3. Commit and push to `main`. `build.yml` tests and builds all three apps.
4. Tag the same commit: `git tag -a vX.Y.Z -m "Eyegor X.Y.Z"` and `git push origin vX.Y.Z`. `publish.yml` publishes the
   builds from step 3 without building again: Windows and Linux as soon as they have passed, and the Mac download when
   its build is done. Installed copies on 1.5.0 or later will find the new version.

If GitHub had no free Mac, re-run the failed Mac job on the *Actions* page. If the publish run has already ended, run
**Publish release** again for that tag.

## Code signing

Without a certificate, Windows and macOS warn about new apps. Only the maintainer can get one, because it is tied to a verified identity:

- **Windows:** a paid certificate or signing service, or the free [SignPath Foundation](https://signpath.org/terms) program for open-source projects. SignPath doesn't accept projects with non-open-source parts, so check first whether the Safa Lab logo, which is not under the MIT License, would have to be left out.
- **macOS:** an Apple Developer account, for signing and notarization.

Until then, each release has a SHA-256 checksum and, from 1.6.0 on, a signed GitHub record of which commit and workflow built it (`gh attestation verify <file> --repo BabakNSafa/eyegor`).

## Demo GIF

`docs/images/eyegor-demo.gif` is rendered off-screen from Eyegor's own drawing code onto a made-up desktop (no screen capture):

    python scripts/make-demo-gif.py eyegor.pyw <temp folder> docs/images/eyegor-demo.gif

It also writes `docs/images/eyegor-looks.png` and the banner, `docs/images/eyegor-banner.png`.
