# Tester 2: The road builder

Start 11:04, end 11:48 on 22/12/2026 (44 min), two.lwr, 1500x1250, test money from `cash`.
Steps: `load:/tmp/t/two.lwr settle key:Space cash`, then Roads tool. (x,y) = `at:x,y` on the ground, camera nearly overhead. Unless stated: Collector road, Straight, Automatic, height 0. "h" = height set with PageUp/PageDown before that click. Scripts are in /tmp/t/2 (run `up.sh` first), pictures /tmp/play/t2_NAME.png.

No crash. Findings, worst first:

1. WRONG. Tunnel mouths are full of grass. The road reaches the portal, then vanishes under lawn; there is no visible carriageway going down. Steps: (-550,2860)-(-550,2760) h0; on to (-550,2680) h-6; to (-550,2560) h-6; to (-550,2480) h0; to (-550,2400) h0. View `cam:-550,2755,180,12,35`. Expected: a cut with road in it. n4.py, pictures d1-d3. From reading only: render/ground.rs:40 leaves tunnels out of the ground shaping.

2. WRONG. A road can cross itself with no junction and no refusal: two carriageways at the same height, trees in the lanes. Steps: (-650,2600)-(-500,2600); then Curve: start (-500,2600), bend (-560,2760), end (-620,2540). Expected: a junction, or the "crosses" refusal. world/edit.rs build_road skips every road that shares an end. n1.py, picture n_loop.

3. WRONG. Clicking the same side twice with Parallel (an easy double click) builds a second identical road exactly on the first and charges twice. Steps: (-800,2600)-(-650,2600); Parallel; click (-725,2605) twice: ZMW 690,000.00 taken each time. world/shape.rs clash() only sees roads that cross, not roads that lie along each other. n20.py.

4. WRONG. The same overlap by hand: (-690,2700)-(-450,2700), then with Shift (-680,2706)-(-440,2706). Accepted, half on top of the first. Nearly identical lines are accepted too: (-700,2600)-(-560,2600), then Shift (-690,2600)-(-570,2601). n2.py, pictures n_ov, n_dup.

5. WRONG. Two tunnels cross at the same depth with no junction and no refusal: (-700,2600)-(-560,2600) h-6, then (-630,2540)-(-630,2660) h-6. edit.rs, `passes` is true for any tunnel. n1.py.

6. WRONG. `net` faults, repeated on two fresh loads: Divided road, central bus lanes (-700,2600)-(-600,2600), then Collector road (-600,2600)-(-600,2680): "lane 2 ... (art_4_cbus) leads nowhere". The bus lanes stop dead at the bend. In one pass (n22.py, log n22.txt) this came with 17 other types at that bend, and with kerbside bus lanes meeting a Footbridge, Boulevard or climbing-lane motorway. The same log shows faults at T-junctions of kerbside bus lanes, but these did NOT recur when I rebuilt three of them. Random building also gave "lane 0/1 ... (mway_6) leads nowhere" after a demolition sweep (`python3 n21.py 7 150`, step 265); I could not reduce it. All faults went after undo.

7. WRONG. Parallel builds outside the map: (-2995,2880)-(-2995,2650), Parallel, click (-3000,2700). Built and charged ZMW 1,081,000.00. Other tools refuse with "That is outside the map." build_parallel has no bounds check. n1.py, picture n_edge.

8. WRONG. Tunnel slopes break the stated limit. The tag shows "Slope 20 %" to "22 %" for the ramps in finding 1, and 46 % for a hand-chosen Tunnel (-1250,-2300)-(-1500,-2300), all accepted; elsewhere the refusal says "this road allows 12 %". The rule compares only the two ends; the tag shows the steepest part. n4.py, n20.py.

9. CONFUSING. With Move, PageUp/PageDown over a road end acts and charges at once, with no price first. (-800,2600)-(-400,2600), M, point at (-400,2600), PageDown twice: the second press took ZMW 11,040,000.00 and the whole road disappeared underground. That is more than this save's real budget (ZMW 8,160,586.93). Undo works. app.rs:595-603. Seen in n10.py, where bridges also crossed the road.

10. WRONG (small). The price shown is not always the price taken: Guides off, (-900,2600)-(-300,2600): shown 2,764,687.25, taken 2,764,048.75. Also seen with Shift, Curve, Grid, Move (101,244.88 / 101,290.06) and Bend (154,233.88 / 154,630.63). Up to about 0.3 %, either way. Likely cause: tools.rs short() rounds places to 0.5 m, so the tag is not redone for the last small movement.

11. CONFUSING. Shift, "draw freely", also stops roads joining. Starting on an existing road with Shift held was refused all eight times with "Two junctions would be too close together.", which does not mention Shift. n13.py.

12. CONFUSING. A road drawn at ground height from the end of a raised bridge does not join it and says nothing. (-640,2520)-(-640,2680) h9, then (-640,2680)-(-640,2760) h0. n10.py, picture y2.

13. CONFUSING. Move never joins. Dragging a loose end onto a road or another road's end gives "This would lie across another road at the same height..." or "Another junction is too close to that place." Neither says to draw the link with Roads. n15.py, n16.py.

14. CONFUSING. Sweeping Demolish over council streets does nothing and says nothing; a single click explains. Demolish, `sweep:-60,-2,60,-2`. app.rs use_tool shows the reason only on a click; Change shares that code (from reading only).

15. CONFUSING. Shift, "whole street", took one 100 m piece of my own road, because each click while drawing makes a new street name. Four clicks along y=2600, then Change with Shift: 100 m changed. world/net.rs:325. n7.py.

16. CONFUSING. Drawing a motorway across a street is refused ("Motorways cannot have level crossings"), but changing a street with three crossroads to Four-lane motorway is accepted and keeps them. n8.py, picture x1.

17. POLISH. Road cards: with nine Arterial types only seven fit. The wheel and dragging the cards do nothing; only a very thin bar moves them. The position carries over, so Motorway can open with its first types out of sight. n5.py, n6.py.

## Covered, no fault found
- All road types built on open ground. Price per metre matched the card for all but the four-, six-, eight-lane and collector-lane motorways, which my price script missed; they were built later without a price check.
- Change by click and sweep, one-way following the hand, Turn around, demolish by click and sweep: money exact, undo and redo exact.
- Building through the city: count and compensation shown, taken and returned exactly; Civic Centre refused by name.
- Roads up to 6.4 km; bridges at +6, +9, +27; angles down to 10°; right-click step back in Curve and Grid; pick road (I); guide lines; grid over water refused; over-budget refusal.
- Refusals that explain themselves: too short, bend too tight, too sharp, too steep, not enough height, outside the map, costs more than the budget.
- About 370 random building steps: `check` always Ok; faults only as in 6.
- Demolishing and changing busy roads with traffic running: no vehicle seen off the road in the pictures.

## Not covered
- Traffic driving through findings 1, 2 and 5 (test roads were not joined to the city).
- Right-click or Escape in the middle of a Move drag: my script had put the tool down first.
- Junction layouts, bus lines, designs, small windows.
- One harness stop at 11:11 left an empty picture file; I took it for a full shared disk, not proven, not a game fault.
