# Hexdelve, night of 2026-12-28: morning report

The game page didn't change overnight, so there is nothing to reload and nothing for you to do. As on the last four nights, I spent the night testing the game rather than changing it, and found nothing wrong with it:

- **The tests now catch 24 more kinds of mistake.** I planted about 550 more small, deliberate bugs in the rules, one at a time, to see which ones the tests would miss. Of the misses, 24 changed something a player could see, or let broken party data in. Each one now has a test. The most serious ones:
  - a second press of Start that lands just after the run began could restart the whole run on a new map;
  - a hero could use another class's skill;
  - a hero with no action points left could still Revive, or use a skill that had been made free, as often as they liked;
  - Revive could stop saying who got back up;
  - after a fall, a hero could be carried past a sleeping monster on its last hit point;
  - a shaman could ignore an ally on its last hit point;
  - rare and magic items could lose the affix words in their names, and an item could show "+2 range" when gear only counts +1;
  - the "flank" number could show on the wrong blows.

  These bugs were planted for the test, not found in the game. The game itself behaved correctly every time.

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 1 | 3 new tests from planted-bug round 19: a round is never called for silence before any action has a time (an older party save); aiming a skill that doesn't exist finds nothing; a stun of more than one turn says how many | b1c04c8 | unchanged |
| 2 | 1 new test from round 20: a second Start that lands once the run has begun changes nothing | 656e39b | unchanged |
| 3 | 4 new tests from round 21: Revive says who is back on their feet; a walk that wakes a sleeper from a teammate's hex stops on the free hex before it; a sleeper on its last hit point still bars the fallen from being carried past it; with one free hex for two bodies, only the first gets up | 3820e7f | unchanged |
| 4 | 6 new tests from round 22: no item shows more of a stat than gear counts; rare items are named for both affixes; lifesteal at full health shows no heal; a shaman mends a monster on its last hit point; two cases of broken party data load safely | 7b40b34 | unchanged |
| 5 | 6 new tests from round 23: "flank" shows only on flanking blows; no hero uses another class's skill; no Revive with no action points; three loader limits on party data | 9606e3d | unchanged |
| 6 | 1 new test from round 24: no skill can be used with no action points left, for every class | 84e67b1 | unchanged |
| 7 | 3 new tests from the first 69 bugs of round 25: magic items are named for their affix; a level-up choice on offer counts as a level when a save loads; one more broken-party-data case | b20e8c4 | unchanged |

All seven batches are on main. index.html is byte for byte what it was before the night, and the live page (version 1798088464-352d) still has it.

## Pending on you

- [ ] **Try online play with two real accounts.** Carried over from earlier nights: it has never been tried against the real party database.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 61, 64 to 66, 68 to 82). Until you pick some, a night can only test the game, not change it. This is the fifth night in a row of tests only, with nothing new to propose. About 220 planted bugs are left untried, almost all skill, upgrade and monster numbers, which I leave free on purpose. One more night would finish the sample. After that, the nightly build has little left to do unless you pick something or give it a new job. If you'd rather pause it, say so.

## Decisions made for you

- **No pull request.** Your standing choice ships straight to main.
- **No republish.** Every batch changed only tests, notes and the test tools. The live page already held main's game file, so publishing it again would have changed nothing.
- **Balance numbers stay unpinned.** About 150 of the planted bugs only changed a number: class stats, skill costs and ranges, upgrade numbers, monster stats, item bonuses, chances, room budgets, where runes go. I wrote no tests for those, so you can still tune the game freely.
- **One rule is now held by tests: no skill is free.** Two new tests say that a hero with no action points left can't use any skill. If you ever want a skill that costs 0 action points, they will fail. That would be on purpose: a free skill with no cooldown could be used without limit, so the tests would need rethinking along with the design.
- **I fixed the planted-bug picker.** Past round 18 it could no longer find 80 new bugs and looped for ever. It now stops with a clear message and can be told to look wider (1d97846).
- **Round 25 was cut short at 05:55.** Round 24 finished early, so I started round 25 at 05:04. It ran slower than expected, so I stopped it after 69 of its 80 bugs, to finish by 06:45. A later night reruns it whole.

## What was checked

- **Baseline before any change:** all 9 test suites passed on main 07cf2f9, and the live page was the same version the previous night checked against main.
- **Each batch:**
  - I read every added test. They check the game as it plays now and change no existing test. They read numbers from the game's own tables rather than fixing them.
  - I re-ran the touched suites, `sim.js 12` and the browser smoke test (`ui_smoke.py`) on the real game. All passed with no page errors.
  - I re-planted every one of the 24 bugs myself. Each one made its new test fail, and each test passes on the real game.
- **Full suite on the final tests:** all 9 suites passed in 170 s on an idle machine, including the browser smoke test, the online test and `sim.js`. Afterwards the live page was still version 1798088464-352d.
- **Not checked:** real phones, real Safari, and the real party database.

## The run

- **Time:** 23:09 to 06:04. Batch 0 was the baseline. Batches 1 to 6 were six rounds of 80 planted bugs each, and batch 7 was 69 bugs of a seventh round. 48, 49, 40, 39, 34, 45 and 34 were caught at once (three more hung the tests, which counts as caught). 31, 31, 40, 40, 45, 35 and 35 got through. Of those, 3, 1, 4, 6, 6, 1 and 3 needed a test.
- **Agents:** 6, one per full round. Each sorted the bugs that got through and wrote the tests. I ran the planted bugs, sorted round 25 myself, and checked each agent's work.
- **Usage:** I can't measure it from here. It was a heavy night: six agents, and about 6.5 hours of two-core machine time for the planted-bug runs.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.
- **Tonight:** the 23:09 run starts on its own again.

**To undo:** nothing went live on the page. To drop the new tests, revert the "Tests:" commits listed in the ledger (docs/overnight/2026-12-28-run.md).
