# Tester 6: Money, medals and the twenty years

- WRONG: Redo (Ctrl+Y) ignores the budget: goes to -1.5M. two.lwr: build roads 2.76M+0.92M, undo both, start Traffic control centre 6M, redo twice -> -ZMW 1,519,413.07. city/src/edit.rs redo/turn_back has no can_pay.
Tue Dec 22 16:57:37 UTC 2026
- WRONG: "Built by you" and medals Road builder/Paving the way count undone roads: build 600 m + Ctrl+Z x30 => 6.6 -> 25.4 km with nothing standing, no money spent. edit.rs build() adds built_km, undo never subtracts.
- CONFUSING: short games run one month longer than stated: "18 months" on the start card, "19 months left" in play at 01/01/2027; ends on month 13/19/25. ways.rs months_left has "+ 1.0".
- POLISH: Relaxed short game starts with ZMW 83,999,998.57 (60M x 1.4 as f32); round it. Standard difficulty shows Traffic "78 %".
- covered 17:05: debt, undo, tolls 200, budget sums (one page adds up), gridlock/bridge/shoestring runs
- WRONG/unfair: short-game medals ignore difficulty. Relaxed + doing nothing (seed 5): Gridlock SILVER (1.72, seen in play from WAY=gridlock term 1.0 nothing 0 5), at month 12 Bridge 1.41 (silver), Peace&quiet 86% (silver, gold 88). ways.rs new_way multiplies demand, goals fixed.
- CONFUSING: end of short game/term is one toast; city runs on at 4x; no end screen, no Play again. card still shows live number + live medal beside "Finished" (1.75 vs 1.72; buses 271 vs 350)
- WRONG: overdrawn notice says "Running costs are higher than income" though income exceeds costs (debt from redo)
- covered 17:17: all 6 short games nothing+engineer standard, nothing relaxed; faults [] in all
- WRONG: storyline "The election" (month 102-107) says Election day, "The new council thanks its engineers" / "elected on anger", but no mayor changes; real election comes at month 118 (log/term20_nothing.txt). storylines.json election vs director.rs elect() until=58+60n
- CONFUSING: Briefs>Finished shows "Missed ... 59 s to 10 s" / "18 s to 6 s" when goal met but no work done; not explained
- CONFUSING: budget footer "A floor is paid whatever happens; in full from 50 points" is false: floor falls to 62,500 (10%) when unspent >6 years' grant; funding goes on rising to 150% at 100 points
- fairness: "ignored" briefs keep whole advance; do-nothing term 20 -> 196M at month 133
- covered 17:28: ends of Gridlock/Bridge/Knots watched in play; long.lwr +3 years, 8y nothing: faults []
- WRONG, spoils: END OF TERM NEVER ANNOUNCED. e20.lwr (/tmp/t/6/e20.lwr, 01/12/2046) at 4x into 01/01/2047: toasts = Growth in Westbank; Residents protest; Letter. "Your term is complete" + annual review are not shown. app.rs new_notices(): new.iter().rev().take(3) shows the OLDEST three; review & term come last each month. 
- covered 17:34: 20-year engineer term to its end in play, save/reopen, budget sums on 5 pages, pace 6000 vehicles. No crash, faults [] everywhere. Start 16:55, end 17:35
