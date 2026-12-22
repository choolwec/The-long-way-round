# Tester 3: Junctions, interchanges and saved designs

Start 11:04, end 11:41, 22/12/2026. Scripts in /tmp/t/3 (run `python3 /tmp/t/3/NAME`); pictures in /tmp/play. Save two.lwr, 1600x900, budget set with `cash:1`.

1. CRASH. Ctrl+Z after the city has itself added streets next to your work. Rebuild a junction, play past the end of the month, press Ctrl+Z: panic "stale key", crates/world/src/net.rs:243, on the undo rebuild. From reading shell.rs:418, the window closes and tries to save a rescued copy. Repeat: `c1.py p_x 30 3` (rebuilds the junction at 1011,594 as Crossroads give way, 4x to 01/02/2029 when roads go 1711 to 1716, Ctrl+Z). Crashed 3 times out of 3 with p_x and once with s_x. Undoing a far-off build after the same growth is fine (`c4.py`). Cause, from reading: Network::revert (net.rs:260) puts old roads back over ones the city has since changed; undo is kept 1.5 months (city/src/game.rs:341). Should undo safely or refuse.

2. WRONG. Layouts ignore slope. At (1650,2600), a gorge, the road tool says "Too steep: 63 %, and this road allows 12 %", but Two-lane roundabout, Displaced right-turn, Diamond and Crossroads are accepted at the flat-ground price; the roundabout is torn across the gorge. `b10.py`, t3_sl_r_2, t3_sl_i_diamond. world/src/template.rs `place` has no slope check.

3. WRONG. Layouts can be built over the map edge; part is buried or invisible. Two-lane roundabout at (2990,2600), also Displaced right-turn and Diamond. Saved designs refuse properly ("Part of the design is outside the map."). `b3.py`, t3_e_s_displaced_edgeE.

4. WRONG. Layouts and saved designs placed in the lake (-2300,-2500) raise their own island at the ground price: roundabout ZMW 4,960,191.44, the same as on land. `b3.py`, `d2.py`, t3_d_lake. Should be a bridge price or a refusal.

5. WRONG. The Junctions tool changes council junctions. At (413,-310) the panel says "Only council streets meet here, so the junction is not yours to change" and Demolish refuses, yet Rebuild takes ZMW 5,355,820.57 and builds a roundabout, clearing two buildings. `b10.py`, t3_council. template.rs `place` never calls `may_edit`.

6. WRONG. Rebuilding charges for the full length of every existing road at the junction, even when nothing is built. "Crossroads, all stop": ZMW 1,630,237.56 at (995,-215), ZMW 19,671,688.50 at the slip-road junction (180.6,-2222.4). The Control page has the same setting at no charge (from reading, inspect.rs:573). T, Y, give way, all stop, refuges, signals, bus priority and split phase all cost the same. `b2.py`. template.rs `join_existing`, back < 2 branch.

7. WRONG. On an existing junction several layouts do not build what they are named for, at full price, with no warning: T-junction and Y-junction are accepted on 4 and 5 roads and leave them all; Crossroads with refuges adds crossings but no islands (t3_f_4sig_p_refuge); bus priority adds no bus lanes (from reading: existing road types are kept).

8. WRONG. Hamburger roundabout: the road across the middle is built (sketch, text and road count show it) but hidden under the grass island and trees. `b6.py`, `b11.py r_hamburger`, t3_c_r_hamburger. render/src/roads.rs `island`, line 784.

9. WRONG. Designs lost through clashing file names. "A/B", "A:B" and "AB" show as three cards but share AB.json; after a restart only one is left. Deleting one deletes that file. ".." is saved as City.json. `d1.py`, then `d2.py`. files.rs:24. From reading only: names alike in their first 60 characters clash too, and "Alpha"/"alpha" would on Windows.

10. WRONG. Saving under a name already used replaces the old design with no question; the message is the usual "Design saved." `d1.py`.

11. WRONG. "Delete this design" acts at once, no question; Ctrl+Z says "There is nothing to undo." `d2.py`.

12. WRONG. The Save design dialogue lets keys through: R takes the Road tool behind it, Ctrl+Z reaches undo, Escape does not close it. Its name box is not ready for typing, so a typed name is ignored and the design is saved as "Design 1". `d3.py`, t3_d_leak.

13. CONFUSING. Height set in the Road tool carries into Junctions. After PageUp three times, Crossroads is built 9 m up for ZMW 3,136,000.00, not ZMW 784,000.00. The pointer tag says "Height +9 m"; the Junctions panel and key hints say nothing. `b8.py`, t3_h_px.

14. CONFUSING. Sketches of Jughandle and Median U-turn are the same plain cross as Crossroads; slips and turning places are cropped off. template.rs `close_up` (48 m).

15. CONFUSING. Only 6 of 14 interchanges show, and the mouse wheel does not scroll the design cards (`d2.py`); no arrows.

16. POLISH. Vehicles vanish with each build, undo and redo while paused: 1,388 fell to 1,320 over 36 builds, each undone, redone and undone. `b2.py`.

17. POLISH. The tag and the money taken differ by up to about ZMW 21 on large interchanges (Four-level stack 231,145,912.06 shown, 231,145,890.88 taken). `b9.py`. The name "Signals with all-pedestrian phase" runs off its card.

## Covered
- All layouts placed on open ground, with undo, redo and `net`: no faults, and money returned exactly.
- All 18 layouts that can rebuild a junction, tried on 3, 4 and 5 roads, a council junction, a roundabout entry and a slip-road junction. Size and arm-count refusals read clearly.
- Traffic (about 5 hours of game time each): 4-road junction with 13 layouts and 5-road junction with 4. No jams; service A to C where the panel was read; for the roundabouts judged by picture only. Hamburger joined into the city carried little traffic.
- Docking, Shift, turning, size, number of roads, overlap refusal, too little money, buildings cleared: no other fault.
- Designs: saved, named, turned, placed, undone, deleted, 154-road design.

## Not covered
- Not offered in the game: mirror, rename, import, export; search or Recent in the junction library.
- Traffic through interchanges joined to real roads, lane by lane checks, "is in the way" refusals for special buildings, road types used, day.lwr and long.lwr.
