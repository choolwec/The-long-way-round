# The Long Way Round: final design (traffic and roads game)

Agreed on 21/12/2026, before any code was written.

> **Read this as the original agreement, not as a description of the finished game.** It is kept unchanged below. Where the two differ, `docs/DECISIONS.md` and `docs/specs` are right. The main differences:
>
> - Later requests added a launcher, logo, soundtrack, manual and installer; free building and six short games; residents who write, measured results, city programmes and medals; and boats, birds and a fuller city.
> - There is more content than planned: 38 road types, 47 junction layouts, 24 briefs, 15 requests, 28 problem junctions, 37 events, 20 council rules and 12 storylines.
> - Components are modules in eight crates, not about 74 separate ones, and the specifications are one file for each layer.
> - Undo is not kept in saved cities, and bus lines are outside undo.
> - The speed figures in section 11 are still estimates. Nothing has been measured on the laptop yet.

## 1. Summary

**The Long Way Round is a single-player traffic and roads simulation for one Windows 11 laptop. You play a traffic engineer on one large fictional map, and the city keeps changing around you in ways you cannot stop.** Industry moves across town, districts rise and fall, the mayor introduces rules, events such as a football-match lockdown arrive, and accidents happen. You work around all of it using roads, junctions, signals, lanes, tolls and bus routes. Roads do not wear out and there is no maintenance system.

**What makes it distinctive**

- Every car, bus and person is an individual. Click a car and you see its driver, where they started, where they are going, why, which routes they rejected and what delayed them.
- A large library of about 45 junction templates (many roundabout and interchange variants) and about 30 road types, plus a road designer, with control down to each lane: arrows, solid and dashed lines, merges, and how early drivers choose a turn lane.
- One game mode: 24 story challenges arrive during play, and about 20 problem junctions appear at random in your own network.
- Your own roads shape the city: they pull growth towards them and harm the neighbourhoods they cut through.
- Toll roads and toll gates are a main source of funding.

**How it will be built**

- The whole game is written in Rust by Claude Code agents, as a strict chain of about 74 components, counted from the list in section 2.5 (an estimate, rechecked when the specifications freeze).
- Each component is specified, written, tested and finished once, in dependency order, against frozen interfaces. The game first runs as a whole in the final integration phase, as the owner chose.
- The plan names the risk of that choice (problems between components surfacing late) and the safeguards that reduce it (section 2.4).

**Priorities on the owner’s laptop** (Ryzen 5 4500U, 16 GB single-channel RAM, integrated graphics): feel first, running second, looks third. All speed figures in this document are estimates until the game first runs on the laptop, at the end of the build.

**What the owner must do:** approve the specifications in phase A, provide a GitHub repository, approve the look from pictures, run the final speed and feel tests on the laptop at the end, supply the music folder, and confirm asset licences (section 12).

This document is the clean, final version of a working design that went through 36 passes. It contains only decisions in force; the working document (“Desire Lines: traffic and roads game design”) keeps the history. Treat all of it as a draft for the owner’s review.

## 2. Build plan

**In short:** write every specification first, then build about 74 components one at a time, each finished before the next starts, then connect them in one integration pass. Nothing is added after the scope freeze.

### 2.1 Language and tools

- **Rust throughout**, in one workspace of small libraries. One language for simulation, rendering, tools and interface means fewer boundaries, fewer interface files for agents to read and fewer tokens spent.
- Strong typing lets the compiler enforce the frozen interfaces, so many mismatches fail at build time.
- Graphics through a cross-platform library such as wgpu, with windowing, maths and serialisation through widely used libraries. Exact libraries and versions are fixed in phase A after checking they are maintained; versions have not been verified yet.
- Text-only project, command-line builds and the built-in test runner suit agent work.

### 2.2 Phases

1. **Phase A, freeze (no game code).** Write every specification, the shared interface library (types, identifiers, traits, units, error types), the data schemas, the constants table and the test fixtures. The laptop is not needed: choices that depend on its speed are fixed as cautious defaults (section 11.6). The owner approves. Nothing after this phase changes.
2. **Phase B, components in strict order.** Each component is finished before the next one starts.
3. **Phase C, integration.** A thin application shell connects the finished components in one pass, and the game runs for the first time.
4. **Phase D, tuning.** Only data values, quality settings and bug fixes. No new features. This is where the laptop is first needed, and where real speed is measured for the first time.

### 2.3 Rules for every component

- **Spec first.** A one-page specification (inputs, outputs, rules, numbers, edge cases, test list) exists before the code. The agent reads only that spec and the shared interface library.
- **Write once, finish.** The agent writes the component in full, with tests and short documentation, and stops. No stubs or TODOs are left.
- **Definition of done:** compiles with no warnings; all unit, property and contract tests pass; the performance check meets its budget on the build machine (section 11.6); documentation updated; interface marked frozen.
- **No going back.** A finished component is edited only to fix a bug proven by a failing test, and the fix adds a test.
- **No reading of other implementations.** Components talk through frozen interfaces, so an agent never needs another component’s code.
- **Small files** of a few hundred lines, so a session holds a whole file at once.
- **Fixtures, not dependencies.** Each component is tested with sample data recorded in phase A.
- **Contract tests.** For each interface, a shared test suite checks that any implementation obeys the promised behaviour.
- **No design talk while building.** Questions go to the spec; if the spec is wrong, the owner decides and the spec is amended once.

### 2.4 The risk of building blind, and the safeguards

**Stated plainly:** because nothing runs end to end until phase C, mistakes between components can stay hidden until then and are expensive to find late. This plan reduces that risk but does not remove it. The owner has chosen this approach, so the safeguards stand in for an early running version:

- Interfaces use explicit units, identifiers and ranges, checked by the compiler and by contract tests.
- Every component’s tests use the same fixtures, so two components that agree with the fixtures agree with each other.
- Phase A includes the wiring plan for the integration shell, so phase C is mostly connecting known pieces.
- A written list of every cross-component assumption is kept, and each one has a test.
- A headless scenario runner (no graphics) is run after each layer of the simulation, as a check on that layer only. It is a test tool, not a playable game.
- The traffic-dynamics layer, the riskiest, is built early in phase B and checked hardest.
- Time is reserved for integration, because the first full run is likely to need fixes.
- Nothing is tried on the laptop until the end, so vehicle numbers, map extent and picture quality start low and are adjustable without code changes (section 11.6).

### 2.5 Ordered component list

Numbers keep their working-document labels so that references stay stable; gaps are components that were cut. Order follows dependencies: nothing is built before what it needs. The list holds 80 numbered items. Six proposed folds (C2, C6, C13, C32, C40b and C41, each noted under the component it joins) bring it to about 74, including three assembly steps (C73 to C75). The exact folds are confirmed when the specifications are written. This recount replaces the earlier estimate of about 72, which was too low.

- **0. Interfaces:** C0 shared interface library, data schemas, constants table, fixtures (the configuration loader C2 folds in here).
- **1. Foundations:** C1 geometry and splines; C3 random numbers and determinism rules; C4 spatial index; C5 save format and versioning; C7 string table and units. (C2 and C6 are folded into C0 and C44.)
- **2. World:** C8 road network graph; C9 terrain and parcels; C9a area map and infill generator (local streets, parcels and buildings by area type, rerun when areas change); C10 lane graph with time-based vehicle restrictions; C11 junction primitives and template engine; C11a junction template library (about 45, as data); C11b road cross-section library (about 30, as data); C12 road edit operations with undo and redo, including validation rules and messages (C13 folded in).
- **3. People and demand:** C14 name, vehicle and business catalogues; C15 household and person generator; C16 daily plan generator; C17 demand tables and time-of-day profiles; C18 identity-on-demand and agent records.
- **4. Routing and choice:** C19 cost model; C20 routing (A\* with shared route caching and a fixed time budget); C21 route assignment and rerouting; C22 mode choice (full generalised cost); C23 parking model, including search for parking; C24 pricing, tolls and charging model.
- **5. Traffic dynamics (detailed and meso levels only):** C25 car following; C26 lane changing and lane-plan following; C27 conflict reservation at junctions; C28 priority and roundabout logic; C29 signal controllers and timing (fixed-time and actuated, with a suggest-timings tool); C30 mesoscopic model, including handover from the detailed level (C32 folded in); C33 buses, minibus taxis and stops; C34 freight; C35 pedestrian flows at crossings and bus stops; C36 emergency vehicles.
- **6. Systems:** C37 incidents and crash model, including roadworks effects (C40b folded in); C38 city drift, induced growth and neighbourhood satisfaction; C39 mayoral rules and legislation, including speed limits (C41 folded in) and time-of-day freight windows; C40 weather and calendar; C40a event director, storylines and story-challenge scheduler; C42 budget, costs, toll revenue and funding; C43 stakeholders and reputation; C44 simulation scheduler and job scheduling.
- **7. Game logic:** C45 scoring; C46 challenge format and loader (story challenges and problem junctions); C47 progression and era rules; C48 diagnosis engine; C49 inspector data providers; C50 two bot players for balance tests.
- **8. Rendering:** C51 graphics context; C52 camera; C53 road and junction meshes; C54 markings and road furniture; C55 terrain rendering; C56 procedural buildings (8 facade styles); C57 procedural vehicles (6 parametric bodies); C58 people and nature generators (3 tree types); C59 materials and textures; C60 simple lighting (sun, sky, cached shadows, ambient occlusion) and weather; C61 instancing, culling and level of detail; C62 overlays; C63 post-processing and upscaling.
- **9. Interface and audio:** C64 UI framework; C65 building tools, snapping and previews (lane editor, junction panel, road designer; the largest interface component); C66 inspector panels; C67 menus, settings and presets; C69 sound-effect synthesis and mixing; C69a folder music player; C70 tutorial; C71 adaptive quality controller.
- **10. Assembly:** C72 application shell and main loop; C73 integration pass; C74 performance tuning; C75 content data (story challenges, problem junctions, rules, events, storylines, catalogues), authored against the frozen formats and producible in parallel as data files.

Removed from the original list: C31 (aggregate traffic level) and C68 (photo mode). Cyclists are not simulated.

### 2.6 Minimising tokens and rework

- Phase A is the one expensive planning step, paid once.
- Each agent session loads three things only: the interface library, its own spec and its fixtures.
- Specs are short and numeric, and code follows a small set of module and test templates.
- Tests double as documentation.
- A shared decision log of one line per decision prevents re-debate.
- Builds, tests and benchmarks run from scripts that print short results, not full logs.
- Chat summaries are kept to a few lines per component.

### 2.7 The owner’s responsibilities

Approve the frozen scope (section 4) and the phase A specifications; provide a GitHub repository; approve the look from pictures; run the final speed and feel tests on the laptop at the end; supply the music folder; confirm asset licences.

## 3. The game and its loop

**The player is a traffic engineer, not a mayor.** The scope is movement: roads, junctions, signals, lanes, buses and minibus taxis, freight, parking, tolls and safety. Zoning, utilities, the city economy and citizens’ lives are excluded, although citizens exist as individuals so that traffic has reasons.

### 3.1 One game mode

There is one long game on one map, played over a 20-year term with an annual review. There is no menu of missions, no separate campaign, puzzle or sandbox. Teaching happens through the first story challenges and early problem junctions.

### 3.2 What happens during play

1. **The city changes without you** (section 7): industry and districts drift, the mayor introduces rules, events and storylines arrive, and accidents happen. The player cannot stop any of it and has to work around it. Most changes come with a dated notice, and every change is checked to be solvable.
2. **Story challenges** (24): briefs from the council or other stakeholders, such as a river crossing, a ring road or a port access scheme. They arrive in a fixed story order, each released only when its conditions are met in the live game. About 16 are mandatory with a deadline and about 8 are optional. Missing a deadline costs funding and reputation, never an instant loss.
3. **Problem junctions** (about 20 templates): at random moments a real junction in the player’s own network starts to fail, because of drift, a new rule or an event. The game offers a fix challenge with a budget, a time limit and a before-and-after score, using the normal building tools.
4. **Your roads shape the city** (section 8): new and faster roads pull growth towards them and harm the neighbourhoods they cut through.
5. **Everything is scored** and feeds one reputation and funding record. Funding comes from a floor grant (about 25 percent of baseline, so one bad year cannot end the game) plus toll income.

An event director schedules story challenges, events, rules and problem junctions together, so the player never gets two large demands at once and always has quiet periods. The first hour is protected: gentle demand, a guided first challenge and no surprises.

### 3.3 Time

A simulated year takes about 48 minutes of play at normal speed (one simulated day per month). The 20-year term is therefore long, and play can be saved and resumed at any point. Dates are shown as DD/MM/YYYY and times in 24-hour format.

### 3.4 Difficulty

Three presets and a custom setting for demand growth, budget and incident frequency. Presets also change event frequency, severity and lead time.

## 4. Frozen scope

This is the complete product definition. The owner confirmed it on 21/12/2026. Nothing is added after the build starts.

### 4.1 Platform and presentation

- Single player, Windows 11 (64-bit), built first for the owner’s laptop. No consoles, other systems, multiplayer, accounts or online features.
- Mouse and keyboard only. No controller or touch.
- British English only, with all text in one string table.
- Metric units as used in Zambia (metres, kilometres, km/h, tonnes), 24-hour times, dates as DD/MM/YYYY, money in Zambian kwacha shown as ZMW 1,250,000.00.
- Left-hand traffic.
- Accessibility: colour-blind-safe palettes, scalable text, rebindable keys and a reduced-motion option.
- All names, vehicle models, logos and artwork are original. The game is for private use, so no name clearance is needed.

### 4.2 World

- One large fictional map of varied areas (section 10), one map size, about 6 km across (section 10.2).
- Day and night, and clear, overcast, rain and fog weather. No seasons and no snow.
- No real-map data at run time.

### 4.3 Roads and junctions

- About 30 road cross-sections from local street to motorway, a road designer for custom cross-sections, bridges and tunnels.
- About 45 junction templates plus free-form editing (section 6).
- Lane-level control: arrows, lines, connectors, merges, turn-lane choice distance, signs and gantries, turn bans, priorities, box junctions, speed limits, overtaking rules.
- Signals: fixed-time and actuated, plus a suggest-timings tool. No self-adjusting adaptive control.
- Parallel-road, grid and blueprint-versioning tools.
- Toll roads and toll gates.

### 4.4 Road users

- Cars, vans, lorries, motorbikes, buses, minibus taxis, taxis, emergency vehicles and incident-clearance vehicles.
- Pedestrians as flows at crossings and bus stops only. Cyclists are not simulated.
- Public transport is buses, minibus taxis and taxis only. No trams, trains, aircraft, ships or level crossings.
- Full mode choice and parking search.
- Freight with weight and height limits and time-of-day delivery windows (through the rule mechanism in section 7).

### 4.5 Play

- One game mode (section 3), 24 story challenges, about 20 problem-junction templates.
- Content budgets: about 25 event templates, about 15 mayoral rule templates and 8 storylines.
- External change, induced growth and neighbourhood harm (sections 7 and 8).
- Accidents. Emergency vehicles drive through traffic.
- Three difficulty presets, manual and automatic saves, a full tutorial, four or more map overlays, and a simple construction animation.

### 4.6 Audio and visuals

- Sound effects synthesised or from free-licence sources.
- No built-in music: the game plays audio files from a folder the owner chooses (section 11).
- No replays and no photo mode.
- Visual target: clean stylised realism with simple sun-and-sky lighting, procedural art, 8 building facade styles, 6 vehicle bodies and 3 tree types (section 11).

### 4.7 Not built

Road wear and maintenance; snow; trams, trains and level crossings; cyclists; controller support; modding and scripting; zoning and city growth by the player; utilities; city economy beyond funding and tolls; multiplayer; VR; an in-game map editor; reversible lanes, traffic calming and enforcement tools; photo mode and a junction portfolio; a far-away aggregate traffic level; real-world maps and real brands.

### 4.8 Quality targets and change control

- The performance, memory and install-size targets in section 11 are the acceptance criteria. If a target is missed at the end, the response is to lower quality settings or map size, never to change features.
- All specifications are written and frozen before any code.
- A change request names the spec it alters, its cost and what is removed to pay for it. Only the owner approves changes. Agents may not add features, options or extras.

## 5. Simulation

**In short:** every vehicle is an individual, simulated either in close detail or in a simpler queue-and-flow model, chosen by what the player is looking at or working on. People are generated on demand from a seed, so the city feels full without storing millions of records.

### 5.1 Two levels, no third

- **Detailed level:** car following, lane changing, conflict resolution at junctions, signals, merges and weaving. Used near the camera, on recently edited junctions, on active challenges and around any vehicle being followed.
- **Simplified (meso) level:** every car is still an individual with an owner, route and destination, but it moves along each road by queue and flow rules. It covers the rest of the city.
- Vehicles hand over between the levels as relevance changes. The far-district aggregate level (flow numbers only) was cut, because it added complexity and risky handovers.
- Planning ceiling: about 20,000 simulated vehicles on the owner’s laptop. The game starts with a cautious default cap of 10,000, adjustable in settings. Both figures are estimates until the game runs on the laptop.

### 5.2 Demand, routing and choice

- **Identity on demand:** households, people and daily plans are generated deterministically from a seed and pinned when the player inspects them (section 9).
- **Daily plans** give every trip a cause: school drop-off, work, errand, return. Time-of-day profiles shape the peaks.
- **Routing:** A\* search on the lane graph with a cost model (time, tolls, parking, comfort). Common routes are cached and shared, and searches are spread over several frames within a fixed time budget. A hierarchical version is not built. Drivers reroute when delays pass their patience, and local knowledge sets how well they know alternatives.
- **Mode choice:** full generalised cost (time, money, comfort, reliability) between car, bus, minibus taxi and taxi, so shifts respond to what the player builds, including tolls.
- **Parking:** capacity and price near destinations, with cruising vehicles searching for a space.
- **Induced demand:** better roads add trips (section 8).

### 5.3 Driving behaviour

- **Car following and lane changing** with per-driver traits (patience, risk-taking, local knowledge) that change behaviour, not only labels.
- **Lane plans:** at the start of each trip every vehicle gets a plan for the lane it needs at each upcoming junction and the distance at which it starts to change. Lane markings, arrows and signs are drawn from the same data the simulation reads, so what the player sees is what drivers obey. The inspector shows each driver’s plan.
- **Junction conflicts:** movements reserve space and time in the junction, with priority, give-way, roundabout and signal logic.
- **Signals:** fixed-time and actuated controllers, with a tool that suggests timings from measured flows.
- **Rule-following:** in the first build drivers break no rules except when physically blocked.
- **Buses and minibus taxis:** timetabled buses with stops and loads; minibuses that stop on request and pick up at ranks and along the road, including blocking behaviour.
- **Freight:** delivery trips, lorry routes, weight and height limits, and time-of-day windows.
- **Pedestrians:** flows at crossings and stops that set crossing phases and boarding times. A few simple figures are drawn to match; they are not individually simulated, and there is no pavement network.
- **Emergency vehicles:** real vehicles dispatched from stations, with sirens, other drivers pulling over, and signal pre-emption at junctions.
- **Accidents:** a crash model driven by speed, junction type and exposure; crashes block lanes until cleared by incident vehicles.
- **Weather:** clear, overcast, rain and fog change grip, visibility, speeds and crash risk. Wet-season flooding closes low roads.

### 5.4 Determinism and testing

The simulation is deterministic for a given seed, which makes bugs reproducible and lets bot players test every challenge. Two bot players run the story challenges and random change sets to check they are solvable and that building roads is neither always good nor always bad.

### 5.5 Caveat on numbers

Car-following, lane-changing and crash constants are game-tuning starting values from general traffic-science knowledge. They are not verified engineering figures and must be checked against primary sources before anything is presented as realistic. They live in one constants table so they can be tuned without code changes.

## 6. Junctions, roads and lane control

**In short:** this is the heart of the game for the owner. The player picks from a large library of parametric junction templates and road types, adjusts them, converts them to free-form if wanted, and controls every lane.

### 6.1 Junction library (about 45 templates)

Every template is parametric (arm count, lanes per arm, radii, island sizes, spacing, signal or priority control) and produces real lane-level geometry, markings, signs and signal groups. Left-hand traffic is applied to every template. Names and artwork are generic and original.

- **Priority junctions (8):** T, Y and crossroads with give-way or stop control; staggered crossroads; with and without turn pockets; channelised with islands; with free-flow slip lanes; with pedestrian refuges.
- **Roundabouts (12):** mini; single-lane; two-lane; three-lane; turbo (spiral lanes); signalised; hamburger (a through road across the middle); dog-bone (two linked roundabouts); with bypass slip lanes; elongated oval; ring of mini roundabouts around a central island; grade-separated.
- **Signalised at-grade (9):** three-way, four-way and staggered; with dedicated turn phases; with an all-pedestrian phase; with bus priority; split-phase approach; displaced-turn (continuous-flow); jughandle; median U-turn.
- **Interchanges (14):** conventional, compressed, single-point and divergent diamonds; two kinds of partial cloverleaf; full cloverleaf; cloverleaf with collector-distributor roads; trumpet; directional T; four-level stack; turbine; roundabout interchange (dumbbell); half-diamond.
- **Grade-separated crossings (3):** overpass and underpass without ramps; pedestrian bridge or underpass; bus-only grade crossing.

**How this stays buildable:** templates are not hand-coded. A small set of reusable primitives (arm, island, ring segment, ramp, merge, diverge, weave, signal group, crossing) is built once and tested thoroughly in component C11. Each template is then a short declarative recipe of primitives, held as data (C11a) with its own tests for connected lanes, no conflicting movements and valid markings.

### 6.2 Road library (about 30 cross-sections)

A road type is a data cross-section: an ordered list of lanes (direction, width, allowed vehicles), kerbs, medians, verges, pavements, parking and drainage.

- **Local:** narrow two-way street with and without parking; with raised crossings; one-way; shared street.
- **Collector:** two-lane with bus bays; with a median; one-way two-lane.
- **Arterial:** four-lane and six-lane divided; with kerbside bus lanes; with a central bus lane; boulevard with service roads; one-way three-lane; with climbing lane.
- **Motorway:** four, six and eight lanes with hard shoulder; with collector-distributor lanes; with climbing lane; one-lane and two-lane ramps; slip roads.
- **Rural:** two-lane with shoulders; with passing lanes; truck-route variant.
- **Structures:** bridge and tunnel variants of the main classes.

A road designer lets the player assemble a custom cross-section from lane pieces and save it as a new type. Because road types are data, the library grows without new code (C11b).

### 6.3 Lane-level control

The lane graph stores rules per lane and per connection, and drivers obey them.

- **Lane arrows:** allowed movements per lane. Drivers use only lanes that allow their next turn.
- **Lane lines:** dashed (change allowed), solid or double solid (no change), as no-change zones of any length. Drivers never cross a solid line by choice.
- **Lane connectors:** which incoming lane joins which outgoing lane, set by dragging, with an automatic default and a reset.
- **Vehicle classes and hours:** bus, taxi or lorry only, by time of day, per lane.
- **Merge control:** yield, zipper or ramp-metering signal; start, end and taper length of the merge zone; acceleration-lane length.
- **Lane drops and additions:** where a lane ends or begins and over what length.
- **Turn-lane choice distance:** for each approach, how far before the junction drivers choose their turn lane, set by a draggable marker with a default from approach speed. The spread is wider for lost drivers and tighter for locals.
- **Advance signs and gantries:** raise the share of drivers who pick the right lane early, reducing late weaving.
- **Turn bans, U-turn points, priority and stop lines** per movement.
- **Box junctions** (keep-clear zones) that stop vehicles entering unless their exit is clear.
- **Speed limits and heavy-vehicle limits** per segment, and overtaking rules on rural roads.
- **Parallel-road, grid and blueprint-versioning tools** for laying out and comparing designs.

The lane editor, junction placement panel and road designer are part of the building-tools component (C65), the largest interface component.

## 7. External change, events and story

**In short:** the main driver of play is change the player cannot control. It comes in four layers by speed, produces real trips from real synthetic people, and is always checked to be solvable. Roads do not wear out; accidents stay.

### 7.1 Four layers of change

- **Drift (years):** a factory zone relocates across town; a district becomes fashionable; a hospital or school moves. Often announced years ahead, sometimes only rumoured.
- **Rules (months):** the mayor bans lorries from the centre by day, sets school-zone speed limits, brings in a congestion charge, or makes bus lanes mandatory. Weeks to months of notice, with a start date.
- **Events and storylines (days to weeks):** a football match with a city-centre lockdown, a tourism surge, a festival, a strike, a flood closure. Some come with little or no notice.
- **Incidents (minutes):** crashes, breakdowns and spills, with no notice.

### 7.2 Drift

Each area has attractiveness scores for living, working, shopping and leisure, plus sites that generate and attract trips. Drift changes the scores and moves sites over time.

- **Industry shift:** a site relocates in phases (announced, old site winds down, new site builds up, fully open). Freight and commuter flows move with it, so a quiet road becomes a lorry route and an old route empties.
- **Popularity waves:** a district rises or falls on a curve. Rising districts add shopping and leisure trips, parking demand and weekend peaks; falling ones leave over-built roads.
- **Visible change:** when an area changes density level or type, construction and demolition are shown by a simple construction animation, and a dated notice says what changed and why.
- **Limits:** magnitude, speed, start and uncertainty are data values, seeded per game so each play differs within bands. Drift can never make a brief unsolvable.

### 7.3 Rules and legislation

A synthetic mayor and council (original characters with agendas such as “green streets”, “business first” or “safety”) pass rules. Elections can change the agenda, which changes the stream of rules. Mayors recur as characters across the term.

- A rule has a scope (area, time of day, vehicle class), an announcement date, a start date and a grace period.
- Examples to build (about 15 templates): lorry curfew in the centre; school-zone speed limits; low-emission zone; mandatory bus lanes on named arterials; parking removed on a street; congestion charge; weight limit on a bridge; one-way mandate; pedestrianised street; time-of-day freight delivery windows.
- The player has no veto. The player decides how to meet a rule within the deadline, for example where to place bus lanes or how to re-route lorries. Missing a deadline costs funding and reputation, never an instant failure.
- Rules are enforced through time-based vehicle and lane restrictions in the lane graph, so drivers and routing respond automatically.

### 7.4 Events and storylines

- An **event** has a type, place, time window, expected attendance and phases (build-up, peak, dispersal). It creates trips with purposes (“attending the match”) and can add closures, diversions and temporary rules.
- A **storyline** is a short chain of three to six linked beats whose branches depend on the player’s response, for example a cup-final week: announcement, ticket rush, fan-zone traffic, match-day lockdown, dispersal, aftermath and complaints. Teams, venues and people are fictional.
- About 25 event templates, for example: football match, concert, festival, market day, trade fair, tourism surge, coach arrivals, road race, holiday exodus, school term start, election day, VIP visit, public transport strike, utility works, flood or storm closure, tunnel fire, port or depot surge. About 8 storylines.
- The **event director** is a seeded generator that picks events and storylines to a pacing curve (quiet, building, peak, recovery), limits how many run at once, scales severity to difficulty and city size, and guarantees variety. Most events are forecast; a small share are surprises.

### 7.5 Player tools for working around change

- **Notices inbox:** rule announcements, event listings and drift reports with dates and confidence.
- **Impact preview:** predicted demand change by area and time, with uncertainty, before a change takes effect.
- **Temporary measures:** scheduled signal plans, event modes for junctions, temporary bus lanes, diversion routes and temporary closures, each with a cost and activation time.
- **Post-event review:** what happened, who was delayed and why, with named synthetic travellers, and a score contribution.

### 7.6 Fairness

- Every change must be solvable with the tools available at that point. The bot players test each challenge and random change set and reject sets they cannot handle.
- Most changes have a notice period; surprises are limited and mild.
- No hidden penalties: any score effect traces to a visible cause.
- Difficulty presets change event frequency, severity and lead time.

## 8. Growth, tolls and funding

**In short:** the city moves without you, but your roads also move it. New roads attract growth and can harm the neighbourhoods they cut through. Money comes from a protected floor grant and from toll gates.

### 8.1 Induced growth

- **Accessibility:** the map is grouped into a few dozen to about a hundred zones (a proposal). Zone-to-zone travel times are computed from the live network on a slow cycle (about monthly game time). A zone’s accessibility is its weighted travel time to the centre, industry and other key destinations.
- **Growth pressure:** when accessibility improves, pressure rises, with diminishing returns. Past a threshold, and where there is space, the drift model raises the area’s density level or converts adjacent countryside at the edge.
- **Lag and cap:** effects appear after one to three game years, and a zone changes by at most one level per year.
- **More trips:** growth adds trips, so a road that helps can attract the traffic that fills it.
- **Drift wins ties:** scheduled drift and story challenges take priority; induced growth fills the room they leave.

### 8.2 Neighbourhood harm

- **Severance and noise score:** for each residential or mixed cell, a score from nearby road class, lane count, speed and traffic volume, falling with distance. Crossings (bridges, underpasses, signalised crossings) and lower speeds reduce it.
- **Satisfaction:** each cell combines that score with accessibility and event disruption. Sustained low satisfaction can lower the area’s density level, cause a protest event, reduce reputation and lead the mayor to introduce a rule.
- **Mitigation** is through road design only: route choice, crossings, lower speed classes, tunnels and bypasses. There are no separate noise-barrier or calming tools.
- **Transparency:** notices show both chains, for example “growth around the new bypass because of your road” and “residents unhappy because of the arterial you widened”.
- Zone-level work is small compared with vehicle simulation, so its run-time cost should be low (to be measured).

### 8.3 Tolls

- **Toll gates** are placed on chosen roads, with a price per vehicle class and either booth lanes or free-flow lanes. Booths create queues.
- Route and mode choice respond to price through the full generalised-cost model, so over-pricing diverts traffic onto free roads.
- Toll income is a main source of funding. Too-high tolls can draw a public or mayoral reaction.

### 8.4 Funding and scoring

- **Income:** a floor grant (about 25 percent of baseline, so one bad year cannot end the game), reputation-linked funding and toll revenue.
- **Costs:** construction, signals, buses and toll operation. There is no maintenance cost, because roads do not wear out.
- **Annual review:** each year the council reviews scores from challenges, fixes and events, which feed one reputation and funding record. Currency is ZMW throughout and is never mixed with other currencies.
- Balance parameters (growth threshold, cap, lag, severance weights, toll responses, grant floor) live in the constants table and are tuned with the bot players.

## 9. Inspectors and identity

**In short:** every vehicle and person is an entity with an identity, a history and a reason for being where it is. Click a car and you meet its driver.

### 9.1 The agent model

- **Household:** generated surname, home parcel, income band, size, vehicles owned, parking arrangement.
- **Person:** name, age, role (worker, student, carer, retired, job-seeker), workplace or school, licence, mobility needs, usual mode, patience, risk-taking, local knowledge, value of time, weekday and weekend routine.
- **Vehicle:** class, make-style model from an original fictional catalogue, age, condition, power type, dimensions, performance, colour, owner, driver, load or passengers.
- **Business:** type, parcel, opening hours, delivery needs and fleet.
- **Trip chain:** the ordered activities of the day, each with a purpose, destination, time window and flexibility. Each leg has a mode and a route.

Plans are generated from role and household, so departures have causes: drop a child at school, drive to work, run an errand, return home.

### 9.2 The vehicle inspector (click a car)

The panel shows, in plain language:

- **Who:** driver name, age, role, household and passengers; the vehicle’s model, age, condition and load.
- **Where from, where to, why:** origin and what they were doing there, destination and purpose, the time they need to arrive and how late they are running.
- **The route:** drawn on the map, with the alternatives they rejected, each one’s estimated cost, and why this one won (time, toll, parking, comfort).
- **Right now:** speed, lane, what they are following, the next turn and the lane plan for it, and their state (cruising, queuing, merging, searching for parking, lost, broken down).
- **Delay ledger:** minutes lost by cause (queue at a named junction, signal wait, roadworks, incident, parking search) compared with free-flow time.
- **Today and history:** the rest of their trip chain and the typical journey time on this route, so the player can tell a bad day from the norm.
- **Actions:** follow with the camera, show their full day on the map, show everyone going to the same destination, show who else uses this junction.

### 9.3 Other inspectors

A small set of panels for the things the player edits and diagnoses: junction, road segment, signal, bus stop and route, toll gate, and area (type, density, satisfaction and pending changes). There is no separate person panel, because people are met through their vehicle or their stop.

### 9.4 Identity without cost

People, households and plans are generated on demand from a seed and the parcel they live in, and pinned (stored) only when the player inspects them or a story needs them. This keeps memory low on the single-channel RAM laptop while every vehicle still has a believable owner and reason.

### 9.5 Diagnosis

The diagnosis engine answers “why is traffic failing here?” with named causes (a lane drop, a short merge, a signal phase, a toll queue, a rule), using the same delay ledgers as the inspector. Players value diagnosis as much as building tools, so it is part of the first playable.

## 10. Map and areas

**In short:** one big fictional map, authored once as data and filled in by one generator. Its areas differ so much that play feels different from place to place, and the areas expand, shrink and convert over time.

### 10.1 Area types and density levels

Every part of the map has an area type and a density level from 1 (low) to 3 (high). Type and level decide road style, trips generated, vehicle mix and look.

- **Countryside (level 1 only):** sparse long roads and farm tracks; trade corridor, farm haulage and few cars; fields, scattered trees and farm buildings.
- **Heavy industry (levels 1 to 3):** large blocks, wide spurs and depots; lorries, shift changes and deliveries; sheds, silos, fences and yards.
- **Commercial (levels 1 to 3):** tight grid, signals, ranks and markets; commuters, minibuses, taxis and pedestrians at crossings and stops; shopfronts and mid and high-rise offices.
- **Residential with an informal edge (levels 1 to 3):** loops and cul-de-sacs, with organic informal streets at level 1; commuter flows, school runs and minibuses; houses, low blocks and informal housing.
- **Escarpment and lake edge (levels 1 to 2):** switchbacks, grades, bridges and fog-prone passes; tourist traffic and long-distance lorries; terraced houses, lodges and shoreline.

### 10.2 How the map is built

- **Terrain:** a height map with a lake, a river and an escarpment, produced from a seed plus hand-set features, stored as data. The extent is about 6 km across, a cautious choice because draw distance and memory are limited; it is not measured. The playable boundary is a data value, so outer countryside can be closed off at the end if the laptop needs it.
- **Area map:** a coarse grid (cells of about 100 m, a proposal) holding area type and density level for the whole map, stored as a data file.
- **Skeleton roads:** a hand-authored set of trunk roads, ring road and corridor roads, stored as data. The player builds and changes collectors, arterials, junctions, signals and bus routes.
- **Infill generator** (component C9a): creates local streets, parcels and buildings inside each area by type and level, using a small grammar per type (grid, loops, organic, large blocks). It runs at the start and again whenever an area changes, so it is written once and used twice. The authority builds local streets; the player cannot edit them.
- **Fictional by design.** I searched for an online template and found none that fits. Real map data would need cleaning and hand edits, and it lacks lane layouts and signal timings. A curated real window could be added later as content without changing any component.

### 10.3 Areas that expand, shrink and move

- Drift acts on the area map. A cell can rise or fall a density level or change type. Industry moving across town means one industrial area declines and is converted (for example to commercial or residential) while a new one rises elsewhere.
- Changes spread as fronts from existing areas into neighbouring cells, on a schedule from the game seed or scripted by a story challenge. Countryside can be converted at the edge of an area.
- Every change is announced in the notices inbox with a date, and shown by a simple construction animation.
- The player’s roads also pull growth and harm neighbourhoods (section 8).

### 10.4 Licences for any real-world data

No real-map data is used at run time. If a real window is ever added, OpenStreetMap data carries attribution and share-alike duties if the game is distributed, and elevation data has its own notice rules. These findings come from search results and must be checked against the official licence texts first.

## 11. Visuals, audio and performance

**In short:** the game targets the owner’s laptop with feel first, running second and looks third. All numbers below are targets and estimates, not measurements, until the game first runs on the laptop in phase D.

### 11.1 The machine

- HP Pavilion 15-eh0xxx, Ryzen 5 4500U (6 cores, 6 threads, base 2.38 GHz), integrated Radeon graphics with 496 MB reserved, NVMe drive, Windows 11 Home.
- 16 GB RAM (15.4 GB usable) in a single channel at 3200 MT/s, with one slot free. Theoretical peak bandwidth is about 25.6 GB/s (3,200 million transfers per second x 8 bytes), shared by processor and graphics. This is a calculation, not a measurement, and it is likely the main limit on looks.
- Disk: the owner will clear space and 125 GB is assumed free. This is the owner’s statement and has not been checked.
- Budget for the whole game (processor and graphics together): about 6 to 8 GB of memory. Target install under about 30 to 40 GB; saves in the tens of megabytes, because identity is generated from a seed.
- **Optional Laptop+ tier:** a second matching DDR4 3200 module would roughly double theoretical bandwidth and allow higher resolution and a larger active city. Check the HP service guide for this model first, since opening the laptop may affect the warranty. Build and measure before buying anything.

### 11.2 Priorities and what never gets cut

When the budget is tight, cut in this order: looks first, then running smoothness, never feel. A feature earns its place by feel gained per millisecond. A feature that costs more than 2 ms for a looks-only gain needs a strong reason. Never cut: responsive tools, readable junctions and lane markings, the click-a-car identity, the diagnosis panel, and a full-feeling city.

### 11.3 Frame budget (30 frames per second, 33.3 ms per frame, proposed)

- **Processor (4 worker threads plus a render thread):** simulation tick 11 ms; routing and signal optimisation 3 ms (time-sliced); render submission, culling and animation 6 ms; audio 2 ms; interface, tools and inspector 3 ms; headroom 8.3 ms.
- **Graphics:** geometry and vehicles 10 ms; lighting and shadows (cached) 5 ms; post-processing and upscaling 4 ms; interface and overlays 2 ms; headroom 12.3 ms.
- Headroom is deliberately large because integrated graphics and a 15 W chip slow down when hot.
- **Presets:** Feel-first (default; about 720p upscaled, highest vehicle density), Balanced (about 810p upscaled) and Look-first (about 900p upscaled, lower density and a smaller active area). The adaptive quality controller (C71) lowers resolution before it lowers simulation density.

### 11.4 Look

- **Clean stylised realism**, built from code: procedural buildings (8 facade styles built from parts), 6 parametric vehicle bodies, 3 tree types, generated materials. No hand-made art pipeline.
- **Lighting:** simple sun and sky ambient light, cached shadows and ambient occlusion. Baked lighting was replaced because it would have to be rebuilt every time areas change.
- A **temporal upscaler** lets the laptop render at lower internal resolution. Virtual texturing and merged meshes are not built; instancing, culling and level of detail (C61) do that work.
- Memory-bandwidth savings come first: compressed assets, small render targets, few full-screen effects and cut overdraw.
- Weather: clear, overcast, rain and fog.
- Interface: legible overlays (flow, speed, delay, lane use) and the notices inbox, with colour-blind-safe palettes. A simple construction animation shows changes.

### 11.5 Audio

- **Sound effects** are synthesised or from free-licence sources.
- **Music:** no built-in music. The owner designs a playlist and downloads the files to the laptop. In settings the owner picks a folder, and the game remembers it and rescans on demand. Supported formats are MP3, OGG, FLAC and WAV; unsupported files are skipped. Controls: play, pause, next, previous, shuffle, repeat, a music volume separate from sound effects, and keyboard shortcuts. Tracks stream from disk on their own thread, so the cost should be under 1 ms per frame (to be measured). If the folder is missing or empty the game runs without music. The files stay the owner’s own and are not copied into the game.

### 11.6 Building without the laptop

The laptop is not available until the end of the build, so there are no early tests on it. Choices that depend on its speed are fixed now, on the cautious side. The numbers are proposals, not measurements.

- **Vehicles:** default cap of 10,000, adjustable up to the planning ceiling of 20,000. Trips scale with the cap, so a lower cap means a quieter city, not broken traffic.
- **Map:** about 6 km across, with the playable boundary held as data.
- **Routing:** A\* with shared route caching and a fixed time budget. No hierarchical version.
- **Rendering:** no virtual texturing or merged meshes. The Feel-first preset is the default, and resolution, view distance, shadows and the size of the detailed area can each be lowered in settings.
- **Speed checks during the build:** processor work is timed on the build machine with a wide safety margin, because that machine is not the laptop. Graphics work is checked by counts (objects drawn, triangles, texture memory), not by time.
- **Look approval:** the rendering components produce still pictures as part of their own tests, and the owner approves the look from those. Colours, materials and light levels are data values, so they can change without reopening finished code. Rendering pictures without a graphics card should be possible in software, but this has not been tried.
- **Windows builds:** made automatically from the repository, so that Windows-only build errors show before the laptop is available. The method is chosen in phase A.

## 12. Risks and items to confirm

### 12.1 Main risks

- **Late integration (high).** Nothing runs end to end until phase C by the owner’s choice. Safeguards are in section 2.4. Expect the first full run to need fixes and keep time for them.
- **Traffic dynamics (high).** Car following, lane changing and junction conflicts are the hardest components. They are built early, checked hardest and tested with a headless scenario runner.
- **Laptop performance (high).** Single-channel memory and integrated graphics are the tightest limit. Every speed figure here is an estimate, and none is checked on the laptop until the build is finished, so a shortfall would be found late. The response is cautious defaults, checks on the build machine, the adaptive quality controller and settings that can be lowered (section 11.6). If a target is missed at the end, quality and map size fall, not features.
- **Content volume (medium).** The junction and road libraries are the largest content block. Reusable primitives and data-driven recipes keep each template small, but about 45 junctions with tests is still the biggest authoring job.
- **Balance (medium).** Induced growth, tolls, mode choice and external change interact. Constants live in one table and are tuned with the two bot players.
- **Library and tool versions (low to medium).** The libraries named in section 2.1 have not been checked for current versions or maintenance. This is done in phase A.
- **Traffic constants (medium).** They are tuning values, not verified engineering figures (section 5.5).

### 12.2 Decisions accepted by the owner (21/12/2026), and caveats that remain

1. The component recount: the list in section 2.5 holds 80 items and about 74 after six proposed folds (configuration loader into C0, job scheduling into C44, validation into C12, handover into C30, roadworks into C37, and speed-limit policy into C39). The earlier estimate of about 72 was too low.
2. “Mouse and keyboard only” is how I read the instruction “keyboard only is fine”. Accepted by the owner.
3. No early speed or look test, because the laptop is not available until the end. The cautious defaults in section 11.6 take their place.
4. Accepted: the name “The Long Way Round”. The game is private, so no name clearance is needed.
5. The Windows version shown on the laptop (reported as 26H2) has not been verified.
6. Disk space of 125 GB free is an assumption.
7. Any real-world data licence must be checked against the official text before use (section 10.4).

### 12.3 What agents cannot provide

Feel testing by the owner on the laptop, approval of the look, the GitHub repository, the music files and asset-licence decisions.

### 12.4 Next steps

The owner accepted this document on 21/12/2026. The next step, when the owner decides to proceed, is phase A (section 2.2): the detailed specifications, starting with junction and signal logic, then the shared interface library and the constants table. No specification work has been started. As with any draft, a qualified person should review it before it is relied on.
