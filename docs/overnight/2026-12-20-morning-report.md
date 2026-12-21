# Hexdelve, night of 2026-12-20: morning report

Two batches went live on the Hexdelve page, and nothing is left half done. You don't need to do anything before you play. The backlog still held only proposals that need your word, so the night went to two bug hunts and a fix for each clear defect they found. They found three.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | **Messages at the bottom of the screen no longer block buttons on a phone.** They were squeezed to half the screen's width, so a long one stood up to 170 px tall over the chest and level-up buttons and took their taps for about 4 seconds. They now use up to 90% of the width (640 px at most on a desktop) and let taps through. **The party room's enemy-scaling bars stay readable on a 320 px phone.** They had shrunk to 8 px; below 375 px each bar now sits on its own line | c2b02fd | 1797827575-eba5 |
| 2 | **A keyboard player no longer takes their weapon off by accident after a level-up.** After the last choice, focus landed on "Take off <weapon>", so the next Enter took it off. Focus now goes to the map, as it does when the chest panel closes. A click puts it on the hero's row instead, which scrolls nothing | 70138d9 | 1797829007-7b20 |

## Pending on you

- [ ] **Try online play with two accounts.** It has still never been tried on the real party database.
- [ ] **Reload any Hexdelve tab left open**, so it gets tonight's changes.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 67). New tonight: 61 to 67. I would look at 62 and 63 first, since in both a skill does something other than its text says:
  - 62: poison and Doom are wiped when foes lose track of the party.
  - 63: Drain and lifesteal heal from damage beyond the foe's last HP.

  Number 51 now has measured numbers. Until you choose something, the nightly run has no listed work, and the hunts are finding less each night.

## Decisions made for you

- **Messages at the bottom let taps through.** Their text can no longer be selected. The only message worth copying ("Copy failed. The code is X") repeats a code the party room already shows large.
- **Below 375 px, each enemy-scaling row takes two lines** (34 px tall before, 52 px now).
- **Where the focus goes after the last level-up choice:**
  - After a key, it goes to the map.
  - After a click, or when another player's move closes the panel, it goes to the hero's row. It scrolls nothing and the next Enter does nothing harmful.
- **One small speed-up was left out.** Hovering a foe works out its turn twice, which costs about 3 ms on a slow phone. Fixing it touches caches that have caused bugs before, so it is now backlog item 67.
- **No pull request.** As on every night, main moves only by fast-forward, after the tests pass.
- **I stopped at 23:58 with time left**, to keep part of your usage in reserve. Usage can't be measured from here. The second hunt found only one clear defect, so a third would likely have found less.

## What was checked

- **Two bug hunts, four hunters.**
  - **Texts against rules, and edge cases:**
    - 200,000 generated items, every one named truthfully.
    - Every skill cast 3,794 times at map edges, with every affix stacked.
    - 24 bot runs of one-class parties and solo heroes.
    - Every action replayed on a reloaded copy, with identical results every time.
  - **Layout and touch:** 12 screen sizes, from 320 px phones to 1920 px, with every panel and question open, plus touch-only play. No sideways page scroll anywhere.
  - **Accessibility:** every screen has names, roles and unique ids. The lowest text contrast is 5.17:1. Dialogs and focus are handled everywhere.
  - **Long sessions:**
    - The saved state stays at 10.4 KB or less over 30 whole runs.
    - 28 runs in one tab, with flat memory, page size, listeners and timers.
    - Storage that is nearly full causes no errors.
  - **Defects found:** 3, none severe, all fixed. 7 more points are now proposals 61 to 67.
- **Review:** one reviewer per batch.
  - Batch 1: nothing must-fix. Its should-fix (a test that could fail on a slow machine) and one nit (very wide messages on a desktop) are fixed.
  - Batch 2: one must-fix. Closing the level-up panel with Escape while an ally's hero was picked lost the focus altogether. Its should-fix: another player's move could scroll your page. Both are fixed, with a test.
- **Tests:** all nine suites passed before each publish. New checks cover the message width, taps through a message, the bars at 320 px, and where the focus goes after a level-up by key and by click. Each fails on the old page.
- **After each publish:** I read the live page back. It held the whole of main's index.html and the batch's new code. A copy of it opened the party room at desktop and phone width without errors.

**Not checked:** the real party database, real phones, Safari or Firefox, and a real screen reader.

## The run

- **Time:** two hunts and two batches, 23:09 to 23:58, with one reviewer per batch.
- **Usage:** it can't be measured from here, so I paced by feel.
- **What I didn't do:** spend money, sign in, write to the party database, or change sharing. The publishes kept the page's permissions as they were.

**To undo:** ask for a batch to be reverted by its commit (c2b02fd or 70138d9). The page also keeps its older versions; the one before tonight is 1797742339-4394.
