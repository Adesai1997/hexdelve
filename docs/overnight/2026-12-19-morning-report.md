# Hexdelve, night of 2026-12-19: morning report

One batch went live on the Hexdelve page, and nothing is left half done. You don't need to do anything before you play. The backlog still held only proposals that need your word, so the night went to three bug hunts and a fix for each clear defect they found. The hunts found little.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | **A second Doom mark no longer cuts the first one short.** A warlock without Lasting doom used to shorten a 3-turn mark to 2. Doom and stun now keep the longer clock, as poison and fire already did. **A class upgrade counts once:** odd saved data or a repeated pick could apply one twice (Arcane bolt at 9 instead of 6). **The chest line no longer says "It goes in the bag" for a find the full bag then leaves behind.** **On a phone, Tab and Shift+Tab no longer land on a button hidden under the chest or level-up panel.** That button now moves up above the panel | 9eb7129 | 1797742339-4394 |

## Pending on you

- [ ] **Try online play with two accounts.** It has still never been tried on the real party database. Tonight, old and new pages played whole runs together, with two and three players on a mock database, and agreed on every save.
- [ ] **Reload any Hexdelve tab left open**, so it gets tonight's changes.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 60). New tonight: 57 to 60. I would look at 60 first, since its warning text is misleading today. Until you choose or add something, the nightly run has no listed work. A fourth night of hunting found much less than the first three.

## Decisions made for you

- **The focus lift is for keys only.** It runs within 300 ms of a key press, so a tap never moves the page. A panel that another player's move rebuilds doesn't move it either.
- **A duplicate class upgrade from odd data becomes a choice in line.** It shows at the next descent. That keeps one choice per level, but on the last floor the choice never comes (proposal 59). Normal play can't produce this.
- **One test line changed.** tests/odd.js now takes a general upgrade in its two-tabs test, because a class upgrade can no longer be taken twice. The test still checks the same thing.
- **No pull request.** As on every night, main moves only by fast-forward, after the tests pass.
- **I stopped at 00:12 with time left**, to keep part of your usage in reserve. It can't be measured from here. The third hunt found no clear defects.

## What was checked

- **Three bug hunts.**
  - **Rules and data:** 276 bot runs with checks after every action came back clean. That is 160,000 actions, 3,700 of them random gear changes. The 64 real saves and 1,500 mutated ones loaded without errors.
  - **The page:** 6 whole solo runs by clicking, one with each class, were clean. Odd hero names stay plain text everywhere. Keyboard-only play from home into a run works. A screen reader hears defeat and victory.
  - **Old and new pages online:** one run with 2 players and two with 3 players, on a mock database, came back clean.
  - **Reloads:** about 120 reloads in 8 solo runs, in fights, during the foes' turn, with a panel open, with a pick waiting and after a descent, came back clean.
  - **Defects found:** 4, none severe. All 4 are fixed. 4 more points are now proposals 57 to 60.
- **Review:** a separate reviewer found nothing must-fix. Its one should-fix point is fixed, with a test that fails without the fix: the lift had also scrolled the page when a rebuilt panel put the focus back. Its one nit is noted in the code.
- **Tests:** all nine suites passed before the publish. New checks cover Doom and stun, duplicate upgrades, the chest line and the focus lift.
- **After the publish:** I read the live page back. It held the whole of main's index.html and the batch's new code. A copy of it started a solo run at desktop and phone width without errors.

**Not checked:** the real party database, real phones, Safari or Firefox, and a real screen reader.

## The run

- **Time:** one batch, 23:09 to 00:12, with one reviewer.
- **Usage:** it can't be measured from here, so I paced by feel.
- **What I didn't do:** spend money, sign in, write to the party database, or change sharing. The publish kept the page's permissions as they were.

**To undo:** ask for the batch to be reverted by its commit, 9eb7129. The page also keeps its older versions; the one before tonight is 1797658705-bd89.
