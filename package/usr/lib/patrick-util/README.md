# Patrick UTIL 2.5 • Gracekit and Reader

For Linux Mint 22.x on x86-64, Python 3.12+ and GTK 3. Start from the application menu or run patrick-util. This is a local, unofficial single-player utility. Pick a game or Custom switches at top right. No local AI, accounts or background service. The old Gracekit package can stay installed. Do not run both together.

## Elden Ring

1. Run the game from Steam once using Proton. Close the game and leave Steam running. A clean installation with native Steam is recommended. Detecting a library does not guarantee access through Snap or Flatpak.
2. Back up saves copies detected vanilla ER0000.sl2 files and their .bak siblings from standard Steam Proton prefixes into a verified ZIP. It excludes ermod profiles. Copy your ermod profiles separately with the game closed.
3. Check setup runs the mod verifier and an engine dry run. With all switches off it checks all ten scripts. This cannot test your game build or gameplay.
4. Select effects and launch solo. The engine uses a separate active ermod profile, shared with other ermod installations including Gracekit 1. The first run may offer to copy vanilla characters. Start with a spare character. Keep the panel open. Backtick opens the engine's own menu. Check for previously disabled mods there if an effect is missing.
5. The new experimental combat effects require a Crimson Amber Medallion (base to +3). Equip after loading to gain the selected effects. Unequip to stop these effects along with the talisman's normal HP bonus. Shield targets normal physical and elemental hits only. It cannot prevent all deaths. 99× is a damage multiplier, not guaranteed instant death. FP and stamina changes cover the cost types in the Lua files, not every possible resource drain.
6. To keep your progress with the original talisman properties, exit the game, choose Clear choices and Launch without mods. This opens the same isolated profile through ermod with an empty Gracekit folder. It is still an offline engine session. For ordinary vanilla play exit fully and use Steam normally. Never bring modified saves online.

A boss cap changes actual HP during fog fights within 80 m. It can skip phases or affect nearby boss bodies. Turning it off stops future changes. Neither that nor disabling a starting bonus, Torrent revival or summons rewinds existing events or saved progress.

The closed-source ermod-engine 0.9.0 stages files in the Proton prefix and starts a modded session outside protected online play. Only use it offline in single player. Crashes, lost progress and account penalties are possible. The engine changelog lists builds 2.7.1.0 and 2.7.2.0. Game updates can disable mods. Keep the build guard enabled.

## Factorio

Native Linux Steam app 427520, version 2.0 or 2.1. Close Factorio and keep Steam running. Launch from the panel with a dedicated mods directory. Avoid saves dependent on other mods. If prompted to sync a save's mod list, that may disable Gracekit. Use a new single-player map. Click Gracekit at the top left. God mode protects your current on-foot character through destructible. One-hit applies only to direct character damage against the enemy force. Run and craft scale character modifiers. Other bonuses may change final speed. Game speed doubles up to 10×.

Toggle off individually or use Restore all before saving or removing the mod. The mod stores pre-toggle values and restores them on reset. Kills and completed crafting persist. Never remove the mod with boosts saved. If you did save with effects on, reopen that save with the same mod, restore and save again. Use a separate slot. Mods can affect achievements.

## Luanti

Install into your user mods folder, typically ~/.minetest/mods. Enable patrick_gracekit for a solo world. Type /gracekit. God mode blocks negative HP changes sent through Luanti's modifier callback. Game-specific scripts may override physics or bypass damage callbacks. Restore all before leaving. Disable in world settings before removing the installed mod folder.

## Custom switches

Close the game. Choose a user-owned UTF-8 .ini, .cfg, .conf, .properties or .toml file. Use simple unambiguous key=value lines only. The line reader is not a full format parser. Avoid multiline strings, generated files or files shared with cloud sync. Select an existing numeric or boolean value, set its replacement and name the switch. This does not add new game capabilities. Enable before playing. Exit the game before restoring.

At each enable the current value and a complete private backup are saved before modifying the file. Switching off restores that key, preserving other edits. Active switches persist across app restarts. If the same key changes externally, the app refuses to overwrite it. Review the indicated backup. Return that one key manually to its prior value and click Restore again to clear the switch. Never copy an old file over newer settings without reviewing other changes. Restore all custom switches before uninstalling.

## Files, removal and credits

Look under ~/.local/share (or XDG_DATA_HOME) in patrick-util for settings, backup archives, switch-backups, game tools and last-launch.log. ermod/profiles holds separate progress. Keep these files. Remove the app with sudo apt remove patrick-util. This leaves user files, Luanti mods and saves in place.

The complete unchanged eng.tgz archive comes from https://github.com/Benehiko/elden-ring-mods/releases/tag/v0.9.0 by Alano Terblanche. See ENGINE-LICENSE. No game content included. The archive is checked against its GitHub SHA-256. This does not audit the executable. Four example scripts (class_flasks, overlay, level60, summon_anywhere) are from the same tag under Apache 2.0, see LICENSE and NOTICE. Parameter names checked against https://github.com/soulsmods/Paramdex/tree/master/ER . Unaffiliated with game publishers and WeMod.

App and mod source is included here. Run /usr/bin/python3 -B -m unittest in this directory to repeat the offline tests. The third-party engine is binary only.

## Read aloud (2.3)

Open Patrick UTIL and choose **Read aloud** on Home or in the top-right tool menu.
Open a PDF/TXT/Markdown file or paste text; the extracted text can be edited before listening.
Press Listen, then pause/resume or use the two 5-second skip buttons. The seek bar is measured
in original audio seconds; playback speed ranges from 0.25x to 2.0x, with a 0.65x default.
Ctrl+Space toggles playback and Ctrl+Left/Right jumps five seconds while in Reader.
Stop discards the temporary audio; the editable text stays in the window until you clear it
or exit. All processing takes place offline. Text-based PDFs are supported; image-only
scans need OCR first. Voice synthesis is eSpeak NG (synthetic/robotic voice) and mpv plays
the generated WAV with pitch correction. This requires installed espeak-ng, mpv and
poppler-utils, declared in package dependencies. No changes to the game tools.

### Writing mode (2.4)

Choose Writing mode in Read aloud. Words are individually synthesized at normal
speech speed (155 wpm), without time-stretching. The gap slider inserts 0.25–5
seconds of silence after each word, plus one extra second at sentence endings.
By default the gap is 1 second. Changing the slider during playback pauses the
audio briefly while the new timeline is built from cached word clips, then
restarts at the current word and preserves the paused/playing state. The displayed
word counter and 5-second controls follow this new audio timeline.
Long documents take longer to prepare on first use. Writing mode accepts up to
12,000 words and checks available disk space; audio and clips are temporary.
Isolated words may have slightly different pronunciation from context-aware speech.

### Reader 2.5
Clara and Miles are local display names for CMU Flite SLT and RMS. Playback starts
one section at a time and advances automatically. Times and word counts refer
to the current section. There may be a short preparation pause between sections.
Listening defaults to 1×. The earlier eSpeak voices are still available.
