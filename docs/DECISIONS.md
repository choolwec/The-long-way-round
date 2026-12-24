# Decision log
One line per decision. "Delegated" means the owner asked for decisions to be made without waiting (21/12/2026).

1. Delegated: specifications are one file per layer (docs/specs), with a section per component, not 74 separate files. Same content, less repetition.
2. Delegated: components are modules inside eight crates (core, world, people, traffic, city, render, audio, app). Crate dependencies enforce the build order in design section 2.5.
3. Libraries, checked on crates.io 21/12/2026: wgpu 30, winit 0.30, egui 0.38, rodio 0.23, glam, serde, postcard, lz4_flex, rayon, rfd. wgpu is 30, not 31, because egui 0.38 needs 30.
4. Windows builds are cross-compiled from Linux (x86_64-pc-windows-gnu). Pictures are rendered in software with Mesa llvmpipe.
5. World axes: x east, y north, z up, metres. Renderer uses the same axes.
6. Two clocks. The calendar clock runs one day in 240 s of play (design 3.3). Vehicles move in real seconds ("drive time"). A drive is therefore reported in drive minutes, and lateness is drive time lost against the plan.
7. The two traffic levels share the same per-lane ordered vehicle lists. The simplified level uses a queue-and-flow speed rule and no lane changes, so handover needs no conversion.
8. A roundabout or interchange is a group of ordinary nodes and one-way segments created by a template, so "convert to free-form" needs no conversion.
9. The game is kept under 200 MB installed.
10. Local streets are made when a cell first becomes urban and are kept when its type changes later; only buildings are replaced. Regenerating streets under live traffic and player roads would break connections.
11. The simulated residents are a sample. Shares are set so that Standard keeps about 1,500 vehicles on the road at the start; more than about 2,500 locks up the opening network. The 10,000 cap is headroom for growth.
12. When bus lines exist, extra riders are drawn so that a line has believable custom without adding cars.
13. Buses run through the night, because a simulated day is only four minutes.
14. One simulated day stands for a month, so tolls and fares are multiplied by 30 in the accounts.
15. A roundabout lets in only as many vehicles as its lanes hold (55 percent of their length), and never when the exit wanted is full. Without this rule rings lock solid.
16. A driver who cannot get onto the road for 240 s gives up the journey.
17. Four months are simulated before the player arrives, so that briefs are measured against ordinary traffic.
18. Junction delay and journey times in briefs are running means over about a month, not the moment's reading.
19. Starting funds ZMW 40 million and grant ZMW 30 million a year on Standard. These are balance values, not real costs.
20. Delegated: the look was approved from software-rendered pictures. Haze hides the edge of the map, paving and lamps follow the road class, and rivers keep full terrain detail so that banks stay smooth.
21. Three graphics choices, "Feel first" (default, draws at 720 lines and scales up), "Balanced" and "Look first". Quality also steps down by itself when frames are late.
22. The typeface is Inter, bundled, so that text looks the same on every machine.
23. Demand limits itself: when journeys take much longer than on empty roads, some people stay at home. This keeps a neglected city slow, not locked solid.
24. Reputation drifts back towards 50 a little every year, so that old failures and old successes both fade.
25. Goals for junction delay never ask for less than 12 seconds.
26. The title screen shows a bundled, already busy city, so that it opens at once.
27. Vulkan is tried first, then Direct3D 12, because Vulkan is what the game is tested with.
28. Version 1 was a zip with one program file. Since version 2 there is an installer as well (see 32). Both are unsigned, so Windows may warn before the first run.
29. Late game made fairer after 20-year test games: ordinary growth waits while journeys are bad, people cut trips sooner, and missing the same rule again costs 0.4 points, not 2.
30. Version 2 adds things to see and do before new systems: a fuller city, residents who write, measured results, programmes, medals, free building and six short games.
31. The launcher is the same program without arguments. It uses no city renderer, so it opens at once, and it offers safe mode after a fault.
32. The installer (NSIS) installs for one user without administrator rights, and its uninstaller keeps saved cities unless told otherwise.
33. News, soundtrack and manual ship with the game. Nothing uses the internet.
34. Results are measured against the trend in the rest of the city, because traffic grows whatever the player does.
35. Suggest timings used textbook values that made queues longer here. It now assumes 1,500 vehicles an hour a lane, greens of at least 12 s and detectors. In trials on ten busy signals and four seeds it cut mean delay by 18 to 33 percent against leaving them alone.
36. The first brief picks a junction where drivers wait at least 20 s, and asks for a cut of a fifth, so that a beginner's first sensible change can win it.
37. The council holds back new funding above two and a half years' grant, and a year without any work costs reputation. Before this, doing nothing earned praise and over ZMW 1 billion.
38. A council rule that is never met is abandoned after three checks. It used to complain twice a year for the whole term.
39. Text grows only as far as the interface still fits (1,150 by 640 points). On a small or highly scaled screen the largest sizes are therefore reduced, and Settings says so.
40. A save never replaces a later save or another city of the same name. A second line beside each save holds the seed and the game time; without it, the old file is set aside.
41. The game takes a lock on its folder, so it runs once at a time. It waits while its window is minimised.
42. Short games are always played at Standard, because their medals were set there, and they end on the month they promise.
43. Bus lines are outside undo. With the bus tool in hand, undo takes back the last planned stop and never road work; closing a line asks first.
44. Accepted for now: late in the twenty years money matters less and problems repeat; a followed vehicle that gives up is said to have arrived; through traffic may leave on the side it came from.
45. `main` holds finished work from 22/12/2026. The design and the testers' reports are kept in the repository so that work can go on from a copy of it alone.
46. Detailed models are files made by scripts and read at the start, each with up to three levels of detail. A file replaces a model built in code by having its name; everything else is a prop that code places. Without the file, or with "Detailed models" off, the old drawing is used, so nothing is lost if a model is missing, bad or too heavy. Colours sit on the corners and there are no image textures, because the laptop's graphics share the processor's memory.
47. The agents that make the models hand over their commits as a file and get no access to GitHub, so no token is needed. Each has its own files, and `houses.rs` was split for that.
48. Speed is measured with `--bench`, which flies fixed paths in the real window with its own settings folder, so that figures can be repeated and the player's cities are never touched.
49. Shadows of vehicles and trees that are not close use the simplest shape. The difference cannot be seen, and it wins back most of what the detailed models cost at street level.
50. When the town grows, only the 500 m pieces of the map near a change are gathered and planted again. A change to a yard counts as a change, because wild trees keep off yards.
51. The scene is drawn in a format of 32 bits for each point instead of 64, because shared memory is the narrow place on the laptop. The picture kept from frame to frame stays at 64.
52. Small props cast shadows only within 90 m, and distant props and trees use simpler shapes for shadows.
53. The picture kept from frame to frame is now stored in 32 bits as well, as a square root with a little grain. This replaces the last sentence of 51. By day and at night no difference could be seen.
54. When models and ground change the look, the same twelve views are drawn before and after (`docs/testing/pictures/tour.sh`), and speed is measured on the laptop before a version is packaged.
55. Kept strips, medians and roundabouts are always greener than open land. Open land stays a dry savannah green, with no dark patches.
56. Fields are drawn at any distance, because they give the far land its colours. Other props end where they would cover less than 2.5 points of the picture, worn borders at about 1 km, and flat things throw no shadow.
57. Trees over 1.1 km away use a shape made from the far one at the start, so model files need no fourth level.
58. When roads are rebuilt, every vehicle stays where it physically stands and takes the lane now under it. Only a road that was moved or bent carries its vehicles along, by 45 m at most. Whoever has no road left, or no room in the queue within 8 m, leaves quietly and their journey counts as made. Narrowing or removing a full road can therefore make a hundred vehicles or more leave at once.
59. The number of a road is not proof that it is the same road, because undo gives numbers out again. Vehicles, blocked lanes and counts are only carried over where the shape agrees too.
60. A road or junction is never refused because a road is in the way. What it covers is cleared, what it crosses is joined, and cut ends are led to the new road where a sound link of ordinary length exists; otherwise a note says how many roads now end there. Only water, slopes, the edge of the map, the seventeen landmarks and bends too sharp for a motorway still refuse. Landmarks stay because goals refer to them. Moving or bending a road still refuses to cross another, because there the old roads are the ones being kept.
61. While following, the camera belongs to the vehicle: it stays behind it, lets the player look round and then swings back. It keeps out of walls, and the old view returns when following ends.
62. The tutorial's challenge is a real junction of the player's city, because a staged one would teach a staged answer. Copper Road and Westbank Road is chosen when it still has signals. Each cure is judged against the same day without it, played out in a copy of the city on another thread, because traffic grows and changes with the hour. In twelve new cities better timings helped in eleven (on average 74 s lost without, 56 s with) and a two-lane roundabout with its narrow approaches widened then helped in all twelve (38 s without, 15 s with), for ZMW 5,403,113.81. Without the wider approaches it helped in only eight, and turn lanes in ten by less. The same roundabout made Cairo Way and Westbank Road about four times worse, so the last step warns of that. When a cure does not pay, the tutorial says so.
63. A roundabout needs room between its roads. Where two meet almost side by side, the lesser is now joined to the other further out, and the rest keep their places. Only if that fails is the layout laid over the roads.
