# Hexdelve

Turn-based co-op dungeon crawler on a hex grid for up to six heroes, built as a single-file Claude artifact.

- Live page: https://claude.ai/artifact/Fc9eRu3rFg6gKXhmBBjWqJ (artifact slug `76484d12-9a11-46c8-9a55-2b8939f54a75`)
- Everything is in `index.html`: rules, rendering, UI and the online layer.
- Online play uses the artifact's `db` capability (declared: `db`, `user`, `ui: {claims: "all"}`).
  Game state is one document per party at `g/<code>`; each action takes a lease on `lk/<code>`, reads, applies and writes. Every write carries its lease number and the ids of recent actions, so late writes are found and put right and no action counts twice.

## Gates

```
node tests/all.js              # every suite below side by side, about 70 s on two cores. Name suites to run only those: node tests/all.js rules ui_smoke
node tests/sim.js 12          # bot-plays 72 runs; fails on exceptions, two living units on one hex, runs that never end, or an odd win rate
node tests/loot.js             # loot rules: seeded generation, caps, equip round trips, old saves, hostile actions
node tests/rules.js            # fallen heroes, resting foes, solo rules, giving up a solo run, who may remove whose hero, End turn question, who may end a round, elites, foe cards against the real enemy turn, damage previews
node tests/upgrades.js         # level-up choices: offers, effects, queue across floors, old saves
node tests/floors.js           # themes, poison and fire, vaults, havens, runes, and maps that never change for a seed
node tests/saves.js            # real saves of every shipped version load unchanged and play on; fails when a saved state changes shape without a new save version
node tests/odd.js              # odd or hostile party data, thousands of mutated saves, names with odd characters, and skill texts against what the skills do
python3 tests/online.py       # two or three browsers on one mocked party database: leases, fair turns, late writes, errors, offline, players who leave, heroes taken out of the party room, the way back into a party, leaving while a save is in doubt, one player in two tabs, a phone that sleeps, two late writes in a row, a late write heard during the page's own save, a late write on top of the same save's second try, a calm link that costs no extra call, a write with no answer when leaving; a listener in the page that throws fails the run
python3 tests/ui_smoke.py     # headless Chromium: lobby, moves, combat, stairs, loot, foe card, level-ups, keyboard only play, a mocked online party, 375px, the map following the hero, scrollbars, resuming a saved run, giving one up, one run in two tabs, double taps, presses during an update, spoken lines, forced colours, a turned phone, repainting at five pixel ratios, a pixel-ratio change without a resize, the foe card on a phone held sideways, aiming an area skill by its card and by keys, runes that would fell a hero, the focus kept clear of a panel on a phone, toasts and the party room's bars on a small phone, the foe card kept in the map box while the map is scrolled; fails on page errors. Name sections to run only those
ENGINE=firefox python3 tests/ui_smoke.py   # or ENGINE=webkit: the same sections in Playwright's Firefox or WebKit (downloaded into PLAYWRIGHT_BROWSERS_PATH); those that need Chromium are skipped and named. Not a gate
```

New suites in `tests/` are picked up by `all.js`. Helper files there must be added to its `HELPERS`.

`tools/stress/` holds long, random hunts that are not gates: online co-op chaos on the mock store, random input on the page, whole runs played through the page, and a fuzz of the rules. See its README.

## Layout of index.html

The pure rules sit between the `// ===== utilities` and `// ===== pixel sprites` markers. `tests/logic.js` loads that slice,
so keep rules free of DOM access and keep both markers.

## Changing the saved state

`tests/bot.js` is the bot that `sim.js`, `saves.js` and `make_saves.js` share. When a field is added to the state, a hero, a foe or an item, or changes meaning:
run `node tests/make_saves.js <live revision>`, raise `SAVEV` in index.html, give the field a default in `migrate()`, then update `SHAPE` in `tests/saves.js`.
