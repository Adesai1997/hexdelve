# Hexdelve, night of 2026-12-26: morning report

The game page didn't change overnight, so there is nothing to reload and nothing for you to do. As on the last two nights, I spent the night testing the game rather than changing it, and found nothing wrong with it:

- **The tests now catch 29 more kinds of mistake.** I planted 400 more small, deliberate bugs in the rules, one at a time, to see which ones the tests would miss. Of the misses, 29 changed something a player could see. Each one now has a test (26 new tests). The most serious ones:
  - a party could go down the stairs in the middle of a fight;
  - going down the stairs could heal a hero past full health (a knight at 59 of 42);
  - a player who had ended their turn could still use skills, or end their turn a second time;
  - a ranged skill could hit a monster two hexes away through a wall;
  - heroes could walk through monsters, or onto floor nobody had seen yet;
  - lifesteal from a killing blow could lift a hero whom that monster's explosion had just knocked down;
  - the Bone Warden's card could say "attack H0 for 1H1 for 1 damage", dropping the "and".

  These bugs were planted for the test, not found in the game. The game itself behaved correctly every time.

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 1 | 7 new tests from planted-bug round 8: a second End turn is refused; no stairs in a fight; a move onto your own hex is refused; no path through monsters or unseen floor; the path the map draws always leads back to the hero; a fresh party room counts as "no run yet"; a strong monster takes a short way round a rune | 0d0adc3 | unchanged |
| 2 | 9 new tests from round 9: no ranged skill through walls; the stairs refuse another player's hero instead of crashing; going down never heals past full; a monster on 1 health still gets its turn; the Warden's summoning line only when servants really come; no monster turn once poison has felled the last hero; legendary items have their own names; a full bag throws out the oldest of equally weak items; broken effects in a save are dropped | 480fef2 | unchanged |
| 3 | 5 new tests from round 10: no skills after ending your turn; Prayer counts as worth using for an ally at the very edge of its area; a hero knocked down and lifted in the same round can't walk again that round; the bag fills right up before anything is thrown out; items with impossible stats are dropped from a save | a492a5d | unchanged |
| 4 | 1 new test from round 11: a hero knocked down by an exploding monster stays down, whatever lifesteal they wear | f5d92ce | unchanged |
| 5 | 4 new tests from round 12: the End turn question notices a hero with just enough action points for one more skill; Hold the line counts as useful exactly as far as its description says; the Warden's card names both heroes it would hit; loot of an unknown kind or off the map is refused from a save | 901454a | unchanged |

All five batches are on main. index.html is byte for byte what it was before the night, and the live page (version 1798088464-352d) still has it.

## Pending on you

- [ ] **Try online play with two real accounts.** Carried over from earlier nights: it has never been tried against the real party database.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 61, 64 to 66, 68 to 82). Until you pick some, a night can only test the game, not change it. Nothing new was added tonight.

## Decisions made for you

- **No pull request.** Your standing choice ships straight to main.
- **No republish.** Every batch changed only tests. The live page already held main's game file, so publishing it again would have changed nothing.
- **Balance numbers stay unpinned.** 23 of the planted bugs only changed a number: class stats, skill damage, chances, the Warden's summoning rhythm, how tightly runes cluster. I wrote no tests for those, so you can still tune the game freely. I dropped one test a helper wrote, because it would have fixed how close together runes lie, and I rewrote another so that it doesn't fix which rounds the Warden summons on.
- **One tie-break is now fixed.** When the bag is full and several items are equally weak, the oldest of them is thrown out, never the new find. Every player's browser has to agree on that, so a test now holds it in place.
- **Hold the line's reach is tied to its description.** The End turn question asks about Hold exactly as far as its text says. You can still change the reach; the test only asks that the text and the rule change together.
- **A small helper tool was added** (`tools/stress/mutate/pick.js`). It works out the next batch of planted bugs, so a later night can carry on with one command. The game doesn't use it.
- **I stopped at 03:45 with time left.** The rounds found 8, 10, 5, 1 and 5 gaps, and almost every bug the tests still miss is now a balance number or makes no difference. About 1,180 possible bugs have still never been tried.

## What was checked

- **Baseline before any change:** all 9 test suites passed on main e423172, and the live page was the same version that the previous night checked against main.
- **Each batch:**
  - I read every added test. They check the game as it plays now and change no existing test. Where a test leaned on a balance number, I loosened or dropped it.
  - I re-ran the touched suites, `sim.js 12` and the browser smoke test (`ui_smoke.py`) on the real game. All passed with no page errors.
  - I re-planted 21 of the 29 bugs myself, at least one per round and every one in the last round. Each one made its new test fail at that test.
- **Full suite on the final tests (901454a):** all 9 suites passed in 163 s, including the browser smoke test, the online test and `sim.js`. Afterwards the live page was still version 1798088464-352d.
- **Not checked:** real phones, real Safari, and the real party database.

## The run

- **Time:** 23:09 to 03:45. Batch 0 was the baseline. Batches 1 to 5 were five rounds of 80 planted bugs each. 55, 59, 60, 63 and 57 were caught at once, and one more hung the tests, which counts as caught. 25, 21, 20, 16 and 23 got through. Of those, 8, 10, 5, 1 and 5 were real gaps, and each one now has a test.
- **Agents:** 5, one per round. Each sorted the bugs that got through and wrote the tests. I ran the planted bugs myself and checked each agent's work.
- **Usage:** I can't measure it from here. It was a heavy night: five agents, and about 4 hours of two-core machine time for the planted-bug runs.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.
- **Tonight:** the 23:09 run starts on its own again. Until you pick from the proposals, it can only test the game, and its returns are now small.

**To undo:** nothing went live on the page. To drop the new tests, revert 0d0adc3, 480fef2, a492a5d, f5d92ce or 901454a.
