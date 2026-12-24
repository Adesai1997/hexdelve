# Hexdelve in Unity

A port of Hexdelve from the single-file web page (`../index.html`) to Unity, done in stages. The web page stays the live game; nothing here changes it.

## Stage 1 (this folder today): the rules in C#

`Assets/Hexdelve/Core/` (namespace `Hexdelve.Core`, class `Rules`) is everything between the `// ===== utilities` and `// ===== pixel sprites` markers of `index.html`, in plain C#:
the seeded dice, the hex grid and sight, floors, foes, loot, level-ups, combat, the enemy turns, foe intents and previews, and `Apply`, the one entry point for every action.
It has no `UnityEngine` reference (`Hexdelve.Core.asmdef` sets `noEngineReferences`), builds against .NET Standard 2.1 and C# 9, and keeps the save shape of the web page, so `StateJson` reads and writes the same JSON.

The port is exact, not approximate: the same seed gives the same dungeon, the same loot and the same fights. Every random roll, rounding rule, sort order and text matches the JavaScript.

| File | What it holds |
|---|---|
| `Js.cs` | JavaScript number rules the game depends on: 32-bit wrapping, `Math.round`, `trim`, `tidy` |
| `Grid.cs` | the dice (mulberry32), hex grid, lines of sight, map generation |
| `Content.cs` | classes, skills, upgrades, foes, elites, loot tables, in the web page's order (the order decides rolls) |
| `Items.cs` | rolling items, gear, skills as a hero has them, level-up choices and their texts |
| `Game.cs` | the state, every action and the enemy AI |
| `Texts.cs` | what the page says about foes' intents, effects and skill previews |
| `Json.cs` | a small JSON reader and writer, the state in the web page's save format, and `ActionJson`, which reads an action as JavaScript would see it (a field of the wrong type is refused, not ignored) |

Not ported yet: `migrate`, `okState` and `loadState`, which bring saves from older web versions and other people's pages up to date and refuse broken ones. They belong with the save system and online play. Until then, `StateJson.Read` is for states this game wrote: it drops `solo` as `migrate` does, but it doesn't check anything else, and numbers JavaScript keeps as doubles (health, rounds, the roll counter) are whole 32-bit numbers here.

Things to know when building on it:
- Call the rules from one thread. Maps, sight and neighbour lists are cached in statics, as in the web page, and the lists they hand out are read-only.
- Work out intents, threats and previews once per change of state, not every frame. Each foe's intent plays the round out on a copy of the state, and one pass over a busy fight takes a few milliseconds on a desktop.
- Saves mean the same as the web page's, but key order inside `st` and `cd` can differ after an effect is cured and comes back.
- The port is proven equal on desktop .NET. That IL2CPP builds for phones and the web roll exactly the same has not been checked yet. It matters only for online play, where every player's game must agree, and the way to check it is to replay these fixtures inside a player build.

## Checking the port

```
cd unity/RulesTests && ./run.sh            # about 90 s: fixtures from the JavaScript rules, then the C# rules against them
./run.sh 25 777                            # more runs (per party size) and another seed
```

`make_fixtures.js` loads the rules out of `index.html` as `tests/logic.js` does, with one change: ids come from a counter, so both sides make the same ones. It writes 900 floors, 2,016 items, and 36 runs played by the bot from `tests/bot.js` with off-script and hostile actions mixed in (other players' heroes, wrong rounds, odd hexes, unknown skills, fields of the wrong type, a stranger, a missing player id), plus a second run from the same party room, and 624 numbers written as text.
`Program.cs` replays every action in C# and compares the whole state after each one, and every fourth step what the page would show: foe intents, threats, previews, skill and upgrade texts. It runs with Swedish number formatting, so no text depends on the player's settings.

The check catches small mistakes: banker's rounding, one changed word in an intent, a status left out instead of at 0, and integer division in targeting each make it fail.

`RulesStandard/` builds the same files as a .NET Standard 2.1 library with C# 9, what Unity's compiler accepts.

To build without Unity you need the .NET 8 SDK and Node.

## Next stages

1. **A Unity project around the rules.** Create a 2D (URP) project in Unity Hub and copy `Assets/Hexdelve` into its `Assets` folder. Unity makes the `.meta` files on first import.
2. **Solo play.** The map on a hex Tilemap, pixel sprites, moves and skills by mouse and keyboard, foe cards, loot and level-up panels, saves on the device.
3. **Online co-op.** The web page shares one state through the artifact's database; Unity needs its own way (Unity's online services), which needs a Unity account and a cloud project.
