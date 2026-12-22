# Tester 4: Signals, lanes and road rules

Start 11:04, end 11:43, 22/12/2026. No crash, no failed consistency check. Scripts are in /tmp/t/4 and run as `cd /tmp/t/4 && python3 NAME.py` on two.lwr. J = junction Cairo Way / Eastern Collector (1011,594).

1. WRONG. Opening a road's Lanes page changes the road and jams Undo. (b6.py) Click road 1070,594; Rules > No overtaking; open Lanes; Ctrl+Z eight times. Every press says "Undone: Junction approach" and No overtaking is never undone. Opening Lanes also wipes Redo ("There is nothing to do again"). Looking should change nothing. Cause: the "Choose lanes from" slider rounds the automatic value to 10 m, counts as changed, and is saved again after each undo. app/src/ui/inspect.rs, lane_rules().

2. WRONG. A road added to a junction that already has signals never gets a green, and nothing says so when it is built. (b17.py) Three-road signals at (-600,2600), then draw a 4th, 5th and 6th road. Only the Control page says they "would never get a green light", and that is the live plan. Expected: a green for the new road, or a notice. Seen on empty ground, not under traffic.

3. WRONG. When Event signal mode ends, it can shut roads out. (b9.py) Buy it at J for 1 month, join side streets to J's roads, wait. The old plan returns with the old road pieces: "S, Eastern Collector and W, Cairo Way would never get a green light". Delay reached 308 s on one approach. city/src/rules.rs end_temps().

4. WRONG. The same ending discards the player's later choice. (b13.py) Buy Event signal mode at J, then choose All stop. After the month J is back on its old signals.

5. WRONG. The end of a Temporary bus lane deletes the player's permanent one. (b8.py) Road 950,594 > Lanes > lane 1 "Buses, minibuses and taxis"; buy the temporary lane for 1 month. Afterwards lane 1 is "Everyone". end_temps() clears every bus-lane mask.

6. WRONG. A turn with no green in any stage gives no warning. (a3.py) At J, switch off Right for both Eastern Collector roads, Use this plan, run 2 minutes at 4x. Their delay reached 316 s and 313 s. The warning only checks whole roads (`missing` in inspect.rs). About blames "waiting at red" and suggests more lanes.

7. WRONG. A lane can be left with no exit, silently. `net` then reports "lane 0 of SegId(204v2) leads nowhere". Two ways:
   - (b3.py) J > Lanes: leave the west kerb lane only its left exit, then Rules > From W > left.
   - (b7.py) Lead that lane only to the east inner exit, then Change the east road (1090,594) to Collector road.
   Traffic still moved through J using the other lane. The panel's own rule is "A lane must lead somewhere". Hand-drawn lanes miss the rescue in world/src/graph.rs allocate().

8. WRONG. "Suggest timings" throws away the plan being edited. (b1.py) At J: One road at a time (4 stages), then Suggest timings: back to the old 2 stages. It also turns "Follows the traffic" back on for a fixed-time plan. city/src/inspect.rs suggest_timings() reads the live plan.

9. WRONG. Demolishing a road silently breaks a green wave. (b16.py) Two crossroads 300 m apart at (-600,2600), the second on One road at a time, green wave: both 62 s. Demolish a side road of the second: its cycle becomes 46 s, its neighbour stays at 62 s. world/src/net.rs forget_seg().

10. WRONG. After a green wave the panel offers "Use this plan" though nothing was edited, and "Put back" does not clear it. (a5.py, a6.py) The editor rounds greens to whole seconds: on the ring street the toast says 36 s and all four panels say 37 s. From reading only: pressing it gives that junction a different cycle from the rest.

11. WRONG. A ring street with 4 signals is announced as "7 signals". (a6.py) world/src/signals.rs street() walks both ways and counts junctions twice.

12. WRONG. About advises "switch to vehicle-actuated signals" at a junction headed "Vehicle-actuated signals". (b3.py) city/src/diagnose.rs:78.

13. CONFUSING. The signal editor keeps an old draft when the road changes. (a7.py) Demolish an arm of J: "Use this plan" appears unasked. Undo the demolition: a red "N, Eastern Collector would never get a green light", which describes the draft, not the live plan. The offer also appears right after buying Event signal mode; from reading only, pressing it cancels the purchase.

14. CONFUSING. With Follows the traffic on, the green slider, the bar and "Cycle" are not what happens. (a3.py) Panel: stage 1 = 6 s, cycle 38 s. About: "Stage 1 of 2, green for 24 s". Only "Between 6 s and 40 s" matters.

15. CONFUSING. Temporary measures cannot be undone. (b9.py) After paying ZMW 40,000.00, Ctrl+Z says "There is nothing to undo".

16. CONFUSING. A closed road does not look closed. (b19.py) Close road 950,594: no barrier or sign on the road. After about 48 s at 4x, About still shows 214 and 294 vehicles an hour. That is probably the slow average, not new traffic.

17. CONFUSING. Toll gate figures do not add up. (b18.py) "Lately: 15 vehicles, ZMW 6,150.00" with a top price of ZMW 40.00. Money is scaled up (toll_scale, city/src/game.rs:257), the count is not.

18. CONFUSING. At a six-road junction, "Turns not allowed" repeats words: "From E: right, left, right, ahead, left". Only the tooltip tells them apart. (b17.py)

19. POLISH. The temporary measures slider reads "For 1 months".

## Covered, no fault seen
- Green wave on Copper Road: two neighbouring lights, sampled about every 3 s for about a minute, kept their rhythm.
- Ban on cars and vans at 1085,594: 10 vehicles clicked over about a month, none a car or van.
- Fixed-time plan with a crossing stage and an empty stage: stages 1 and 2 ran as shown.
- The last stage cannot be removed; a whole road without a green blocks "Use this plan".
- All stop, 20 km/h limit (traffic then 16 to 17 km/h), booths, metering: traffic kept moving.
- signals.rs and flow.rs read, except most of the last 300 lines of flow.rs.

## Not covered
- Early green for buses, parking, solid lines, overhead signs, give-way and stop signs, lane arrows, free-flow gates, Take turns merging, lane and ban hours.
- Extreme greens and hand-set offsets.
- Upgrading a road with the signal panel open.
- Red-light running and collisions: no systematic check, only the pictures I took; none seen.
- "Nobody stuck for ever" was judged from delays and queues, not by following single vehicles.
- Crossing and yellow box were switched on, but their effect was not checked.
