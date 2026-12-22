# Hexdelve, night of 2026-12-21: morning report

Three batches of fixes went live on the Hexdelve page overnight, on top of the two rule changes you chose in the afternoon. Nothing is left half done, and you don't need to do anything before you play. As you asked, the night went to stress tests: online co-op, the rules, and the page itself. They found five real defects, all fixed. Three of them could lose a move in online play on a bad connection.

All the co-op work was tested on a stand-in for the party database. It has still never run against the real one.

## What went live

| When | What you get | Commit | Live version |
|---|---|---|---|
| Afternoon | **Proposals 62 and 63, at your word.** Foes that lose track of the party keep their poison, Doom, stun and root, and those keep counting down while a fight goes on. Drain, lifesteal and vampiric elites heal only from the health a hit really took | 517ad8a | 1797890895-1c1f |
| Batch 1 | **Online: a move no longer vanishes after two late saves in a row.** If your connection stalled twice running and you were the only one with the party open, a reload could lose your last move without a word. **Phone: the foe card stays inside the map.** Scrolling the map with a card open let the card slide out and made the whole page too wide. A strip of the card also stayed on screen, taking taps, after you scrolled the map away | d7bf372 | 1797919049-d926 |
| Batch 2 | **Online: another player's move no longer goes missing when your own late save arrives during your next save.** **Leaving a party now warns you** when a save of yours got no answer and might still put your heroes back after you've gone. It keeps the "Go back" row so you can put it right | 4abf59e | 1797926668-dd4b |
| Batch 3 | **Online: the same loss is closed when the second try's answer is an error, late or missing** | 4fd9bc5 | 1797931100-0b5f |
| Batch 4 | No change to the game. The stress harnesses are kept in `tools/stress/` for future nights | 444d7e7 | (page unchanged) |

## Pending on you

- [ ] **Try online play with two accounts.** This matters more after tonight: three fixes change how saves work online, and none has met the real database.
- [ ] **Reload any Hexdelve tab left open**, so it gets the new rules and fixes. An old tab in a party still plays by the old ones.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 61, 64 to 76). New tonight: 68 to 76. I would look at these two first:
  - 68: a player who closes the tab costs everyone else 20 seconds every round for the rest of the run.
  - 69: poison numbers float over hexes nobody can see, which gives a hidden foe's place away.

## Decisions made for you

- **"rtc" was read as real-time co-op**, and you confirmed it. The real party database stayed untouched.
- **This session ran the night itself.** It opened the night's run log at 23:02. The scheduled 23:09 start and the 01:13 and 03:13 checks saw that and did nothing.
- **A lost-move fix sends the same save again unchanged, rather than a fresh one.** A fresh one would have overruled a teammate's move made in the meantime. A test build with the fresh version fails the test for exactly that.
- **The leave warning counts only saves with no answer at all.** A first version also counted saves the database had refused, which would have warned falsely for two minutes after any hiccup.
- **The stress harnesses went into the repo.** They found four of tonight's five defects and would otherwise have been lost with this session. They are long and random, so they are not part of the regular tests.
- **One small speed-up (item 67) is still untouched.**
- **I stopped at 04:50 with time left.** The last rounds were finding only what the database's limits make unavoidable (item 74).

## What the stress tests showed

- **Online co-op** (stand-in database, 2 to 6 players, with slow and failed calls, late saves, reloads and closed tabs):
  - 45 chaos runs, plus 20 party-room race scenes.
  - After the fixes, every page matched the database at every check.
  - One flag is left and can't be fixed from the page: a player can be told a move is "no longer possible" and an earlier save of it still lands (item 74c).
  - Six players on a middling connection take about 26 seconds a round, and 8% of presses end in "Other players kept the party busy" (item 73).
- **Rules:**
  - About 990 random fights with sleeping, poisoned and elite foes.
  - 33,034 foe cards matched what the round then did.
  - 750 whole bot runs with checks after every action.
  - No defect.
- **The page:**
  - 48,165 random taps, clicks and keys at three screen sizes found the foe-card defect and nothing else.
  - 21 whole runs to the boss, played with real input by mouse, touch and keyboard, with 110 reloads that all resumed exactly: no defect.
- **Balance after 62 and 63** (same bot and seeds, 150 runs per party size):

  | Heroes | Won before | Won after |
  |---|---|---|
  | 1 | 53.3% | 53.3% |
  | 2 | 43.3% | 44.0% |
  | 3 | 58.7% | 55.3% |
  | 4 | 72.0% | 68.0% |
  | 6 | 84.0% | 82.7% |

  Pooled, that is about 1.6 points down, give or take 1.1. A small drop is possible but not proven.
- **Rule 62 almost never comes up in play.** Foes keep up with a party that runs, so a group rarely loses track with an effect on it (item 76).

## What was checked

- **Review:** every batch had its own reviewer, and batch 2 had two. No must-fix findings.
  - One should-fix was a regression from my own fix: a player with no hero could briefly see an old copy with a false "your move was lost" message. It was caught and fixed before the batch shipped.
  - Each other should-fix was fixed with a test.
- **Tests:** all nine suites passed before each update of the page, and again on the final state. The online suite grew from 32 to 44 cases, and it now fails if the page's own listener throws, which it used to ignore. Each new case fails on the page from before its fix.
- **Before batch 3 went live**, six more chaos runs played on it, three with older page versions mixed in.
- **After each update:** I read the live page back. It held the whole of main's index.html and the batch's new code. A copy opened the party room at desktop and phone width without errors and passed a handful of the online tests.

**Not checked:** the real party database, real phones, Safari or Firefox, and a real screen reader.

## The run

- **Time:** 23:02 to 04:50. Three stress rounds, four batches, four reviews.
- **Usage:** it can't be measured from here. This was a heavy night, as you offered.
- **What I didn't do:** spend money, sign in, write to the party database, or change sharing. The page's permissions stayed as they were.
- **Tonight:** the usual 23:09 run starts on its own again. Until you choose from the proposals, it has no listed work beyond more hunting.

**To undo:** ask for a batch to be reverted by its commit. The page also keeps its older versions; the one from before the night is 1797890895-1c1f, and the one from before the afternoon's rule changes is 1797829007-7b20.
