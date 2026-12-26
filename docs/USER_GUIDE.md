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
- **Things it does by itself:** mostly rests and looks around, takes short slow strolls, and now and then jumps, spins (you'll see its optic nerve!), dances, sneezes or trips. It falls asleep (zzz) when you're away for 2 minutes. For more antics, use right-click → *Do something silly!*

## The right-click menu

- **Stats:** working streak, glasses of water and walks today, work intensity.
- **I drank water / I took a walk:** log it any time, even without a reminder.
- **Snooze reminders.**
- **Tell me some research:** a finding about eyes and screens, water, walking and breaks, or a surprise one.
  - **Look for new research now (PubMed):** searches all topics or just one, then opens the review window if it finds something.
  - **Review new research:** approve or reject new findings from your searches or the daily refresh.
  - **See all research:** opens the About page.
  - **Open source:** opens the paper behind the last finding (DOI link).
- **Stay put (double-click me):** tick to keep Eyegor where it is.
- **Do something silly!**
- **Settings:** see the next section.
- **Update to Eyegor x.y...:** appears when a new version is out.
- **About Eyegor:** guide, your current settings, privacy and all research with links.
- **Bye Eyegor (quit).**

## Settings

All settings are menus: click an option to choose it. Your choices are saved right away.

| Setting | Options | Default |
|---|---|---|
| Water reminder | every 15 / 20 / 30 / 45 / 60 / 90 min | 30 min |
| Walk reminder | after 25 / 30 / 45 / 50 / 60 / 90 min of work | 50 min |
| A break counts after | 2 / 3 / 5 / 10 / 15 min away | 5 min |
| Where I walk | Only on the taskbar / Anywhere on the desktop | Taskbar |
| How much I talk | Quiet (reminders only) / Normal / Chatty | Normal |
| Share research findings | on / off | on |
| 20-20-20 eye-break nudges | on / off | off |
| Remind me sooner when I work intensely | on / off | on |
| Start Eyegor with Windows / at login | on / off | off (unless you chose it in the installer) |
| Updates | Install automatically / Tell me, I'll decide / Never check | Tell me, I'll decide |
| Check for updates now (under Updates) | — | — |
| Reset today's water and walk counts | — | — |

## Where things are stored

| What | Windows | macOS |
|---|---|---|
| App | Wherever you chose (the installer suggests your per-user apps folder), or wherever you unzipped it | Wherever you put `Eyegor.app`, usually *Applications* |
| Settings and today's counts | `eyegor_data.json` next to `Eyegor.exe` | `Library/Application Support/Eyegor/` in your home folder |
| Research facts | `Eyegor\eyegor_facts.json` in your Documents folder | `Documents/Eyegor/eyegor_facts.json` in your home folder |
| Start at login (only if you turn it on) | an `Eyegor.lnk` shortcut in your Startup folder | `Library/LaunchAgents/org.safalab.eyegor.plist` in your home folder |

The exact folders on your computer are shown in the app under **right-click → About Eyegor → Privacy**.

## Troubleshooting

- **Two Eyegors?** That can't happen: only one runs at a time. On Windows you may see two `Eyegor.exe` processes in Task Manager. That's normal for this kind of app (a small launcher plus the pet).
- **It disappeared:** it may have quit. Start it from the Start menu (Windows) or Applications (Mac).
- **The speech bubble is cut off at the edge of the screen:** Eyegor moves its bubble to fit. If you still see a problem, please open an Issue with a screenshot.
- **Mac: "Eyegor can't be opened":** Control-click the app → Open → Open (it isn't signed by Apple yet).
