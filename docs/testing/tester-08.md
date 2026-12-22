# Tester 8: Settings, keys and screens

Start 16:55:50, end after 17:26, 22/12/2026. `P` = `cd /tmp/t/8 && LWR_HOME=/tmp/t/8/home SIZE=1280x720 timeout 280 /tmp/t/play load:/tmp/t/two.lwr settle key:Space`. "VL" = Very large text. Laptop = 1920x1080.

## Spoils play: YES
1. WRONG (worst; the player is stuck). H (hide the interface), then Escape: bare picture, city stopped, and H, Escape, F9 and clicks all dead. The invisible pause menu is open. Only closing the window from outside is left.
   `P key:H wait:5 key:Escape wait:5 key:H wait:5 texts` prints no texts. Confirmed in the real game window (F11 alone still acted).
   Second way in: Designs tool, hold the button, press H, release: the save-design question opens unseen (`P key:P down:-700,2500 key:H up:-400,2700 key:H`, after `cam:-600,2600,0,60,420`).
   Should: Escape or H brings the interface back. app.rs back_out() sets open.menu; ui/mod.rs interface() returns early when hidden; asking() blocks every key.
2. WRONG. Launcher pages never scroll, by wheel or by dragging, and show no scroll bar. Saved cities shows about the newest 9; older ones cannot be opened or deleted there. Settings: Less movement, Go straight to the game, Come back here are out of sight. The end of Credits too. Seen in the real launcher; the same wheel works in the game window. (Linux; not tried on Windows.) Likely cause, from reading: launch.rs ui() draws the page in new_child inside an Area that does not grow.
3. WRONG. Tool buttons under the small map. When the usable height is about 560-620 points (laptop at 150 % with Large, or 125 % with VL; also 1024x600 Normal), the map covers Buses, Designs and undo/redo. Clicking there throws the camera across the city. `SIZE=1280x720`, text_size 1.25: `press:Buses info` gives tool Look. ui/mod.rs tool_bar(): two columns only below 560.
4. WRONG. Laptop at 150 % with VL (same as 1280x720, text_size 1.5):
   - New city > Short games: Start and Go back are below the screen, so a short game cannot be started. At 1366x768 VL only a sliver of Start shows. At 1024x600 VL no city can be started at all.
   - Top bar cut at both ends (":02", "Men"). At 1024x600 VL the clock, pause, Office and Menu are gone.
   - Change type panel runs off the left: Local and the first road card are cut.
   - Briefs box covers the overlay chooser and most of its key (F1, F4, F5).
   - Tutorial card covers Roads, Change type, Demolish and Designs, the tools it asks for; tool panels then cover its tasks and buttons.
5. WRONG. Settings window taller than the screen at the sizes in 3 and 4. The last rows cannot be scrolled into view: "Put all keys back" (from 1024x576 points), and at 853x480 also Quick save, music keys and Full screen. ui/windows.rs settings(): min_scrolled_height(540).
6. WRONG. While Settings says "Press a key", the pressed key also does its normal job. Ctrl+Z took back a ZMW 690,000.00 road; F9 saved; H hid the whole interface, Settings included; X took Demolish. `… press:Settings, scroll to Keys, press:R, ctrl:Z`.

## Spoils play: no
7. CONFUSING. Escape does not cancel "Press a key": it closes Settings and the wait stays. Opened again, the next key is bound (N became Build roads and Notices opened). Same on the title screen. No hint says how to cancel.
8. CONFUSING. Tab silently switches off all shortcuts: `P key:Tab key:R info` gives tool Look; Space then presses an unmarked button (speed went to 2x) instead of pausing. No visible focus mark. Click the map to recover. Confirmed in the real window.
9. WRONG. Full screen bound to a letter never works, and F11 no longer does either (real window, key O). Also hits anyone who gives F11 to another action, as the two swap. shell.rs compares "KeyO" with "O"; digits likely the same (from reading).
10. CONFUSING. Turning Full screen off on a 150 % laptop opens a window of 1920x1080, the whole screen, so with a title bar and task bar the bottom edge hangs off (measured in the real window; Windows itself not tried). At 175 % the launcher is taller than the screen: top trimmed, Play at the very bottom edge.
11. CONFUSING. Saved cities opens partly under the briefs box at 1280x720 Normal (laptop 150 %); its close button is half hidden until the window is clicked.
12. CONFUSING. Same size: a junction's Control page covers the top of the overlay chooser.
13. POLISH. Demolish: hold, press Escape, release: an empty red-edged message box. `… key:X down:-650,2600 key:Escape up:-500,2600 info` shows toast "". app.rs about line 858.
14. POLISH. Strong contrast changes only windows and button outlines. Top bar, tools, briefs, junction panel and small grey text stay as they were.
15. POLISH. W A S D and edge movement still move the map behind the pause menu.
16. POLISH. Shrinking the window folds the small map and shifts open windows over the clock; neither goes back on enlarging.
17. POLISH. Escape is ignored by the launcher's delete question. Settings has no "put back" except for keys. Key names read Comma, Period, OpenBracket.

## Covered
Every setting to both ends, with out-of-range and nonsense typing: clamped. Settings, keys and kept views survived a restart; damaged settings file loads. Swaps with Escape, Enter, arrows, digits, Ctrl keys; "Put all keys back" works where reachable. Mouse buttons are not accepted as keys. Keys while typing, dragging and in dialogs. Three overlay palettes: legible, no fault. Main windows and tool panels at 1024x600 and 1280x720 VL and 1920x1080 Small; spot checks at 1366x768, 2560x1440, 3440x1440: no layout fault at the large sizes. Real launcher and game under a virtual screen, 7 live sizes. Random input 3 x 1,500 steps: no faults. Automatic save at 1 minute works.
## Not covered
Not every screen at every size and text size. Sound (no device), real Windows, Alt+Tab, screen readers, Pause on important events (no urgent event came in 95 s). Colour blindness judged by eye only. Nothing new seen wrong in saves, undo, roads or signals.
