<p align="center">
  <img src="assets/safa-lab-logo.png" alt="Safa Lab logo" width="180">
</p>

<h1 align="center">Eyegor</h1>
<p align="center"><b>The walking-eyeball break buddy</b><br>Made by <b>Babak Safa</b> (Safa Lab)<br><sub>AI assistance: Claude Opus 5.5 and 5.6</sub></p>

<p align="center">
  <img src="docs/images/eyegor-banner.png" alt="Eleven Eyegors dressed for New Year, Valentine's Day, St. Patrick's Day, Nowruz, Easter, Earth Day, Independence Day, World Sight Day, Halloween, Thanksgiving and Christmas" width="100%">
</p>

Eyegor is a small desktop pet for Windows, macOS and Linux. It's a cartoon eyeball with legs that strolls along your taskbar and reminds you to **drink water** and **get up and walk** when you've been working too hard. It also shares short, sourced **research findings** about eyes, screens, water and breaks.

It's calm most of the time, with the occasional silly moment: it dances, spins, trips, sneezes and naps when you're away. Double-click it and it stays put. It hides during presentations and full-screen video (Windows and Linux).

<p align="center">
  <img src="docs/images/eyegor-demo.gif" alt="Demo: Eyegor walks on the taskbar, shows a water reminder, celebrates when clicked, gets pinned with a double-click, dances, is set free with one click, reads a research finding, and juggles as different characters" width="720">
</p>

<p align="center">
  <img src="docs/images/eyegor-looks.png" alt="Eyegor's eight characters and six outfits" width="720">
</p>

---

## Quick install (one line)

**Windows:** open PowerShell and paste:
```powershell
irm https://raw.githubusercontent.com/BabakNSafa/eyegor/main/scripts/get-eyegor.ps1 | iex
```

**macOS (Apple Silicon) or Linux (64-bit Intel/AMD), early versions:** open a terminal and paste:
```sh
curl -fsSL https://raw.githubusercontent.com/BabakNSafa/eyegor/main/scripts/get-eyegor.sh | sh
```

Each command downloads the latest release from GitHub, checks it against the SHA-256 checksum GitHub publishes, and asks where to install. On Windows it also asks about the Start menu and starting at login, and on Linux about the applications menu. You can read the scripts first: [`get-eyegor.ps1`](scripts/get-eyegor.ps1), [`get-eyegor.sh`](scripts/get-eyegor.sh).

## Download and install by hand

Download the latest build from this repository's **Releases** page. You can also open the **Actions** tab, pick the latest successful run and download it under *Artifacts*.

### Windows
1. Download `Eyegor-Windows.zip` and unzip it wherever you like.
2. **Option A: just run it.** Double-click `Eyegor.exe`. Nothing is installed, and you can keep the folder anywhere.
3. **Option B: install it.** Right-click `install-windows.ps1` and choose **Run with PowerShell**, or run:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1
   ```
   The installer asks you three things:
   - **Where to install.** Press Enter for your per-user apps folder, or type any folder.
   - **Whether to add a Start-menu entry** (default: yes).
   - **Whether to start Eyegor when you log in** (default: no).

   You can also pass your answers, e.g. `-InstallDir "D:\Apps\Eyegor" -StartMenu yes -StartAtLogin no`.
4. To remove it, run `uninstall-windows.ps1`. It finds the install folder from the shortcuts, or you can pass `-InstallDir`.

You can turn "start at login" on or off any time from inside the app: **right-click → Settings → Start Eyegor with Windows**.

> **"Windows protected your PC":** Eyegor isn't code-signed yet, so Windows may not recognize it. Choose *More info → Run anyway*, or ask IT to allow it. To check your download first, compare its SHA-256 with the one on the Releases page. From version 1.6.0 on, you can also confirm with the [GitHub CLI](https://cli.github.com) that GitHub built it from this repository:
> ```powershell
> gh attestation verify Eyegor-Windows.zip --repo BabakNSafa/eyegor
> ```

### macOS (Apple Silicon)
1. Download `Eyegor-macOS.zip`, unzip it and drag **Eyegor.app** into *Applications*.
2. The app isn't signed by Apple, so the first time, **Control-click Eyegor.app → Open → Open**.
3. To have Eyegor start at login, right-click (Control-click) Eyegor and choose **Settings → Start Eyegor at login**.

> Every release runs automatic tests on a Mac at GitHub, but **no person has used it on their own Mac yet**. Hiding by itself during full screen and using several monitors don't work on the Mac. Please report anything odd (see [Contributing](#contributing)).

### Linux (64-bit Intel/AMD)
1. Download `Eyegor-Linux.zip` and unzip it wherever you like.
2. In that folder, run:
   ```sh
   chmod +x Eyegor && ./Eyegor
   ```
3. To have Eyegor start at login, right-click it and choose **Settings → Start Eyegor at login**.

It's built on Ubuntu 22.04, so it needs a system of about that age or newer. On other computers, such as ARM, run it [from source](#building-from-source).

> **Desktops:** Eyegor works best on X11, and on GNOME with Wayland. Other Wayland desktops, such as KDE, don't tell Eyegor when you last typed, so it may think you're away. Under Wayland it also can't see every full-screen app, so use **Hide for a while** before presenting. Every release runs automatic tests on Linux at GitHub, but **no person has used it on their own Linux desktop yet**.

---

## Using Eyegor

| Do this | What happens |
|---|---|
| **Click** Eyegor | Boop! While it's reminding you, a click means "done". |
| **Double-click** Eyegor | It stays put (a little red pin appears). Reminders still come. |
| **Click** a staying-put Eyegor | Sets it free again (or means "done" if it's reminding you). |
| **Drag** Eyegor | Pick it up and throw it. |
| **Right-click** (Mac: Control-click) | Today's stats, snooze, research, settings, About page, quit. |

When Eyegor reminds you, it jumps and shows a speech bubble. If you ignore it for 90 seconds, it follows your cursor with puppy eyes. After 6 minutes it gives up and asks again 10 minutes later.

Everything is explained in the **[User guide](docs/USER_GUIDE.md)**, and inside the app under **right-click → About Eyegor**.

### Settings (right-click → Settings)
- **Water reminder:** every 15–90 minutes of active work (default 30).
- **Walk reminder:** after 25–90 minutes of non-stop work (default 50).
- **A break counts after:** 2–15 minutes away from the computer (default 5).
- **Where I walk:** only on the taskbar (default), or anywhere on the desktop.
- **My log** (right-click, not in Settings): your glasses and walks for the last 14 days, and totals. The log is permanent.
- **My look** and **What I wear:** 8 characters and 6 outfits, or a surprise every day.
- **Dress up for holidays** (on by default): Eyegor puts on a costume around the eleven occasions in the banner above. If you pick an outfit yourself, it keeps that for the day.
- **Which screen** (Windows and Linux, with more than one monitor): the one you drag Eyegor to (default), or the one you're using.
- **Hide during presentations and full screen** (Windows and Linux, on by default): Eyegor disappears during PowerPoint slide shows, full-screen video and games, and saves its reminders for afterwards.
- **How much I talk:** Quiet, Normal or Chatty.
- **Share research findings**, **20-20-20 eye-break nudges**, **Remind me sooner when I work intensely**.
- **Start Eyegor with Windows / at login**, and **Reset today's counts**.
- **Updates:** install automatically, tell me and let me decide (default), or never check. **Check for updates now** works any time.

> **Sharing your screen?** Eyegor can't tell. Use **right-click → Hide for a while** first. Start Eyegor again to bring it back early.

### Updates

Eyegor checks this repository's latest release about once a day. Depending on **Settings → Updates**, it:
- **Install updates automatically:** downloads the update and restarts itself when you've been away from the computer for a couple of minutes.
- **Tell me about updates, I'll decide** (default): says a new version is out and adds **Update to Eyegor x.y** to the right-click menu, showing the release notes before installing.
- **Never check:** never goes online for updates. Use **Check for updates now** whenever you want.

Every download is checked against GitHub's SHA-256 checksum before it's installed. Your settings, counts and research facts are kept. If Eyegor can't write to its own folder, download the update from the **Releases** page instead. Release notes for each version are in [`release-notes/`](release-notes/) and on the Releases page.

---

## The research

Eyegor's reminders and chatter include short findings, each with its source. The current set covers blinking during screen use, the 20-20-20 rule, digital eye strain, outdoor time and myopia, mild dehydration and cognition or mood, breaking up sitting with walks, walking and creativity, and micro-breaks.

- Every reference was checked against its **PubMed** record (title, authors, year, DOI). The full list, with DOI links, is in **[docs/RESEARCH.md](docs/RESEARCH.md)**.
- The built-in findings summarize each paper's **abstract**. The full papers were not read.
- **Look for new research now** (right-click → Tell me some research) searches PubMed for recent trials and reviews and adds up to 2 papers per topic right away. It shows each paper's own title, not a summary. Don't like one? Choose **Don't show the last one again**.
- **Retractions and corrections:** about once a week, and with every search, Eyegor looks up its papers on PubMed. Retracted papers are dropped. If a title or author list was corrected, or a paper was republished, Eyegor uses the current version.
- An optional **daily refresh** can add more papers. See **[docs/DAILY_RESEARCH_REFRESH.md](docs/DAILY_RESEARCH_REFRESH.md)**.

Eyegor is a friendly nudge, **not medical advice**.

---

## Privacy

- Eyegor only asks the operating system **when** the keyboard or mouse was last used (Windows: `GetLastInputInfo`, macOS: `CGEventSourceSecondsSinceLastEventType`, Linux: `XScreenSaverQueryInfo` or GNOME's idle monitor). It never sees **what** you type or anything on your screen. To know when to hide (Windows and Linux), it checks whether the window in front fills the screen or a slide show is running. It doesn't read window titles or contents, and nothing about this is saved or sent.
- It sends nothing about you over the network. It contacts GitHub only to check for updates (at most once a day, or never if you choose) and to download an update. It contacts PubMed when you search and about once a week to check for retractions and corrections, and sends only fixed search terms and paper IDs. Turn off **Share research findings** to stop the weekly check. Clicking a source link opens the DOI in your browser.
- If something goes wrong, the error is saved in `eyegor_errors.log` next to your settings. It's never sent. **Report a problem** opens a GitHub form with only Eyegor's and your system's version filled in, and nothing is sent until you submit it.
- Your settings and counts stay on your computer:
  - Windows: `eyegor_data.json` next to `Eyegor.exe`.
  - macOS: `~/Library/Application Support/Eyegor/`.
  - Linux: `~/.local/share/Eyegor/`.
- Your water and walk log is `Documents/Eyegor/eyegor_log.csv`, one row per day. Updating or reinstalling Eyegor doesn't touch it.
- Research facts are in `Documents/Eyegor/eyegor_facts.json`.

---

## Building from source

Eyegor is a single Python file (`eyegor.pyw`) that uses only the standard library (tkinter + ctypes). To build it yourself, see **[docs/DEVELOPING.md](docs/DEVELOPING.md)**.

```powershell
# Windows: run without building
pythonw eyegor.pyw
# Windows: build dist\Eyegor.exe
.\scripts\build-windows.ps1
```
```sh
# macOS: build dist/Eyegor.app
sh scripts/build-mac.sh
```
```sh
# Linux: run without building (Debian/Ubuntu: sudo apt install python3-tk)
python3 eyegor.pyw
# Linux: build dist/Eyegor
sh scripts/build-linux.sh
```

GitHub Actions tests and builds all three apps on every push to `main`. Pushing a version tag publishes those builds as a Release.

---

## Contributing

Use **right-click → Report a problem** or [open an issue](https://github.com/BabakNSafa/eyegor/issues/new/choose) for bugs and ideas (Mac and Linux testers especially welcome!), or make a branch and open a pull request. Run `python tests/run_all.py` before you send it.

## Credits

**Made by Babak Safa (Safa Lab).**

<sub>AI assistance: Claude Opus 5.5 and 5.6 (Anthropic).</sub>

### AI use statement

Eyegor was built with AI assistance from **Claude Opus 5.5 and 5.6** (Anthropic), used through Claude Code. Babak Safa came up with the idea, directed the design, and tested and accepted each version. Claude was used for:

- **Code:** writing and revising the app, the installer and the build scripts.
- **Documentation:** drafting this README and the guides in `docs/`.
- **Research facts:** finding studies and drafting the one-line summaries. Each built-in reference was checked against its PubMed record (title, first author, year, journal, DOI). The summaries are based on abstracts, not full papers. Papers added later are shown by their own title, taken from PubMed, with no AI summary.

The AI is credited here, not as a git author or co-author: AI tools are tools, not authors. The maintainer is responsible for the content.

## License

Eyegor's code, docs and character art are released under the **[MIT License](LICENSE)**.

**Exception:** the Safa Lab logo (`assets/safa-lab-logo.png`, `assets/safa-lab-logo-small.png`) is **not** covered by the MIT License. All rights are reserved by Safa Lab. If you fork or redistribute a modified Eyegor, please remove or replace the logo; Eyegor runs fine without it. See [LICENSE](LICENSE) for details.
