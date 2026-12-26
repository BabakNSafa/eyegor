# Eyegor user guide

<img src="../assets/eyegor-icon.png" width="90" align="right" alt="Eyegor">

Eyegor is a small cartoon eyeball with legs. It lives on your desktop and looks after you while you work. This guide covers everything it does. The same information is in the app under **right-click → About Eyegor**.

## Reminders

| Reminder | When | How to say "done" |
|---|---|---|
| 💧 **Water** | After every *N* minutes of active work (default 30) | Click Eyegor, or right-click → *I drank water* |
| 🚶 **Walk** | After *N* minutes of work with no break (default 50) | Click Eyegor, or right-click → *I took a walk* |
| 👀 **20-20-20** *(optional)* | Every 20 minutes of work | Nothing to do: look at something about 20 feet (6 m) away for 20 seconds |

- **Active work** means you used the keyboard or mouse recently. Time spent away from the computer doesn't count.
- **A real break:** being away for the "break counts after" time (default 5 minutes) resets the walk timer. When you come back, Eyegor welcomes you and celebrates.
- **Intense work:** if you've typed or clicked almost nonstop for the last 5 minutes, Eyegor shows a sweat drop. If *Remind me sooner when I work intensely* is on, the walk reminder comes after 75% of the usual time.
- **Ignoring a reminder:** after 90 seconds Eyegor follows your cursor with puppy eyes (unless it's staying put). After 6 minutes it gives up and asks again in 10 minutes.
- **Snooze:** right-click → *Snooze reminders* → 15 min, 30 min, 1 hour or 2 hours.

## Playing with Eyegor

- **Click:** boop! Eyegor giggles and hops.
- **Double-click:** Eyegor **stays put** right where it is. A little red pin appears, it stops strolling and it won't chase your cursor, but it still reminds you. **Click once** to set it free. While it's reminding you, a click means "done" and it keeps staying put; click again to set it free. You can also use right-click → *Stay put*.
- **Drag:** pick it up (it protests) and throw it. In *Taskbar only* mode (the default) it falls back to the taskbar. In *Anywhere* mode it lands where you drop it.
- **Things it does by itself:** mostly rests and looks around, takes short slow strolls, and now and then jumps, spins (you'll see its optic nerve!), dances, stretches, juggles, skateboards, sneezes or trips. It reads while telling you a research finding and drinks a glass with you after a water break. It falls asleep (zzz) when you're away for 2 minutes. For more antics, use right-click → *Do something silly!*

## Characters and outfits

<img src="images/eyegor-looks.png" width="720" alt="Eyegor's eight characters and six outfits">

Choose under **Settings → My look** and **Settings → What I wear**, or pick *Surprise me every day*.

Eyegor also dresses up by itself around holidays, and says something on the day:

| Occasion | When Eyegor dresses up |
|---|---|
| New Year | December 31 to January 2 |
| Valentine's Day | February 13 and 14 |
| St. Patrick's Day | March 17 |
| Nowruz | March 19 to 22, around the spring equinox |
| Easter | Friday to Sunday (Western date) |
| Earth Day | April 22 |
| Independence Day (US) | July 3 and 4 |
| World Sight Day | second Thursday in October |
| Halloween | October 25 to 31 |
| Thanksgiving (US) | Monday to Thursday of that week |
| Christmas | December 18 to 26 |

Turn this off under **Settings → Dress up for holidays**. You can also wear any costume at any time: **What I wear → Holiday costumes**. If you choose an outfit yourself, Eyegor keeps it for the rest of the day.

## Presentations, full screen and several monitors

- **Windows:** Eyegor hides by itself during PowerPoint slide shows, full-screen video and games, and Windows presentation mode. It comes back a couple of seconds after you finish. A reminder that was due waits until then. Turn this off under **Settings → Hide during presentations and full screen**.
- **Sharing your screen in a meeting:** Eyegor can't detect this. Use **right-click → Hide for a while** (30 minutes, 1 hour or 2 hours). To bring it back sooner, start Eyegor again.
- **Linux:** Eyegor hides the same way when the window in front is full screen. Under Wayland it can't see every app, so *Hide for a while* is safer before a talk.
- **Several monitors (Windows and Linux):** drag Eyegor to any screen and it lives there. Or choose **Settings → Which screen → The one you're using**: it follows about 15 seconds after your mouse moves to another screen, unless it's staying put.
- **Mac:** use *Hide for a while*. Eyegor lives on the main screen.

## The right-click menu

- **Stats:** working streak, glasses of water and walks today, work intensity.
- **I drank water / I took a walk:** log it any time, even without a reminder.
- **My log...:** a chart of the last 14 days, and totals. Today's counts start at 0 each morning, but every day is kept in the log.
- **Snooze reminders.**
- **Hide for a while:** 30 minutes, 1 hour or 2 hours.
- **Tell me some research:** a finding about eyes and screens, water, walking and breaks, or a surprise one.
  - **Look for new research now (PubMed):** searches all topics or just one, and adds what it finds.
  - **Don't show the last one again:** drops a paper you don't want.
  - **See all research:** opens the About page.
  - **Open source:** opens the paper behind the last finding (DOI link).
- **Stay put (double-click me):** tick to keep Eyegor where it is.
- **Do something silly!**
- **Settings:** see the next section.
- **Update to Eyegor x.y...:** appears when a new version is out.
- **About Eyegor:** guide, your current settings, privacy and all research with links.
- **Report a problem...:** opens a GitHub form with the version filled in. Nothing is sent until you submit it.
- **Bye Eyegor (quit).**

## Settings

All settings are menus: click an option to choose it. Your choices are saved right away.

| Setting | Options | Default |
|---|---|---|
| Water reminder | every 15 / 20 / 30 / 45 / 60 / 90 min | 30 min |
| Walk reminder | after 25 / 30 / 45 / 50 / 60 / 90 min of work | 50 min |
| A break counts after | 2 / 3 / 5 / 10 / 15 min away | 5 min |
| Where I walk | Only on the taskbar / Anywhere on the desktop | Taskbar |
| Which screen (Windows and Linux, several monitors) | The one you drag me to / The one you're using | The one you drag me to |
| My look | 8 characters / Surprise me every day | Classic Eyegor |
| What I wear | Nothing / 6 outfits / Surprise me every day | Nothing |
| Hide during presentations and full screen (Windows and Linux) | on / off | on |
| Dress up for holidays | on / off | on |
| How much I talk | Quiet (reminders only) / Normal / Chatty | Normal |
| Share research findings | on / off | on |
| 20-20-20 eye-break nudges | on / off | off |
| Remind me sooner when I work intensely | on / off | on |
| Start Eyegor with Windows / at login | on / off | off (unless you chose it in the installer) |
| Updates | Install automatically / Tell me, I'll decide / Never check | Tell me, I'll decide |
| Check for updates now (under Updates) | — | — |
| Reset today's water and walk counts | — | — |

## Where things are stored

| What | Windows | macOS | Linux |
|---|---|---|---|
| App | Wherever you chose (the installer suggests your per-user apps folder), or wherever you unzipped it | Wherever you put `Eyegor.app`, usually *Applications* | Wherever you put it (the installer suggests `.local/bin` in your home folder) |
| Settings | `eyegor_data.json` next to `Eyegor.exe` | `Library/Application Support/Eyegor/` in your home folder | `.local/share/Eyegor/` in your home folder |
| Water and walk log, one row per day | `Eyegor\eyegor_log.csv` in your Documents folder | `Documents/Eyegor/eyegor_log.csv` in your home folder | `Eyegor/eyegor_log.csv` in your Documents folder |
| Errors, if any (never sent) | `eyegor_errors.log` next to `Eyegor.exe` | `eyegor_errors.log` in the same folder as the settings | `eyegor_errors.log` in the same folder as the settings |
| Research facts | `Eyegor\eyegor_facts.json` in your Documents folder | `Documents/Eyegor/eyegor_facts.json` in your home folder | `Eyegor/eyegor_facts.json` in your Documents folder |
| Start at login (only if you turn it on) | an `Eyegor.lnk` shortcut in your Startup folder | `Library/LaunchAgents/org.safalab.eyegor.plist` in your home folder | `.config/autostart/eyegor.desktop` in your home folder |

The exact folders on your computer are shown in the app under **right-click → About Eyegor → Privacy**.

## Troubleshooting

- **Two Eyegors?** That can't happen: only one runs at a time. On Windows you may see two `Eyegor.exe` processes in Task Manager. That's normal for this kind of app (a small launcher plus the pet).
- **It disappeared:** it hides while something is full screen, or for as long as you chose under *Hide for a while*. Otherwise it may have quit. Either way, start it from the Start menu (Windows) or Applications (Mac).
- **The speech bubble is cut off at the edge of the screen:** Eyegor moves its bubble to fit. If you still see a problem, please open an Issue with a screenshot.
- **Linux: it falls asleep while you're typing:** your Wayland desktop doesn't share when you last typed. Choose an X11 (Xorg) session when you log in, if your system has one.
- **Mac: "Eyegor can't be opened":** Control-click the app → Open → Open (it isn't signed by Apple yet).
