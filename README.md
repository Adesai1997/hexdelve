# Hexdelve

Turn-based co-op dungeon crawler on a hex grid for up to six heroes, built as a single-file Claude artifact.

- Live page: https://claude.ai/artifact/Fc9eRu3rFg6gKXhmBBjWqJ (artifact slug `76484d12-9a11-46c8-9a55-2b8939f54a75`)
- Everything is in `index.html`: rules, rendering, UI and the online layer.
- Online play uses the artifact's `db` capability (declared: `db`, `user`, `ui: {claims: "all"}`).
  Game state is one document per party at `g/<code>`; each action takes a short lease on `lk/<code>`, reads, applies and writes.

## Gates

```
node tests/sim.js 12          # rules smoke test: bot-plays 72 runs; fails on exceptions or too many stalled fights
node tests/loot.js             # loot rules: seeded generation, caps, equip round trips, old saves, hostile actions
python3 tests/ui_smoke.py     # headless Chromium solo run; fails on page errors (needs playwright)
```

## Layout of index.html

The pure rules sit between the `// ===== utilities` and `// ===== pixel sprites` markers. `tests/logic.js` loads that slice,
so keep rules free of DOM access and keep both markers.
