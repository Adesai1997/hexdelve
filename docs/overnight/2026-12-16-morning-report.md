# Hexdelve, night of 2026-12-16: morning report

Two batches are live on the Hexdelve page, and nothing is left half done. Everything left in the backlog was waiting for your word, so I looked for defects instead and fixed the clear ones.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | Foe cards now match what the foe really does. Before, about one in ten was wrong when several foes were awake. A double tap no longer undoes Equip or removes two heroes. Turning a phone keeps your hero in view. Leaving a party no longer leaves a hero behind when the connection drops | c285fc0 | 1797486175-5e19 |
| 2 | **One quick player can no longer lock the others out of an online run.** In tests, a partner of someone clicking every second saved nothing for a whole minute; now both get about the same number of turns. A button pressed just as someone else moves now counts. A double tap on a killing blow no longer walks your hero forward. Screen readers hear how much health is left | 1f22e80 | 1797496258-ce13 |

## Pending on you

- [ ] **Try online play with two accounts.** This still hasn't been done with the real party database, and it matters more now that turn sharing has changed. Have both players click quickly for a minute and see whether both get their turns. The other steps are in the report of 2026-12-14.
- [ ] **Reload any Hexdelve tab left open.** An old tab next to a new one makes more clicks fail on slow connections.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 36). I would take 30 first: Prayer, Frost nova and Mend cost a turn even when they can do nothing. The nightly run has no listed work until you choose or add something.

## Decisions made for you

- **Turn sharing.** The first version had the page write a new kind of document to the live party database. You haven't approved that, so it isn't live. It is saved on branch `goodnight/2026-12-16-turn-notes` (proposal 29).
- **A short wait for quick players.** While others could act, every third or fourth quick click waits up to about 1.7 seconds. Nobody waits for players who have ended their turn or whose heroes have fallen. If a partner has been quiet for two minutes, the wait comes only at every eighth click.
- **A fallen hero** loses guard and taunt, and gets up without them.
- **Read-only viewers** now get "Back to start" on the end screen. Their old button did nothing.

## What was checked

- Each batch had a separate reviewer and a fix round. The reviewers found 11 small defects, and all are fixed.
- All nine test suites passed before each publish. One online timing check failed once in an earlier full run of batch 2. A handover now takes about 0.2 seconds longer on purpose, so I raised that check's limit from 2 to 2.5 seconds.
- After each publish the live page was read back and held the whole of main's index.html. A copy of the final live page also started a solo run without errors.
- Saved games keep their format.

**Not checked:** the real party database, real phones, Safari or Firefox, and a real screen reader. Three quick players on a very slow connection (over a second per call) still lose many clicks, as before (27).

## The run

Two batches, 23:09 to 03:35. I stopped early to keep some of your usage in reserve, which can't be measured from here. No money spent, no sign-ins, nothing written to the party database by me, sharing not touched.

**To undo:** ask for a batch to be reverted by its commit. The page also keeps its older versions.
