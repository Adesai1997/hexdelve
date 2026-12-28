# Hexdelve, night of 2026-12-27: morning report

The game page didn't change overnight, so there is nothing to reload and nothing for you to do. As on the last three nights, I spent the night testing the game rather than changing it, and found nothing wrong with it:

- **The tests now catch 30 more kinds of mistake.** I planted 480 more small, deliberate bugs in the rules, one at a time, to see which ones the tests would miss. Of the misses, 30 changed something a player could see or would let broken party data in. Each one now has a test (28 new tests). The most serious ones:
  - after a fight, living heroes could go unhealed while fallen ones healed;
  - a walk in a fight could cost no movement, so a hero could walk without limit;
  - archers and other ranged monsters could stop behind a wall, where they can't shoot;
  - a monster that could reach a hex to attack from could stop one hex short;
  - Shadowstep onto a chest or a shrine could leave it untouched;
  - a hero lifted in the middle of a round could still walk or use a skill that round;
  - a stunned monster's card could show a danger area, though it loses its turn;
  - level-up texts could show code instead of words, or drop the "+" from a bonus.

  These bugs were planted for the test, not found in the game. The game itself behaved correctly every time.

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 1 | 6 new tests from planted-bug round 13: a fight's end heals the living, never past full; a hero lifted after lying down through a monster turn waits for the next round; the End turn question judges every row of the map alike; a full bag counts only the stats an item has; a stat of exactly 0 loads; party data that isn't an object loads as nothing | bddaeea | unchanged |
| 2 | 7 new tests from round 14: a step in a fight costs movement; Shadowstep onto a chest opens it and onto a shrine touches it; the End turn question counts a monster on its last hit point; a monster's card says it waits when the run is lost before its turn; a monster that can reach a hex to strike from goes there and strikes; a fallen hero in party data can't change gear; a resting Bone Warden that poison kills ends the run with no monster acting after | 674bbdf | unchanged |
| 3 | 4 new tests from round 15: a ranged monster goes to a hex it can really shoot from, never one behind a wall; a sleeping monster killed by a blast dies once and its card says so; a hero down when a fight starts and lifted in round one gets no skill that round; a broken count of level-ups owed loads as none | 2e455d0 | unchanged |
| 4 | 6 new tests from round 16: a stunned monster's card shows no danger area; the Warden calls a servant onto the hex of a monster that died that round; the full log drops its oldest line; skill upgrade texts name and sign each number they change; another class's or an unknown upgrade in party data loads as absent; a hit on a monster armoured past any blow still takes at least 1 | 9e2103d | unchanged |
| 5 | 3 new tests from round 17: a held monster that poison kills on its last hit point doesn't block the card of the one behind it; a fireball that kills an exploding monster on its last hit point shows the blast on its neighbour's card; party data with more heroes than a party room takes is refused | eddbe93 | unchanged |
| 6 | 2 new tests from round 18: a skill that reaches one hex says "an adjacent foe", and one that reaches further says how far; a chest record with missing or broken finds is dropped on load | cd9255b | unchanged |

All six batches are on main (36ebb19). index.html is byte for byte what it was before the night, and the live page (version 1798088464-352d) still has it.

## Pending on you

- [ ] **Try online play with two real accounts.** Carried over from earlier nights: it has never been tried against the real party database.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 61, 64 to 66, 68 to 82). Until you pick some, a night can only test the game, not change it. This is the fourth night in a row of tests only. Nothing new was added tonight. About 700 planted bugs are still untried, and later rounds hit mostly balance numbers, so the yield per night is falling. If you'd rather the nightly build paused until you pick something, say so.

## Decisions made for you

- **No pull request.** Your standing choice ships straight to main.
- **No republish.** Every batch changed only tests. The live page already held main's game file, so publishing it again would have changed nothing.
- **Balance numbers stay unpinned.** 73 of the planted bugs only changed a number: class stats, skill and upgrade numbers, monster stats, item bonuses, chances, room budgets, how far monsters detour. I wrote no tests for those, so you can still tune the game freely.
  - One of them is a design choice you may want to know about: the Bone Warden's room gets a smaller monster budget than the other rooms on the last floor. Moving that cut onto the other rooms went unnoticed by every test. No text promises it, so I left it free.
  - I loosened one test a helper wrote, so it doesn't fix how many servants the Warden calls.
  - A hit always takes at least 1 health. A test now holds that, but not whether the minimum is 1 or 2.
- **One text is now held to its rule.** A skill that reaches one hex says "an adjacent foe"; one that reaches further says "within" and the real distance. An older test accepted either wording.
- **I stopped after round 18 at 06:05.** I started round 18 at 04:37 so that it and its checks would end before 06:45. It was slow: 33 bugs got through, 22 of them balance numbers.

## What was checked

- **Baseline before any change:** all 9 test suites passed on main 050e09b, and the live page was the same version that the previous night checked against main.
- **Each batch:**
  - I read every added test. They check the game as it plays now and change no existing test. Where a test leaned on a balance number, I loosened it.
  - I re-ran the touched suites, `sim.js 12` and the browser smoke test (`ui_smoke.py`) on the real game. All passed with no page errors.
  - I re-planted 25 of the 30 bugs myself, every batch included. Each one made its new test fail.
- **Full suite on the final tests (36ebb19):** all 9 suites passed in 214 s on an idle machine, including the browser smoke test, the online test and `sim.js`. Afterwards the live page was still version 1798088464-352d.
- **Not checked:** real phones, real Safari, and the real party database.

## The run

- **Time:** 23:09 to 06:15. Batch 0 was the baseline. Batches 1 to 6 were six rounds of 80 planted bugs each. 63, 57, 61, 53, 56 and 47 were caught at once (one more hung the tests, which counts as caught). 16, 23, 19, 26, 24 and 33 got through. Of those, 6, 7, 4, 7, 3 and 3 were real gaps, and each one now has a test.
- **Agents:** 6, one per round. Each sorted the bugs that got through and wrote the tests. I ran the planted bugs myself and checked each agent's work.
- **Usage:** I can't measure it from here. It was a heavy night: six agents, and about 6.5 hours of two-core machine time for the planted-bug runs.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.
- **Tonight:** the 23:09 run starts on its own again. Until you pick from the proposals, it can only test the game.

**To undo:** nothing went live on the page. To drop the new tests, revert bddaeea, 674bbdf, 2e455d0, 9e2103d, eddbe93 or cd9255b.
