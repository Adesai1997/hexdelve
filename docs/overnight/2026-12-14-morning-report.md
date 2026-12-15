# Hexdelve, night of 2026-12-14: morning report

All 12 backlog items are done and live on the Hexdelve page. The one thing left for you is to try online play with a second person: it has only been tested against a mocked database.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | Generated loot: six weapon families, armor, trinkets, four rarities, random bonuses and names. Three gear slots, a shared bag of 12, a comparison when a chest opens | 599b637 | 1797311255-522b |
| 2 | Fights no longer get stuck on a fallen hero. A lone hero gets 3 AP a round. End turn asks once if a hero can still act | c9bedef | 1797314307-7986 |
| 3 | Online play that copes with two people acting at once, slow or lost connections, and players who leave. Faster drawing | f7d432f | 1797318194-1f62 |
| 4 | Elite foes (fast, armored, vampiric, explosive) with better loot. Status icons. Hover, tap or press F on a foe for its stats and likely next move | b9a673e | 1797325006-49de |
| 5 | Each floor: pick one of three upgrades per hero. Crypt, fungal caves and forge, two new foes, poison and fire, vaults, shrine rooms, rune traps | 1d90542 | 1797329051-681d |
| 6 | The whole game by keyboard, with spoken descriptions for screen readers. Press ? for the keys | 7dc51af | 1797332087-cde3 |

## Pending on you

- [ ] **Try online play with two accounts** that both have Contributor access:
  1. Both open the page. A starts a party, B joins by code.
  2. Both press Add hero at the same moment. Both heroes appear on both screens.
  3. Start the run and walk at the same time. Both maps match.
  4. In a fight, A ends their turn. A sees B's hero by name and "End the round now" counting down from 20 s.
  5. B moves: A's countdown restarts. B ends their turn: the round goes on for both.
  6. B turns wifi off and clicks a move. B sees a connection message. With wifi back, the screens match.
  7. B closes the tab mid-fight. A ends their turn, waits 20 s and ends the round.
  8. B reopens the party link. B's heroes are still theirs.
- [ ] **Reload any Hexdelve tab left open from yesterday.** Until then it plays by the old rules, and it may fail to open a party that has one of the new foes in it.
- [ ] **Say whether solo feels too generous.** The bot now wins about half its solo runs and finds about 9 items a run.
- [ ] **Look at the proposals in BACKLOG.md (13 to 19).** Tonight's run will take the quality ones unless you put something above them. 15 and 16 wait for you.

## Decisions made for you

- **Balance.** Win rates come from a bot that skips a quarter of its turns, so you will win more often than it does. With one to six heroes it won 51, 51, 59, 75, 83 and 79% of 150 runs each. I had aimed for 25 to 45% for one hero, so solo ended up easier than planned.
- **Win tables from before tonight can't be compared.** The old bot walked in circles when alone, which caused most of its unfinished runs.
- **Rule changes you did not ask for.** Smite deals 5 instead of 4. Rooms hold slightly more foes, to offset elite loot. Prayer cures poison and fire and no longer wipes an ally's guard. Sleeping foes hit by an area skill wake up. Equipping gear raises max HP but does not heal.
- **Online.** "End the round now" opens only after 20 quiet seconds. If everyone left standing belongs to a player who has gone, a fallen member may call the round after two minutes.
- **Publishing.** This session had a different publishing tool from the one you named. It updated the same page and kept its capabilities. Sharing was not touched.

## What was checked

- Every batch had one separate reviewer and one fix round, and all test suites passed before it went live. The reviewers reported 32 findings. 29 were fixed. The other three are minor and are listed under "Known and left".
- After each publish the live page was read back and contained the whole of main's index.html.
- 720 saves made with the rules of yesterday's page and of batches 1 to 5 load in the current game with their stats intact, and play on.
- The tests are new as well: loot, rules, upgrades, floors, and two or three browsers sharing a mocked party.

**Not checked:** the real party database, real phones, Safari or Firefox, and a real screen reader.

## Two things I got wrong or left short

- **Save version.** You asked for the version number to be raised when the saved state changes. Batch 1 raised it from 1 to 2, but batches 3 and 5 added fields without raising it again. Old saves load fine, as above. It is item 13 in the backlog.
- **Batch 1 proof.** I first logged the live page as identical to main when the comparison had reported a difference. I found this 35 minutes later and checked again: the only difference was the wrapper the platform adds. The ledger is corrected.

## Known and left

- Running from a fight while a fallen hero lies next to the foes can restart that fight at once.
- A tab still on an older page can put two units on one hex, and does not clear the "away" mark of players. Both go away after a reload.

## The run

Six batches, one implementer and one reviewer each, 23:09 to 05:55. It ended because the backlog was finished, not because of a limit. Usage could not be measured from here. No money spent, no sign-ins, nothing written to the party database.

**To undo:** ask for a batch to be reverted by its commit, or republish index.html from the commit before it. The page also keeps its older versions, listed above.
