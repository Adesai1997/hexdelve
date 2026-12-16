# Hexdelve, night of 2026-12-15: morning report

Four batches are live on the Hexdelve page, and nothing is left half done. All the quality items in the backlog are finished; what remains there needs your word.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | Running from a fight no longer restarts it: the party carries fallen heroes out of sight of the sleeping foes. Saved games have a new version number and are tested with 56 real saves from every version shipped so far | d91ab62 | 1797400504-3a4b |
| 2 | The bottom edge of the map no longer darkens. The tests take about 80 seconds instead of more than four minutes | b971a1c | same |
| 3 | On phones the map follows your hero; floors 2 and 3 used to open on a black map. Reloading goes on with your solo run. The map no longer flickers at some window sizes. Screens open at the top. Broken data from another player can't stop your page or overwrite your solo run | 0e3482f | 1797403500-7af8 |
| 4 | Two tabs on one solo run no longer overwrite each other. Online play recovers better after a lost connection or a sleeping phone | 812fdd7 | 1797407100-2d02 |

Batches 3 and 4 were not in the backlog. They fix defects found by two bug hunts after the backlog ran out.

## Pending on you

- [ ] **Try online play with two accounts.** Still not done with the real party database. The steps are in the report of 2026-12-14. One more step is worth adding: lock a phone for a minute during a fight, then move.
- [ ] **Look at the game on your own phone**, upright and sideways. The map now moves by itself, and I could only test that in a simulated phone.
- [ ] **Say whether solo feels too generous** (backlog 15) and whether screen readers on phones matter to you (16).
- [ ] **Pick from proposals 20 to 27 in BACKLOG.md.** The three I would take first: a way to give up a solo run (20), removing the heroes of players who left the lobby (21), and getting back into a party without its code (22). The nightly run has no other work until you choose or add something.
- [ ] **Reload any Hexdelve tab left open from yesterday.**

## Decisions made for you

- **Fallen heroes.** They are carried along whenever they would get up in sight of sleeping foes, also after a fight you won. Fleeing still heals everyone by 30%, as before.
- **The fight that never ended** was the test bot's fault: it kept hitting the Bone Warden's servants. No rule was changed.
- **Two tabs.** The tab that is behind shows the newer run, and your click there is not used. A run you start on purpose still replaces the old one.
- **Hints under the map** no longer name keys, as they are shown on phones too. The Keys list still has them.
- **Texts.** Prayer now says that it lifts the fallen, Mend that it can heal the caster, and Doom mark that it does not add to poison. The skills themselves are unchanged.

## What was checked

- Each batch had a separate reviewer and a fix round, and every suite passed before it went live. All defects the reviewers found were fixed.
- After each publish the live page was read back and contained the whole of main's index.html.
- A reviewer loaded about 177,000 game states made with the rules of the shipped versions. None was refused, and nothing a player would notice was changed.
- The online code was compared with the platform's current definitions, and three players were simulated on slow connections. No action was lost or counted twice.

**Not checked:** the real party database, real phones, Safari or Firefox, and a real screen reader.

## The run

Four batches, 23:09 to 02:45. It ended because the remaining work needs your choice, not because of a limit. Batches 1 and 2 were published together. Usage could not be measured from here. No money spent, no sign-ins, nothing written to the party database, sharing not touched.

**To undo:** ask for a batch to be reverted by its commit. The page also keeps its older versions, listed above.
