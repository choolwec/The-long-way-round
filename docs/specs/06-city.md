# Layers 6-7: city and game logic (C37-C50)
**C37 incidents.** Rate by exposure, speed, junction type, weather. Crash blocks lanes until an incident vehicle clears it.
**C38 drift, growth, harm.** 600 m zones. Monthly accessibility; pressure; at most one level a year; one to three year lag. Severance/noise score and satisfaction per residential zone.
**C39 rules.** 20 templates. Notice date, start date, scope, effect on lane masks, limits or charges; compliance check at the deadline.
**C40/C40a.** Weather state machine; calendar; seeded director with a pacing curve, protected first hour, one large demand at a time.
**C42 money.** Floor grant, reputation-linked grant, tolls, bus running costs, construction. Never below the floor.
**C43/C45 reputation and score.** One record, 0-100, every change has a named cause.
**C46-C47/C75 content.** JSON: 24 briefs, 15 optional requests, 28 problem junctions, 37 events, 20 rules, 12 storylines, 6 short games. Goals are measurable conditions.
**C48 diagnosis.** Ranked named causes per junction and segment from delay ledgers.
**C49 inspectors.** Plain-data view structs; the interface only formats them.
**C50 bots.** "Do nothing" and "simple engineer" bots run years headless for balance.
