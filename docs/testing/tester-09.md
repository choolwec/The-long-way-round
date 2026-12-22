# Tester 9: Saves, files and damage

Start 11:04, end 11:40 UTC, 22/12/2026. Scripts are in /tmp/t/9: run `cd /tmp/t/9 && python3 NAME.py`. x*.sh drive the real program under Xvfb.

## INCIDENT: my fault, not the game's
At about 11:09-11:11 my script n7.py filled the REAL shared disk with a 46 GB file. The small test volume had been unmounted. The disk had no space from about 11:11:07 to 11:11:40. I deleted the file; 46 GB is free again.
- Empty (0 bytes) because of it: /tmp/play/t2_x4.png, /tmp/play/t3_r_s_x_slipnode.png, /tmp/t/3/b2c.txt.
- Possibly cut short: /tmp/t/2/out, /tmp/t/3/log.txt, /tmp/t/7/logs/g_205 to g_208.
- Testers 2, 3 and 7 should repeat anything that failed then. I did not contact them. The scripts now refuse to fill anything but the small volume.

## Findings, worst first
1. **WRONG, loses a good save.** A city whose name is 60 letters or longer is overwritten by the automatic save, with nothing pressed. " (automatic)" is added, then the name is cut to 60 letters, giving the same file. From 48 letters the word is cut ("...rivers a"). `a1.py`. files.rs:27, app.rs:961.
2. **WRONG, loses a good save.** Every new city is offered the name "My city". F9 or Menu > Save then replaces an older, different "My city" without asking. `n2.py`.
3. **WRONG, loses a good save.** Saved cities > "Save here" with another city's name replaces it without asking (a 20-year city was lost). `a9.py`. menu.rs:288. Names that differ only in removed signs share a file: "A/B" and "AB". The message shows the typed name, not the real one: "Saved as ../../escape." is "escape"; "." is "City". `n1.py`.
4. **WRONG, loses progress.** Saved cities > Open during play drops the present city at once, no question. If the chosen file is damaged, the player is left at the title with neither. `n6.py`. menu.rs:302, app.rs:456.
5. **WRONG, loses progress.** With automatic saves set to "never", the window's X closes at once: no question, no save. Menu > Close does ask. Real program, `x4a.sh`. shell.rs:312, app.rs:297.
6. **WRONG.** A failed automatic save is never mentioned. Full disk, three minutes at one-minute saves: no message, no save, an 856 KB "two automatic.part" left. `a2.py`. app.rs:284.
7. **WRONG.** Saved designs are missing after "Carry on" or Play in the launcher: the panel invites you to make a first one though files exist. The next is offered "Design 1", the name of an existing file. Real program: `x1.sh`, pics/xd1s.png; also `a6.py`. menu.rs:89 marks designs as read without reading them.
8. **WRONG, loses a design.** With Design 1 and 2, delete 1 and copy another: "Design 2" is offered and Save replaces the old one silently. "Delete this design" asks nothing. `a6.py`. app.rs:864, tooling.rs:885.
9. **WRONG.** settings.json is not written safely. Changing a view on a full disk cut it at 4,096 bytes; at the next start all settings, keys and views were back to default, unannounced. The game had said "View kept." `n10.py`. settings.rs:229.
10. **WRONG.** Opening an automatic save names the city "My city automatic"; the next is "My city automatic automatic", and so on, one more file each time. app.rs:260 looks for brackets that files.rs:27 has removed. `n2.py`. Rescued copies: same, from reading only.
11. **CRASH, damaged file only.** profile.json with a short-game medal above 3: opening Medals crashes. `a5.py`. life.rs:250.
12. **CRASH, damaged file only.** A design file with missing junctions is listed; choosing it and pointing at the map crashes. `a7.py`. world/src/edit.rs:415.
13. **WRONG, altered file only.** A save with bad contents but a corrected checksum stays on "People are settling into their routines" for ever; Escape does nothing. `n6.py`, old/bad43.lwr. world/net.rs:406.
14. **WRONG.** New city accepts a 1,200-letter name; the pause menu is then taller than the screen and its buttons cannot be reached. F9 works. `b1.py`, /tmp/play/t9_hugename.png.
15. **WRONG.** Two games on one folder: no warning, and one wipes the other's medals (12 became 6). `b1.py`. Saves stayed whole (`x2.sh`).
16. **CONFUSING.** One unknown value in settings.json discards every setting silently (`n10.py`). An unreadable profile.json silently loses all medals and is then written over (`a5.py`).
17. **CONFUSING.** A Delete that fails (read-only folder, or a folder with a save's name) says nothing. `n9.py`, `n7.py`. files.rs:77.
18. **CONFUSING.** An unreadable Saves folder shows "No cities have been saved yet." `n9.py`. files.rs:51.
19. **CONFUSING.** "Carry on" offers the newest file even if it is a folder or damaged. `x3.sh`.
20. **POLISH.** Chinese and Japanese names show as empty boxes. The launcher shows ". Saved just now" when a save has no .txt. X.LWR in capitals is not listed. Messages contain "(os error 28)" and "NodeId(1215v2) has a missing segment". A 30 MB .txt beside a save took memory to 7.3 GB. pics/m4.png, `a4.py`, `a7.py`.

From reading only: on Windows, "My City" and "my city" would be one file, and CON or NUL may fail on some versions.

## The earlier stops
- gx.log, gy.log: the script destroyed the window (xdotool windowclose) and the window library stopped. Not a game fault; a proper close request works.
- n10.py: no stop recorded; run to the end it gives finding 9.
- n9.py's "EXIT -7" under ulimit -f: the test program stops at start-up, before any save. I take this to be the software renderer (not proven). A 2.3 MB volume was used for the full-disk tests instead.

## No fault found
- 468 randomly damaged saves (`n4b.py`; an earlier run of 1,004 also ran without a crash), and 16 cut, empty, wrong-type, newer-version, folder or link cases: refused with a plain message.
- Save-load-save of two, day and long: roads, junctions, money, budget, briefs, notices, bus panel and three junctions' signals equal, apart from seconds of running time.
- day.lwr: built on, undo and redo, 600 random steps, a month played, saved and reloaded.
- F9 with each of 8 tools; at 23:00 and at the month change; while settling (ignored). Undo after loading says there is nothing to undo.
- 600 saves listed. Full disk, read-only or missing home: F9 says it failed and the good save stays.
- 84 random settings and profile damages; a save claiming 4 GB; odd custom road files.
- Killed 12 times during bursts of F9: save whole each time (I cannot show that a kill landed mid-write).
- Launcher list, Carry on, and Delete with its question.

## Not covered
- Saving during a siren: none was found in 35 s. Renaming: the game has no such command.
- Bus lines and signals changed by the player just before saving; own saved views across a reload.
- The Windows program: wine itself aborts here.
