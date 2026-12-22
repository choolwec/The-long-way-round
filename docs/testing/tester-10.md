# Tester 10: Installer, launcher and starting up

## Findings
- POLISH: desktop shortcut "Start in" is the Soundtrack subfolder, not the game folder (game.nsi: section Desk uses the SetOutPath left by section Music; fix SetOutPath "$INSTDIR"). Seen in the .lnk after a normal install.
- POLISH: setting up into another folder leaves the first copy (45 MB) behind with no way to uninstall it from Windows (game.nsi writes only one entry). Repeated: setup.exe /S, then setup.exe /S /D=C:\Other.
- Covered 17:03: hand install, silent, cancel, over running game (hand + silent), over Version 2, odd folder, uninstall silent, foreign file kept: no fault.
- CONFUSING: newest save damaged: launcher "Carry on" lands on the title with only a small "This file is not a saved game." top left for 6 s; does not name the city nor suggest another; Carry on (launcher and title) keeps choosing the damaged file though a good save lies beside it. launch.rs home(), app.rs arrive(). Repeat: write "x" to Saves/t.lwr, Carry on.
- WRONG: text size Very large on a 1080p screen with Windows scaling 150% (= 853x480 points): Map button and V do nothing (guide.rs:99 folds it again every frame below 560 points), and top bar is cut at both ends (clock, date, Menu). Repeat: settings.json text_size 1.5; LWR_HOME=.. SIZE=1280x720 play load:/tmp/t/two.lwr settle press:Map shot:x
- POLISH: making the window small once folds the small map for good; it does not come back when the window grows (same line).
- CONFUSING: game goes on (time, money, deadlines) while minimised or behind another window; no setting to pause.
- Covered 17:09: launcher pages, Play, Carry on, real mouse, keys, F11, minimise, restore, maximise, WM_CLOSE keeps "(automatic)".
- WRONG (lost progress, SPOILS PLAY: yes): game can be started twice with no word. Older window closed last writes its older city over "(automatic)". Repeated: game A on My city; second launcher, Carry on, play to 01/02/2029, close (automatic = 01/02/2029); close A: automatic = 01/01/2029, the month is gone. app.rs close()/keep(), launch.rs has no single-instance check.
- WRONG (rare, SPOILS PLAY: yes): if the city cannot be written when the window is closed (disk full, file held by a virus scanner or OneDrive), game closes with no word and the work is gone. Repeated with a folder named "My city (automatic).lwr" in Saves, then closing the window. app.rs close() ignores keep()'s answer.
- WRONG (SPOILS PLAY: no): starting once in Safe mode overwrites the player's settings for good: full screen, shadows, preset, refresh, most vehicles (12000 became 5000) stay reduced at every later normal start, with no word. shell.rs run(): app.set.safe() then close() saves. Repeat: full_screen true, max_vehicles 12000, `game --safe`, close, read settings.json.
- Covered 17:14: closing during loading (4 moments), kill, damaged save, Saves folder blocked: no crash.
- WRONG (SPOILS PLAY: no): own music folder never starts by itself: at each start Music shows "Nothing chosen", Play. The game's soundtrack does start. app.rs:208 start_music: audio.folder(f) without play. Repeat: settings.json music_folder = folder with music, start, open Music. Likewise a chosen folder that has become empty gives silence, no soundtrack.
- POLISH: a damaged music file is skipped, but Music then shows for good "bad could not be played: An IO error occurred while reading, writing, or seeking the stream." while another track plays.
- Covered 17:18: music folder missing, empty, damaged, truncated, odd names, no sound device: no crash.
- POLISH: launcher's "Delete the saved city?" question ignores Escape (window focused; launch.rs ask_delete never looks at the modal's wish to close). "1 minutes played" (launch.rs side()).
- Covered 17:21: first-release save opens, plays on, old "automatic" name handled; close from menu; launcher returns; hidden launcher uses no processor time.
- CONFUSING (SPOILS PLAY: slightly): the opening logo "ends at any click", but the click also presses the hidden title menu beneath. Click at 200,608 (1280x720) on the dark logo screen closes the game at once; at 200,290 it opens New city. ui/mod.rs:220 opening(). Repeat: game --play, click there within the first seconds.
- WRONG (rare): a new city is not saved until the first automatic save after 5 minutes of play; kill or power cut before that leaves nothing at all (repeated with kill -9 after about 3 min).
- POLISH: Roads panel covers part of the small map and its Hide button at 1280x720.
- Covered 17:24: new city, tutorial step 1, camera with real mouse, right/middle drag and wheel.
- WRONG (LOST CITY, SPOILS PLAY: yes): opening the older manual save destroys the newer automatic one. "My city (automatic)" 01/02/2029, "My city" 01/01/2029: open "My city", close the window at once: automatic is now 01/01/2029. Same when a file named "My city.lwr" from a backup folder (another city!) is double-clicked and closed. No question, no second copy. app.rs close()/keep(); autosave after 5 min does the same (app.rs:1014).
- Covered 17:28: portable from read-only folder with spaces and "&", interactive uninstall with "Yes", .lwr path with accents: no fault. Double-click on .lwr itself could not be tried (wine).
- WRONG (small screens): launcher is a fixed 1060x640 points; at 1920x1080 with 175% scaling, or 1366x768 with 125%, it is taller than the screen: Close, Minimise and drag strip lie above the edge. Seen with a 1600x900 screen at 150% (window 1590x960 at y -30). launch.rs SIZE.
- Covered 17:28: damaged settings/profile, skip launcher, silly window sizes: no crash.
End 22/12/2026 17:28
