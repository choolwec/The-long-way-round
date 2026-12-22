# Tester 5: Buses, vehicles, looking around

Start 16:55:50, end 17:40, 22/12/2026. No crash; every `net` had faults [] and check Ok. My scripts are in /tmp/t/5, run as `python3 NAME.py`; pictures are /tmp/play/t5_*.

## Findings, worst first
1. **WRONG, spoils: yes. A road overlay cannot be switched off.** Press F1, then F6. The menu says no overlay, but every road stays painted blue/red at full strength (still there 24 s later). Also seen after F2 and Lorries. Repeat: `y2.py`; t5_oa1 to t5_oa4. Likely cause: the fade only shrinks towards zero (app.rs:1006-1007), but renderer.rs:929 draws while `overlay > 0.0`. Workaround: F5, then F6.
2. **WRONG, spoils: yes. Double-clicking "Start the line" deletes the line.** "Close this line" appears under the pointer; there is no confirmation and no undo. Repeat at 1280x720: Buses, New line, two stops, `click:470,688` twice. ui/tooling.rs, `bus_options`.
3. **CONFUSING, spoils: yes. Ctrl+Z after closing a line undoes your last road instead.** The line stays gone. I built a road, closed Line 1 and pressed Ctrl+Z: "Undone: Road". Bus work is not in undo at all.
4. **WRONG, spoils: yes, if used. Undo then redo of a road loses its stops.** Build a road loop, put a line on it, Ctrl+Z the roads, Ctrl+Y. The roads return; the line has no stops and 0 buses. Repeat: `b2.py`. city/edit.rs `turn_back` restores buses only when undoing. (Demolish then undo works.)
5. **CONFUSING, spoils: yes. A repaired line never runs.** Demolish a stop's road on a two-stop line: buses become 0. Add a new stop: the red warning goes, but buses stay 0, with no warning and no "Use N" hint. Repeat: `b3.py`. transit.rs `remove_stop`; the hint needs a difference above 1.
6. **WRONG, spoils: only with many lines. The bus panel runs off the screen.** Line buttons never wrap. With 19 lines at 1280x720, "Start the line" and Line 1 are off the left edge and the small map is covered (t5_n6). Line names have no length limit; one long name also widens the panel over the map (t5_n4).
7. **WRONG, spoils: no. Passengers get trapped.** Take a stop off a line while people aboard are bound for it: they never get off and keep their seats. One bus carried the same 3 past both remaining stops for 100 s at 4x. Repeat: `a2.py`. transit.rs `bus_at_stop`.
8. **WRONG, spoils: no. False bus frequency.** Every new one-bus line I ran showed "one about every 4 min 36 s", even for a 1 min 20 s round. The first gap counts as 900 s (transit.rs `bus_at_stop`). From reading only: riders use this number to choose, so new lines look worse than they are. Before any bus runs it says "0 running, one about every 2 min 00 s".
9. **CONFUSING, spoils: somewhat. Ground overlays are nearly black at night.** Parking and Noise cannot be read against their legend (`y1.py`; t5_ovanoisenight, t5_ovbparknight). Road overlays are fine at night.
10. **WRONG, spoils: no. Line buses give a false destination.** Pointing at one says "33 km/h, going to outside the region". "Go to start" and "Go to destination" both fly to the same unrelated spot; "Same destination" counts all the buses. guide.rs `about`, inspect.rs `vehicle_actions`.
11. **WRONG, spoils: no. A bus at its own stop says "Behind a stopped bus".** Seen in `a2.py`. city/inspect.rs `state_of`.
12. **CONFUSING, spoils: no. Wrong right-click hint.** While planning stops it says "Right-click put the tool down"; it takes back the last stop.
13. **CONFUSING, spoils: no. Near misses are refused.** A click over 9 m but within about 25 m of a stop says "There is already a stop here." and does not add that stop to the line.
14. **CONFUSING, spoils: no. Closed roads seem busy.** About 12 game hours into a temporary closure, Copper Road read "305 an hour" and "204 an hour at 58 km/h". Your own closure is labelled "Council rule or closure". Repeat: `c3.py`.
15. **WRONG, spoils: no. "Still to go 0 s" on the last road.** One car drove another 24 s (`f1.py`). The current road is left out (city/inspect.rs, `skip(v.at + 1)`).
16. **CONFUSING, spoils: no. Through traffic going nowhere.** 50 of 1,420 vehicles read, for example, "From outside the region, to the east. To outside the region, to the east". I did not check whether these are two different exits.
17. **POLISH, spoils: no.**
    - Close Line 1 and start another: two "Line 2", both blue.
    - A blank line name leaves a tiny blank button.
    - The stop panel says "1 buses".
    - Removing a stop can leave the same stop twice in a row, with no warning.

From reading only: people waiting at a removed stop are dropped without finishing their day (`remove_stop`). A followed vehicle that gives up is announced as "That vehicle has arrived."

## Covered
- **Bus lines:** 2 to about 35 stops, 19 lines, same stop twice, come back the same way, rename, remove, close; roads removed under a running line, with undo and redo.
- **Vehicle panels:** all 1,420 in two.lwr. Home, work, reason and destination agreed, apart from the items above.
- **Following:** 10 vehicles; 5 arrived, 5 were still driving when I stopped. One crawled for over 4 minutes on Western Road; a later look at that road found only a signal queue.
- **Traffic:** three busy junctions and one new two-lane roundabout from above (`e2.py`). No wrong-side driving, overlap or sticking seen.
- **No fault found:** search, small map (one click, hide/show), kept views, camera limits, toll booths, temporary bus lane, demolish and undo of a closed road.
- **Random input:** seeds 51 and 52, 900 steps each, clean.

## Not covered
Stops on motorways (the code refuses them; not tried), "Visit it earlier/later", clicking pedestrians, turning the camera by hand, bus strikes, bus bays, event signals, free-flow tolls, how drivers react to tolls, the Buses, Satisfaction and Crashes overlays, storms, day.lwr and long.lwr.
