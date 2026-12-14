# Goodnight Alchemist: project notes for hexdelve

Cloud sessions do not share a home folder, so the notes and the profile live here in the repo.

## Profile (person-level answers, 2026-12-14)
- Name: Alan. Time zone America/New_York.
- Night window: 11:30 pm to 7:30 am Eastern. stop-at is 07:30 the next morning unless the user says otherwise that night.
- Spend: "push hard, keep a reserve". Run until the usage limit or stop-at, but start no new batch once the run has used most of what it can and leave room for the morning. No usage meter is available in cloud sessions, so pace blind: batches of 2 to 3 tasks, one reviewer.
- Money: no spending beyond the Claude subscription. No new accounts, no sign-ins.
- Tell me it's done by: push notification from the scheduled task, plus the morning report in the repo.

## Ship
- Default branch: main. Remote: github.com/Adesai1997/hexdelve (private).
- Deployable: the Claude artifact "Hexdelve", slug 76484d12-9a11-46c8-9a55-2b8939f54a75. Publishing = republishing index.html to that slug with publish_files (patch mode, `as: index.html`). Read get_artifact first for base_version and its `read` value; pass shared_live when it is not "owner".
- Default ceiling: L4 publish, granted by Alan on 2026-12-14 for the recurring nightly build ("Update the live page": every finished, tested batch is republished to the real Hexdelve page). Alan can lower it any time by saying so; a lowered ceiling is recorded here.
- Order per batch: gates green -> commit -> push run branch -> fast-forward main -> republish artifact from main's index.html -> live proof.
- Live proof: read_artifact on the slug, confirm the published HTML contains the batch's marker string (e.g. a new function or text added that night) and the `claude:search` meta tag.
- Undo: republish the previous main's index.html to the slug (artifact version history also keeps every version), and push a revert commit.
- Signals seen: single-file artifact, no package.json, no CI, no migrations, one human author.

## Production-state rules (never without tonight's own words)
- Never call declare_capabilities, db_write, db rules changes, or delete anything in the artifact's database. Parties live there.
- Saved game state must keep loading: never rename or drop fields of the state object or hero/foe records without a converter; bump `v` and migrate old states in code on load.
- Never change who the artifact is shared with.

## Never touch
- Other repos. The user's other scheduled tasks.

## Review focus
- Determinism: map generation must stay seeded and identical on every client (getMap(seed, floor)).
- All state changes go through apply(); online play replays them under a lease. No DOM in rules.
- Values from other players (hero names) are text, never markup.
- Mobile width 375px must stay usable.

## Traps
- A fallen hero in a one-hex corridor can deadlock a fight (foes may pass bodies but nobody may stop on them). Baseline stall rate about 10% of bot runs at 5 to 6 heroes.
- The online path (two browsers, lease, snapshot sync) has never been tested with real players. Headless tests run solo only.
