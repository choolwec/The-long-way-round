# Tester 1: The beginner

Start 22/12/2026 16:56
- WRONG: tutorial 2: F follows the vehicle but is never ticked; pressing the Follow button afterwards switches following OFF, still no tick. app.rs:618 lacks tutor.did(Followed).
- POLISH: Welcome notice dated 01/09/2026, game starts 01/01/2027. 
- CONFUSING: Escape with the "Show on the map…" list open closes the list AND opens the pause menu (or drops the selected junction). press:Show on the map… key:Escape
- POLISH: notice pop-ups cover the tutorial card title (first brief arrives during it).
- WRONG, SPOILS PLAY yes: once any coloured overlay has been shown, F6/"No overlay" never takes the colours off roads; menu says "Show on the map…" (off). After 930 frames still painted, stale. `load:/tmp/t/two.lwr settle key:Space worst:0 key:Escape key:F3 wait:20 key:F6 wait:900 shot:t1_ov2`. renderer.rs:929 `view.overlay > 0.0` with exponential ease in app.rs:1011 never reaching 0. Tutorial 4 tells every beginner to do it.
- CONFUSING: "Signal stages" (brief 1 hint, Manual p4) does not exist; page is "Control". "Lane connections" (Manual p4,5), "choice point" (Manual p5, How to play>Lanes) labels: page is "Lanes"; "Choose lanes from" on road panel.
covered to 17:03: title, How to play, new game std, tutorial 1-7
- CONFUSING: after placing a junction, tool stays armed and shows red "This would lie across another road…" over the junction just built.
- WRONG (no warning): Buses: "Start the line" turns at once into "Close this line" in the same place; a double-click makes and deletes the line, no confirmation. 
- WRONG: buses, stops pending: hint "Right-click put the tool down" but right-click takes back last stop.
- POLISH: 1 bus on a 2 min 39 s round shows "one about every 2 min 00 s".
- CONFUSING: Ctrl+Z after starting a bus line leaves the line and undoes the previous road work instead (roundabout ZMW 4.96M). Tutorial 6 says Ctrl+Z takes work back.
- CONFUSING, SPOILS some: Change type (U): opening the Arterial tab highlights no card and keeps the unseen earlier type (Collector). Clicking a four-lane road charges ZMW 252,992.14 and NARROWS it to a two-lane collector. Tip shows only price + length, never the type. Steps: worst:0 key:U press:Arterial click:300,340.
- CONFUSING: brief 1 "done" (71→48 s) then same work gets notice "Worse than before… 55,343 to 69,172 hours a month", and Results headline "-9,493 hours a month given back", which doesn't match 13,829. Free signal retiming never shows in Results though text says every piece of work does.
covered to 17:09: tutorial 8, brief 1 completed by its hint, results, programmes
- WRONG: tutorial 3: pressing Space (as told), 1, 2, 3 is never ticked; only clicking the speed buttons is. app.rs:599-606.
- WRONG: New city says seed decides "its river, hills, town and people"; every seed gives the identical river, hills, roads (1653/1183), streets, buildings (United Chisenga Chambers). "Another" changes nothing visible. world.rs:154.
- Overlay colours also survive Leave → Carry on (same session).
- POLISH: starting money shows ZMW 55,999,999.05 (Relaxed) / 32,000,000.48 (Demanding).
- WRONG: short games: "12/18/24 months" on New city, but card at start says 13/19/25 months left.  It really ends a month late: ways.rs:134 months+1.
- CONFUSING: Gridlock opens at 1.47 times = gold medal already shown; "Get the city moving again" looks won at the first second.
- CONFUSING: How to start.txt step 4 "leave the tutorial on": New city has no tutorial choice; it just appears.
- POLISH: tutorial progress is not saved; reopening the city starts at 1 of 8 again.
- WRONG (portable copy): Manual p3 and launcher Help say "use Safe mode in the Start menu"; portable zip has no shortcut and "nothing is installed"; only the installer makes one (game.nsi:85). from reading/zip listing.
- WRONG wording: Manual p5 "turn detectors off" – UI box is "Follows the traffic".
- WRONG: Manual p5 + How to play>Lanes "drag from a lane's end to the lane": dragging does nothing (drag:494,310,680,475); clicking lane then lane works, as the panel says. inspect.rs:917 Sense::click.
- CONFUSING, SPOILS some: Junction tool: open Signals (or any) tab, no card highlighted, click junction → builds the earlier hidden choice "Single-lane roundabout: ZMW 2,160,000.00". J; press:Signals; at:113,617. (Same fault as Change type.)
- CONFUSING: single, two, three-lane, turbo, signalised roundabout on Cairo Way/Independence all cost exactly ZMW 2,160,000.00.
covered to 17:17: all 6 short games + free + 3 difficulties opened; save/reopen mid-tutorial; junction tool
- WRONG small: City report "Built by you" 1.6 km after every work was undone; undone work counts towards the road-builder medals.
- WRONG at Very large text on 1366x768: tutorial card covers the right column of tools (Roads, Change type, Demolish, Designs unclickable); road/junction tray covers card's buttons; New city > Short games is taller than the screen, title and Start half cut off. TUTOR=1 SIZE=1366x768 with settings text_size 1.5.
- WRONG: How to play > People and results "Click any vehicle and choose Keep in touch" (People window similar): lorries, deliveries and through-traffic have no such button; 11 of 14 vehicles tried at 05:33 (veh:3 … veh:1000).
- POLISH: refusal says "The city authority looks after this local street", elsewhere "council streets".
- CONFUSING: brief 2 hint "Look at the route on the map first" but no route is drawn anywhere; Go there shows only the hospital; the fire station must be found with Find.
- POLISH: Briefs "Go there" leaves the window open over the very place it goes to (1280x720).
covered to 17:22: brief 2, find, short fuzz with tutorial (no faults)
End 22/12/2026 17:27. covered to end: two-lane roundabout on brief 1, 3 fuzz runs of 3,500 steps, no faults
