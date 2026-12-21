# Layers 3-5: people, routing, traffic (C14-C36)
**C14-C18 people.** `person(home, slot, seed)` is a pure function: name, age, role, household, traits, vehicle, day plan. Nothing is stored unless pinned. Day plan is an ordered list of (purpose, place, depart time).
**C17 demand.** At each day start a sample of residents is drawn; their legs are queued by departure time. Freight, through traffic and events add legs. The sample size follows the vehicle cap and difficulty.
**C19-C21 routing.** A* over directed segments with turn costs from the lane graph. Cost = value-of-time x smoothed travel time + tolls + comfort. Cache by (from, to, class, epoch). Time-budgeted queue. Reroute when delay passes patience.
**C22 mode choice.** Logit over car, bus, minibus, taxi using generalised cost.
**C23 parking.** Spaces per street and building; full means cruising to nearby streets.
**C24 tolls.** Price per class at a gate on a segment; booth lanes stop vehicles for a service time, free-flow lanes do not.
**C25 following.** IDM with per-driver headway and desired speed. Never overlaps, never goes backwards.
**C26 lanes.** Lane plan from connectors to the next link. Mandatory changes start at the choice distance (signs raise the early share, local knowledge narrows it); optional changes for speed. Solid lines are never crossed by choice.
**C27-C28 conflicts.** A vehicle enters a connector only if permitted by signal, conflict-free against vehicles inside, and with a safe gap to higher-priority approaching vehicles; box junctions also need exit room. Deadlock release after a set time.
**C29 signals.** Stages of connector groups with green, amber, all-red. Fixed or actuated (min/max green, gap-out). Webster-style suggestion from measured flows.
**C30 simplified level.** Speed = min(limit, gap / headway); same junction rules; no lane changes inside a segment. Vehicles pick the correct lane on entry.
**C33 buses.** Routes over stops, timetabled headway, loads and boarding time. Minibuses stop on request in the lane.
**C34 freight, C35 pedestrians, C36 emergencies** as design section 5.3.
**Property tests.** No overlaps, no red-light entry, vehicle count conserved, same seed gives the same state hash, saturation flow per lane 1,500-2,200 veh/h, roundabout and priority junctions never lock up under moderate demand.
