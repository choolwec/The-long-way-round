# Tester 7: The careless player and the vandal

Start 11:04, end 11:49 UTC, 22/12/2026. Prefix for every line: `cd /tmp/t/7 && LWR_HOME=/tmp/t/7/home SIZE=1280x720 timeout 280 /tmp/t/play`. T = `load:/tmp/t/two.lwr settle`, C = `cam:-600,2600,0,60,420`, B = `key:R at:-650,2600 at:-550,2600`. "Game stops" = panic on the main thread; from reading shell.rs, the real game then closes with a message and saves a rescued copy.

## CRASH
1. **Demolish one road, let a month pass, undo: game stops.** `T cam:-85,2300,0,70,500 key:X at:-85,2300 key:3 run:45 ctrl:Z wait:5`. The city's new street takes the freed slot; `Slab::restore` returns false (core/slab.rs:70) and `Network::revert` (world/net.rs) ignores it; `turn_back` (city/edit.rs) never runs `check()`. Also happened after demolishing in 4 of 4 map strips where something was removed. Undo should restore the road or refuse with a reason.
   Milder form, WRONG: `T cash C B key:Escape key:X at:-600,2600 key:Escape key:3 run:45 net ctrl:Z net` says "Undone: Demolition", but 1,716 roads before and after: the road is not back.
2. **Ctrl+Z while still drawing: game stops.** `T C B ctrl:Z wait:5`. The road tool keeps the removed end (`Anchor::pos` from `Bench::aim`, app/tools.rs). Same with Smooth, Curve, a start on the middle of a road, and Ctrl+Y when redo removes the road being drawn from. Grid is safe. A very ordinary action.
3. **Ctrl+Z with the mouse button held in Demolish or Change type: game stops.** `T C B key:Escape key:X down:-600,2600 ctrl:Z wait:2` (or `key:U`). `Bench.sweep` keeps the removed road (`edit::remove`, `edit::upgrade`).
4. **Remove any road out of the region: city stops for good.** `T cam:-85,2750,0,70,500 key:X at:-85,2750 key:3 run:20 info`. At the next full hour: "The traffic simulation hit a fault and was paused", and again on every start. Six ways out tried, all six fail. city/measure.rs:48 still looks up the removed end in `world.gateways`. Undo in the same session repairs it. The message advises saving; undo is empty after loading, so that save can never run again.
5. **Escape on "New city" at the title: game stops.** `title wait:60 "press:New city" key:Escape`. app/ui/menu.rs:101 (`unwrap` on None). Also found by fuzz from the title.

## WRONG
6. **"Come back the same way" has no limit and doubles the bus line each press.** 14 presses on a 3-stop line gave "4524.3 km, about 10206 min". On Line 1 with extra stops frames reached 10 s and the run was killed (`logs/i_bus.log`). tooling.rs:731. On a 2-stop line it does nothing and says nothing.
7. **Undo does not bring back bus stops.** `T cash C key:R at:-650,2600 at:-550,2600 at:-450,2600 at:-450,2690 key:Escape key:Escape key:B wait:3 at:-620,2606 at:-580,2606 at:-500,2606 wait:3 "press:Start the line" key:X at:-600,2600 ctrl:Z key:B wait:3 "press:Line 2" texts`. The road returns; the line stays at "fewer than two stops".
8. **Two new cities called "My city" (the default) share one save; Save overwrites the first without asking.** `title wait:60 "press:New city" wait:3 press:Start settle press:Menu press:Save`, twice.
9. **Saved cities > Open during play throws the present city away with no question** ("Leave this city" does ask). `T cash C B key:Escape press:Menu "press:Saved cities" wait:3 press:Open` (needs one save). If the file is damaged you also lose the present city and land on the title with "This file is not a saved game."
10. **City's name grows.** Automatic saves are stored as "two automatic" (files.rs `safe` drops the brackets), but loading strips only " (automatic)" (app.rs:260). The city becomes "two automatic", its next automatic save "two automatic automatic". `T wait:20000`, open that save, `wait:20000`. From reading: rescued copies too.
11. **Escape does not cancel "Leave this city?"; it opens the Menu on top of it.** Shortcuts work behind both: X picks Demolish, Ctrl+Z removed a road, F9 saves. `T C B key:Escape key:Escape press:Menu "press:Leave this city" ctrl:Z net key:Escape shot:t7_x`. Both can still be closed with the mouse. "Save as a design" also ignores Escape and stays above other windows.
12. **Save names are changed silently.** Saving as "two.x" says "Saved as two.x." but writes "twox", over any city already called that.

## CONFUSING
13. The city keeps running while the Menu is open (08:02 to 10:32 in 25 s at 1×). `T press:Menu run:25 texts`
14. Undo history is not kept in a save. After loading: "There is nothing to undo", with no earlier warning.

## POLISH
15. Fast undo/redo piles messages down the map, over the minimap and off the screen (picture t7_toast.png). `App::undo` bypasses the limit in `toast`.
16. Find keeps the last search and adds new typing to it ("xr1" + "hos").

## From reading only
17. A rescued copy made after no. 1 probably holds the damaged network. If a loading thread stops, `arrive()` treats it as "not ready", so "Opening the saved city" would stay for ever.

## Covered, no other fault
- Fuzz: 33 earlier runs (3,000 steps set), 10 runs today of 3,500 to 4,000 (one stopped at step 352 by no. 5), and 6 of 3,000 with time running at 4× in between. All three saves, new games and title; 640x480 to 3440x1440. Every run that finished ended with faults [] and check Ok. Of the 3 earlier crashes, all were no. 5.
- Demolished all but the outer edge of the map and ran a month: fine until undo (no. 1). 8 street grids (200 roads), largest roundabout, 100 undos then redo then build, undo across save and load, month change in mid-drag, 180 speed/pause presses, tool changes and Escape in mid-drag, acting on a deleted junction, shortcuts while typing in Find and save name.
## Not covered
Several keys held at once (the script presses one at a time); thousands of roads by hand; blocking every junction; every window over every other except by fuzz; real window closing and the rescue message; Windows file names.
