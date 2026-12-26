# Developing Eyegor

Eyegor is one Python file, `eyegor.pyw`, that uses only the standard library (tkinter + ctypes). It's packaged with PyInstaller.

## Layout

```
eyegor.pyw                  the whole app
assets/                     icons and the Safa Lab logo (bundled into the app)
scripts/                    build, install and uninstall scripts; daily refresh prompt
docs/                       user guide, research list, refresh docs
.github/workflows/build.yml CI: builds Windows .exe + macOS .app, releases on tags
```

## Run from source

- Windows: `pythonw eyegor.pyw` (or `python eyegor.pyw` to see errors).
- macOS: `python3 eyegor.pyw`. Use the python.org installer: its Tk supports transparent windows.

## Build

- Windows: `.\scripts\build-windows.ps1` builds `dist\Eyegor.exe`. Then run `.\scripts\install-windows.ps1` to install it.
- macOS: `sh scripts/build-mac.sh` builds `dist/Eyegor.app`.
- CI: every push to `main` builds both (see *Actions → artifacts*). Pushing a tag `vX.Y` also publishes a Release:
  ```sh
  git tag v1.4 && git push origin v1.4
  ```
  On a private repository, macOS runner minutes count 10× against the GitHub Actions quota.

## How it works

- **Window:** a borderless, always-on-top, transparent window. On Windows, magenta pixels are transparent (`-transparentcolor`); on macOS the window uses `systemTransparent`. Clicks on transparent pixels pass through to whatever is underneath.
- **Movement:** Eyegor has a ground point (`x`, `gy`) on the desktop and a height `z` for hops and throws. The window follows the feet and stays on screen; the drawing and the speech bubble shift inside it near the screen edges.
- **Activity:** `idle_seconds()` uses `GetLastInputInfo` on Windows and `CGEventSourceSecondsSinceLastEventType` on macOS. Work intensity is the share of 4 Hz samples with new input over the last 5 minutes. A value above 0.45 counts as intense.
- **Single instance:** a named mutex on Windows, and an `flock` lock file on macOS.
- **Start at login:** a Startup-folder shortcut on Windows, and a LaunchAgent plist on macOS.
- **Research:** see [DAILY_RESEARCH_REFRESH.md](DAILY_RESEARCH_REFRESH.md).

## Known limitations

- The macOS build hasn't been tested on a real Mac yet. Likely rough spots: transparency on some Tk versions, and the Dock-height estimate (75 px).
- Eyegor uses only the primary monitor.
- Neither build is code-signed.
- Adding new findings to the built-in list (`SEED_FACTS`) needs the same PubMed check and a person's sign-off.

## Releasing

1. Bump `VERSION` in `eyegor.pyw` and add a line to `CHANGELOG.md`.
2. Write the release notes in `release-notes/vX.Y.Z.md`. The workflow uses that file as the GitHub Release text. Eyegor's updater shows it before installing.
3. Commit, then push a tag: `git tag -a vX.Y.Z -m "Eyegor X.Y.Z"` and `git push origin vX.Y.Z`.
   GitHub Actions builds both apps and publishes the Release. Installed copies on 1.5.0 or later will find it.

## Demo GIF

`docs/images/eyegor-demo.gif` is rendered off-screen from Eyegor's own drawing code onto a made-up desktop (no screen capture):

    python scripts/make-demo-gif.py eyegor.pyw <temp folder> docs/images/eyegor-demo.gif
