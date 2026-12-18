# Hexdelve, night of 2026-12-17: morning report

All three batches are live on the Hexdelve page, and nothing is left half done. The backlog still had only proposals waiting for your word, so the night went to two bug hunts and to fixing the clear defects they found.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | **A visitor with no hero can no longer start your party's run** or send a finished run back to the party room. A party whose saved data had lists where objects belong could never finish a round; it is now repaired on load. Foe cards say when a foe will die in another foe's blast, instead of "Likely to wait". The party room shows the code you opened, not whatever the party document claims. Focus stays in the bag after Equip, Take off or Drop by keyboard, and a full bag says why Take off is greyed out | bf2ab81 | 1797569447-dd4c |
| 2 | **A click that arrives after the party has gone down a floor or started a new run is refused, and the player is told.** Before, it landed on the new floor without a word: a hero could walk somewhere on floor 2 that was picked on floor 1, or a whole round could pass without the player acting. A level-up choice pressed in two tabs counts once. An area skill stops when the Bone Warden falls. Revive and Mend can't be spent on a body with nowhere to get up. Comparing gear shows the real gain where crit and lifesteal hit their caps. A tap on a phone no longer leaves a walk path on the map | 2a9c7ef | 1797572125-b0ca |
| 3 | The same protection for a late End turn that would land in the next fight on the same floor. This needed a fight counter in the save, so the save version is now 4 and older saves load with the count at 0. A level-up choice that your gear has made pointless says so. A shrine names only the heroes it really lifts | ecd4b58 | 1797573567-960a |

## Pending on you

- [ ] **Try online play with two accounts.** It still hasn't been done with the real party database. Tonight's changes refuse late clicks, so check that ordinary play gets no "The party has moved on" messages: two players, a few fights and one descent.
- [ ] **Reload any Hexdelve tab left open.** Until it is reloaded, an old tab still lets a visitor start a run, and its late clicks aren't caught.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 50). New tonight: 37 to 50. I would look at 38 to 40 first: they are cases where the game's text and what it does disagree. The nightly run has no listed work until you choose or add something.

## Decisions made for you

- **Late clicks are refused.** Pages from before tonight send no floor or fight with their clicks, so their clicks are taken as before.
- **A save field was added**: the fight counter, save version 4. Old saves and old tabs keep working, and the saves of the version live before it are kept as a test. A fight started by an old tab isn't counted, so a late End turn in that fight still gets through, as it always did.
- **A level-up choice isn't tied to the floor.** It is checked against the choices that were on screen, so a choice left open over a descent still works.
- **Revive and Mend are refused** on a body with no free hex to get up on. On real maps that never happens. Before, the AP was spent and the log said the hero was back.
- **A pointless level-up choice is marked, not removed.** All three could be pointless, and you must still be able to choose.
- **The elite announcement still repeats** when its group wakes again. Stopping it needs a new saved field (proposal 50).
- **I stopped at 01:00** with time left, to keep some of your usage in reserve, which can't be measured from here. The second bug hunt found much less than the first, and nothing that wasn't a product choice was left.

## What was checked

- Two bug hunts, three hunters each, covering the rules, the page and online play. They reproduced 18 different defects, none of them severe. All are fixed, except the repeated elite announcement, which needs a new field (above).
- Nine whole runs were played through the page by mouse and by touch, with 1 to 6 heroes, reloads included. Two online players also went from the party room to victory. One page from before tonight played a whole run with a new one, both ways round. None of this showed a page error or a stuck game.
- Each batch had a separate reviewer and a fix round. Nothing was must-fix; four smaller points are fixed.
- All nine test suites passed before each publish. After each publish the live page was read back. It held the whole of main's index.html and that batch's new code. A copy of the final live page also started a solo run in a browser without errors.

**Not checked:** the real party database, real phones, Safari or Firefox, and a real screen reader.

## The run

Three batches, 23:09 to 01:00, with one reviewer each. Usage could not be measured, so the run was paced by feel. No money spent, no sign-ins, nothing written to the party database by me, sharing not touched. Every publish kept the page's existing permissions.

**To undo:** ask for a batch to be reverted by its commit. The page also keeps its older versions.
