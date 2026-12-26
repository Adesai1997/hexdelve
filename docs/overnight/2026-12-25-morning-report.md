# Hexdelve, night of 2026-12-25: morning report

The game page didn't change overnight, so there is nothing to reload and nothing for you to do. I spent the night testing the game rather than changing it, and found nothing wrong with it:

- **The tests now catch 27 more kinds of mistake.** I planted 320 more small, deliberate bugs in the rules, one at a time, to see which ones the tests would miss. Of the misses, 27 changed something a player could see. Each one now has a test (25 new tests). The most serious ones:
  - a player could move another player's hero, or the game would crash on the attempt;
  - after the Warden fell, End turn would have given the remaining monsters another turn;
  - random loot could never be legendary;
  - a hero revived in the same round they fell could act at once;
  - heroes could join in the middle of a run, or a seventh could join the party room.

  These bugs were planted for the test, not found in the game. The game itself behaved correctly every time.

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 1 | 7 new tests from planted-bug round 4: a hero revived in the round they fell waits for the next round; Backstab's flank needs a hero right next to the foe; after the Warden falls the foes get no turn; the stairs are one hex; a foe that can get no closer stays put and says so; heroes join in the party room only, six at most; level-up texts are capitalised once | b99f0ac | unchanged |
| 2 | 9 new tests from round 5: the lone-hero AP line; a 1 HP foe still blocks a revive; End turn is refused outside a fight; three about how foes walk; a shaman never mends a foe that died this round; poison doesn't finish off a resting foe on 1 HP; loot level follows the floor or the best hero's level | 7d3be67 | unchanged |
| 3 | 5 new tests from round 6: waking other foes doesn't announce the vault; a player moves only their own heroes; a slow foe far away walks its full pace; an elite has more health than a normal foe of its kind; a broken chest record in a save is dropped | ce5370a | unchanged |
| 4 | 4 new tests from round 7: a player who has ended their turn can't move again that round, while the others still can; the last hero falling on a rune ends the run with no enemy turn; when two heroes are equally close and equally hurt, a foe picks the first of the party; random loot comes in every rarity | 0a0b483 | unchanged |

All four batches are on main. index.html is byte for byte what it was before the night, and the live page (version 1798088464-352d) still has it.

## Pending on you

- [ ] **Try online play with two real accounts.** Carried over from earlier nights: it has never been tried against the real party database.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 61, 64 to 66, 68 to 82). Until you pick some, a night can only test the game, not change it. Two new ones tonight, for information only; both are about hand-edited saves, which normal play never produces:
  - 81: loading doesn't check that a worn weapon suits the hero's class, and it accepts monsters with 0 health.
  - 82: the rules would let a fallen hero lying on the stairs take the party down. This changes nothing for players.

## Decisions made for you

- **No pull request.** Your standing choice ships straight to main.
- **No republish.** Every batch changed only tests. The live page already held main's game file, so publishing it again would have changed nothing.
- **Balance numbers stay unpinned.** 14 of the planted bugs only changed a number: damage, a stat, how many runes there are, how far a skill reaches. I wrote no tests for those, so you can still tune the game freely.
- **One test fixes a tie-break.** When two heroes are equally close and equally hurt, a foe goes for the first hero in the party. The order itself doesn't matter, but every player's browser has to agree on it, so a test now holds it in place. If you ever want a different order, change the test along with the rule.
- **I stopped at 03:20 with time left.** Each round found fewer gaps than the one before (8, 9, 5, 5). About 1,580 possible bugs have still never been tried, and later nights can carry on with the same tool.

## What was checked

- **Baseline before any change:** all 9 test suites passed on main 11b17f9, and the live page matched main.
- **Each batch:**
  - I read every added test. They check the game as it plays now, pin no balance numbers, and change no existing test. In round 7 I loosened one test myself, so that it doesn't depend on how much damage a rune does.
  - I re-ran the touched suites and `sim.js 12` on the real game. All passed.
  - I re-planted 17 of the 27 bugs myself, at least four per round. Each one made its new test fail at that test.
- **Full suite on the final tests (0a0b483):** all 9 suites passed in 194 s, including the browser smoke test, the online test and `sim.js`. Afterwards the live page was still version 1798088464-352d.
- **Not checked:** real phones, real Safari, and the real party database.

## The run

- **Time:** 23:09 to 03:20. Batch 0 was the baseline. Batches 1 to 4 were four rounds of 80 planted bugs each. 56, 57, 63 and 56 were caught at once; 23, 23, 17 and 24 got through. Of those, 8, 9, 5 and 5 were real gaps, and each one now has a test.
- **Agents:** 4, one per round, to sort the missed bugs and write the tests. I ran the planted bugs myself and checked each agent's work.
- **Usage:** I can't measure it from here. A heavy night: four agents, and about 3 hours of two-core machine time for the planted-bug runs.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.
- **Tonight:** the 23:09 run starts on its own again. Until you pick from the proposals, it can only test the game.

**To undo:** nothing went live on the page. To drop the new tests, revert b99f0ac, 7d3be67, ce5370a or 0a0b483.
