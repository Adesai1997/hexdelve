// Classes, skills, upgrades, foes, elites and the loot tables, in the order index.html lists them (the order decides rolls)
using System;
using System.Collections.Generic;

namespace Hexdelve.Rules
{
    public class ClassDef { public string Id, N, Role; public int Hp, Pow, Arm, Mv; public string[] Sk; }

    // A skill. 0 stands for a number the skill does not have
    public class Skill
    {
        public string Id, N, Tg, D;
        public int Ap, R, Dmg, Stun, Cd, Guard, Taunt, Aoe, Root, Heal, Ally, Flank, Tp, Poison, Leech, Vuln;

        public Skill Clone() { return (Skill)MemberwiseClone(); }

        public int Get(string k)
        {
            switch (k)
            {
                case "ap": return Ap; case "r": return R; case "dmg": return Dmg; case "stun": return Stun; case "cd": return Cd;
                case "aoe": return Aoe; case "root": return Root; case "heal": return Heal; case "flank": return Flank;
                case "poison": return Poison; case "vuln": return Vuln;
            }
            throw new ArgumentException(k);
        }

        public void Add(string k, int v)
        {
            switch (k)
            {
                case "r": R += v; break; case "dmg": Dmg += v; break; case "cd": Cd += v; break; case "aoe": Aoe += v; break;
                case "heal": Heal += v; break; case "flank": Flank += v; break; case "poison": Poison += v; break; case "vuln": Vuln += v; break;
                default: throw new ArgumentException(k);
            }
        }
    }

    // An ordered list of name and number, as a JavaScript object literal keeps them
    public class Kv : List<KeyValuePair<string, int>>
    {
        public void Add(string k, int v) { Add(new KeyValuePair<string, int>(k, v)); }
        public int Get(string k) { foreach (var p in this) if (p.Key == k) return p.Value; return 0; }
    }

    public class Upgrade { public string Id, Cls, N, Sk; public Kv St, AddTo; }

    public class FoeDef { public string Id, N, Ail, D; public int Hp, Dmg, Mv, R, Healer, Arm, Ad, At; public double C; public bool Boss; }

    public class EliteDef { public string Id, N, D; public int Mv, Arm; }

    public class StatDef { public string Id, N, U; public int Cap, All = int.MaxValue; public double W; }

    public class WeaponFamily { public string Id; public string[] Cls; public Kv St; public double Rng; public string[] B; }

    public class Affix { public string Id; public string[] On, P, S; public Func<int, Func<double>, int> V; }

    public static partial class Rules
    {
        public const int SAVEV = 4, BAG = 12, LVHP = 4, IDLE = 120000;
        public const double ELHP = 1.75, ELC = 1.25;
        public const int ELDMG = 2;

        static Dictionary<string, T> Index<T>(IEnumerable<T> xs, Func<T, string> id) { var d = new Dictionary<string, T>(); foreach (var x in xs) d[id(x)] = x; return d; }

        public static readonly ClassDef[] CLASSES =
        {
            new ClassDef { Id = "knight", N = "Knight", Role = "Frontline tank", Hp = 38, Pow = 2, Arm = 2, Mv = 3, Sk = new[] { "strike", "bash", "hold" } },
            new ClassDef { Id = "ranger", N = "Ranger", Role = "Long-range damage", Hp = 26, Pow = 2, Arm = 0, Mv = 4, Sk = new[] { "shot", "volley", "pin" } },
            new ClassDef { Id = "mage", N = "Mage", Role = "Area damage", Hp = 22, Pow = 3, Arm = 0, Mv = 3, Sk = new[] { "bolt", "fireball", "nova" } },
            new ClassDef { Id = "cleric", N = "Cleric", Role = "Healer", Hp = 30, Pow = 1, Arm = 1, Mv = 3, Sk = new[] { "smite", "mend", "prayer" } },
            new ClassDef { Id = "rogue", N = "Rogue", Role = "Flanker", Hp = 24, Pow = 2, Arm = 0, Mv = 5, Sk = new[] { "stab", "step", "venom" } },
            new ClassDef { Id = "warlock", N = "Warlock", Role = "Curses and drain", Hp = 25, Pow = 2, Arm = 0, Mv = 3, Sk = new[] { "drain", "doom", "swarm" } },
        };
        public static readonly Dictionary<string, ClassDef> CL = Index(CLASSES, c => c.Id);

        // {name} in a description stands for a number of the skill as this hero has it, see SkTxt
        public static readonly Skill[] SKILLS =
        {
            new Skill { Id = "strike", N = "Strike", Ap = 1, R = 1, Tg = "foe", Dmg = 5, D = "Hits an adjacent foe for {hit}." },
            new Skill { Id = "bash", N = "Shield bash", Ap = 1, R = 1, Tg = "foe", Dmg = 3, Stun = 1, Cd = 3, D = "Hits {near} for {hit} and stuns it for {stun}." },
            new Skill { Id = "hold", N = "Hold the line", Ap = 1, Tg = "self", Guard = 1, Taunt = 1, Cd = 3, D = "+2 armor, and foes within 5 come for you this round." },
            new Skill { Id = "shot", N = "Arrow", Ap = 1, R = 6, Tg = "foe", Dmg = 4, D = "Hits for {hit} at range {r}." },
            new Skill { Id = "volley", N = "Volley", Ap = 2, R = 6, Tg = "hex", Aoe = 1, Dmg = 3, Cd = 3, D = "Arrows rain on {area} hexes for {hit}, at range {r}." },
            new Skill { Id = "pin", N = "Pinning shot", Ap = 1, R = 6, Tg = "foe", Dmg = 2, Root = 2, Cd = 2, D = "Hits for {hit} at range {r} and roots the foe for {root}." },
            new Skill { Id = "bolt", N = "Arcane bolt", Ap = 1, R = 5, Tg = "foe", Dmg = 3, D = "Hits for {hit} at range {r}." },
            new Skill { Id = "fireball", N = "Fireball", Ap = 2, R = 5, Tg = "hex", Aoe = 1, Dmg = 6, Cd = 3, D = "Burns every foe on {area} hexes for {hit}, at range {r}." },
            new Skill { Id = "nova", N = "Frost nova", Ap = 1, Tg = "self", Aoe = 2, Dmg = 2, Root = 1, Cd = 3, D = "Hits every foe within {aoe} for {hit} and roots it for {root}." },
            new Skill { Id = "smite", N = "Smite", Ap = 1, R = 2, Tg = "foe", Dmg = 5, D = "Hits for {hit} at range {r}." },
            new Skill { Id = "mend", N = "Mend", Ap = 1, R = 4, Tg = "ally", Heal = 9, Cd = 1, D = "Heals you or an ally within {r} for {heal}, or lifts a fallen one. On a shared hex, a wounded hero comes first." },
            new Skill { Id = "prayer", N = "Prayer", Ap = 2, Tg = "self", Aoe = 3, Ally = 1, Heal = 6, Cd = 4, D = "Heals you and allies within {aoe} for {heal}, lifts the fallen among them, and cures poison and fire." },
            new Skill { Id = "stab", N = "Backstab", Ap = 1, R = 1, Tg = "foe", Dmg = 5, Flank = 3, D = "Hits an adjacent foe for {hit}, and {flank} more when another hero stands next to it or when you delve alone." },
            new Skill { Id = "step", N = "Shadowstep", Ap = 1, R = 4, Tg = "hex", Tp = 1, Cd = 2, D = "Teleport to an empty hex in sight, up to {r} away." },
            new Skill { Id = "venom", N = "Venom blade", Ap = 1, R = 1, Tg = "foe", Dmg = 2, Poison = 3, Cd = 3, D = "Hits an adjacent foe for {hit} and poisons it: {poison} damage a turn for 3 turns." },
            new Skill { Id = "drain", N = "Drain life", Ap = 1, R = 4, Tg = "foe", Dmg = 4, Leech = 1, D = "Hits for {hit} at range {r} and heals you for half the damage dealt." },
            new Skill { Id = "doom", N = "Doom mark", Ap = 1, R = 5, Tg = "foe", Vuln = 2, Cd = 3, D = "A foe within {r} takes 50% more damage from hits, but not from poison, for {vuln}." },
            new Skill { Id = "swarm", N = "Bat swarm", Ap = 2, R = 5, Tg = "hex", Aoe = 1, Dmg = 2, Poison = 2, Cd = 3, D = "Hits foes on {area} hexes for {hit}, at range {r}, and poisons them: {poison} damage a turn for 3 turns." },
            new Skill { Id = "revive", N = "Revive", Ap = 1, R = 1, Tg = "down", D = "Lift a fallen ally within 1 hex to 30% health. If someone stands there, they get up beside them." },
        };
        public static readonly Dictionary<string, Skill> SK = Index(SKILLS, s => s.Id);

        static Upgrade GenUp(string id, string n, Kv st) { return new Upgrade { Id = id, N = n, St = st }; }
        static Upgrade Cls(string id, string cls, string n, string sk, Kv add) { return new Upgrade { Id = id, Cls = cls, N = n, Sk = sk, AddTo = add }; }

        // Level-up choices. St: added to the hero (mhp, pow, arm and mv are baked in, the rest counts like gear). Sk and AddTo: numbers added to one skill of one class, each at most once a hero
        public static readonly Upgrade[] UPGRADES =
        {
            GenUp("tough", "Thick skin", new Kv { { "mhp", 12 } }), GenUp("power", "Growing might", new Kv { { "pow", 2 } }), GenUp("armor", "Hardened", new Kv { { "arm", 1 }, { "mhp", 4 } }),
            GenUp("move", "Light feet", new Kv { { "mv", 1 }, { "mhp", 5 } }), GenUp("crit", "Keen eye", new Kv { { "crit", 25 } }), GenUp("leech", "Blood thirst", new Kv { { "leech", 20 } }),
            Cls("strike", "knight", "Honed edge", "strike", new Kv { { "dmg", 3 } }), Cls("bash", "knight", "Heavy shield", "bash", new Kv { { "dmg", 5 } }),
            Cls("throw", "knight", "Shield throw", "bash", new Kv { { "r", 2 }, { "dmg", 2 } }), Cls("hold", "knight", "Unbroken line", "hold", new Kv { { "cd", -1 } }),
            Cls("shot", "ranger", "Longer draw", "shot", new Kv { { "dmg", 2 }, { "r", 1 } }), Cls("volley", "ranger", "Full quiver", "volley", new Kv { { "cd", -1 }, { "dmg", 1 } }),
            Cls("storm", "ranger", "Arrow storm", "volley", new Kv { { "aoe", 1 } }), Cls("pin", "ranger", "Barbed pin", "pin", new Kv { { "dmg", 4 } }),
            Cls("bolt", "mage", "Bright bolt", "bolt", new Kv { { "dmg", 3 } }), Cls("blaze", "mage", "Wide blaze", "fireball", new Kv { { "aoe", 1 } }),
            Cls("far", "mage", "Far fire", "fireball", new Kv { { "r", 2 }, { "dmg", 3 } }), Cls("embers", "mage", "Quick embers", "fireball", new Kv { { "cd", -1 }, { "dmg", 1 } }),
            Cls("nova", "mage", "Deep winter", "nova", new Kv { { "aoe", 1 }, { "dmg", 2 } }),
            Cls("smite", "cleric", "Holy wrath", "smite", new Kv { { "dmg", 3 } }), Cls("mend", "cleric", "Gentle hands", "mend", new Kv { { "heal", 6 } }),
            Cls("reach", "cleric", "Long reach", "mend", new Kv { { "r", 2 }, { "heal", 3 } }), Cls("prayer", "cleric", "Deep prayer", "prayer", new Kv { { "heal", 5 } }),
            Cls("vigil", "cleric", "Vigil", "prayer", new Kv { { "cd", -1 }, { "heal", 2 } }),
            Cls("stab", "rogue", "Cruel angle", "stab", new Kv { { "flank", 4 } }), Cls("step", "rogue", "Quick shadow", "step", new Kv { { "cd", -1 } }),
            Cls("stride", "rogue", "Long shadow", "step", new Kv { { "r", 2 } }), Cls("venom", "rogue", "Black venom", "venom", new Kv { { "poison", 3 } }),
            Cls("drain", "warlock", "Deep thirst", "drain", new Kv { { "dmg", 3 } }), Cls("doom", "warlock", "Lasting doom", "doom", new Kv { { "vuln", 1 }, { "r", 1 } }),
            Cls("swarm", "warlock", "Rabid swarm", "swarm", new Kv { { "poison", 2 } }), Cls("cloud", "warlock", "Bat cloud", "swarm", new Kv { { "aoe", 1 } }),
        };
        public static readonly Dictionary<string, Upgrade> UP = Index(UPGRADES, u => u.Id);

        public static readonly FoeDef[] FOES =
        {
            new FoeDef { Id = "goblin", N = "Goblin", Hp = 10, Dmg = 3, Mv = 4, R = 1, C = 1 },
            new FoeDef { Id = "bat", N = "Cave bat", Hp = 6, Dmg = 2, Mv = 6, R = 1, C = .5 },
            new FoeDef { Id = "archer", N = "Skeleton archer", Hp = 8, Dmg = 3, Mv = 3, R = 5, C = 1 },
            new FoeDef { Id = "shaman", N = "Goblin shaman", Hp = 10, Dmg = 2, Mv = 3, R = 4, C = 1.5, Healer = 5 },
            new FoeDef { Id = "brute", N = "Orc brute", Hp = 18, Dmg = 5, Mv = 3, R = 1, C = 2, Arm = 1 },
            new FoeDef { Id = "puffer", N = "Spore puffer", Hp = 9, Dmg = 2, Mv = 3, R = 2, C = 1, Ail = "poison", Ad = 2, At = 3, D = "Its spores poison: 2 damage a turn for 3 turns, whatever the armor." },
            new FoeDef { Id = "imp", N = "Ember imp", Hp = 10, Dmg = 3, Mv = 4, R = 4, C = 1.5, Ail = "burn", Ad = 2, At = 2, D = "Its embers set heroes on fire: 2 damage a turn for 2 turns, whatever the armor." },
            new FoeDef { Id = "warden", N = "The Bone Warden", Hp = 70, Dmg = 6, Mv = 3, R = 1, Arm = 2, Boss = true },
        };
        public static readonly Dictionary<string, FoeDef> FO = Index(FOES, f => f.Id);

        // One of these makes an elite: more health, harder hits, more of a room's budget, and always a magic drop
        public static readonly EliteDef[] ELITES =
        {
            new EliteDef { Id = "fast", N = "Fast", D = "moves 2 hexes further.", Mv = 2 },
            new EliteDef { Id = "armored", N = "Armored", D = "+2 armor.", Arm = 2 },
            new EliteDef { Id = "vampiric", N = "Vampiric", D = "heals by the damage it deals." },
            new EliteDef { Id = "explosive", N = "Explosive", D = "bursts when it dies and hurts everyone beside it, friend or foe." },
        };
        public static readonly Dictionary<string, EliteDef> EL = Index(ELITES, e => e.Id);
        public static readonly string[] ELITE_IDS = { "fast", "armored", "vampiric", "explosive" };

        public static readonly string[] THEME = { "The crypt", "The fungal caves", "The forge" };
        public static readonly Dictionary<int, string[]> POOL = new Dictionary<int, string[]>
        {
            { 1, new[] { "goblin", "goblin", "bat", "archer" } },
            { 2, new[] { "puffer", "puffer", "goblin", "shaman", "brute", "bat" } },
            { 3, new[] { "imp", "imp", "brute", "brute", "shaman", "archer" } },
        };

        // ===== loot
        public static readonly string[] SLOTS = { "weapon", "armor", "trinket" };
        public static readonly string[] RAR = { "Common", "Magic", "Rare", "Legendary" };

        // Cap: most on one item. All: most that counts across a hero's gear. W: worth of one point
        public static readonly StatDef[] STATS =
        {
            new StatDef { Id = "pow", N = "power", Cap = 3, W = 5 }, new StatDef { Id = "mhp", N = "max HP", Cap = 20, W = .6 },
            new StatDef { Id = "arm", N = "armor", Cap = 2, W = 5 }, new StatDef { Id = "mv", N = "move", Cap = 2, W = 2.5 },
            new StatDef { Id = "leech", N = "lifesteal", U = "%", Cap = 20, All = 25, W = .3 }, new StatDef { Id = "crit", N = "crit chance", U = "%", Cap = 30, All = 50, W = .25 },
            new StatDef { Id = "poison", N = "poison on hit", Cap = 3, All = 3, W = 3 }, new StatDef { Id = "cdr", N = "cooldown reduction", Cap = 1, All = 1, W = 4 },
            new StatDef { Id = "rng", N = "range", Cap = 1, All = 1, W = 4 },
        };
        public static readonly Dictionary<string, StatDef> ST = Index(STATS, s => s.Id);
        public static readonly string[] FLAT = { "pow", "mhp", "arm", "mv" }; // baked into the hero while worn

        public static readonly WeaponFamily[] WEAPONS =
        {
            new WeaponFamily { Id = "blade", Cls = new[] { "knight" }, St = new Kv { { "pow", 1 }, { "crit", 5 } }, B = new[] { "Shortsword", "Broadsword", "Falchion", "Longsword" } },
            new WeaponFamily { Id = "bow", Cls = new[] { "ranger" }, St = new Kv { { "pow", 1 } }, Rng = .35, B = new[] { "Yew Longbow", "Ash Shortbow", "Horn Bow", "Hunting Bow" } },
            new WeaponFamily { Id = "staff", Cls = new[] { "mage", "warlock" }, St = new Kv { { "pow", 1 } }, Rng = .35, B = new[] { "Oak Staff", "Bone Staff", "Crystal Staff", "Gnarled Staff" } },
            new WeaponFamily { Id = "mace", Cls = new[] { "cleric", "knight" }, St = new Kv { { "pow", 1 }, { "mhp", 3 } }, B = new[] { "Iron Mace", "Flanged Mace", "War Hammer", "Morning Star" } },
            new WeaponFamily { Id = "dagger", Cls = new[] { "rogue" }, St = new Kv { { "pow", 1 }, { "crit", 10 } }, B = new[] { "Dirk", "Stiletto", "Curved Knife", "Kris" } },
            new WeaponFamily { Id = "focus", Cls = new[] { "warlock", "cleric", "mage" }, St = new Kv { { "pow", 1 }, { "leech", 4 } }, B = new[] { "Skull Focus", "Glass Orb", "Rune Stone", "Prayer Book" } },
        };
        public static readonly Dictionary<string, WeaponFamily> WF = Index(WEAPONS, w => w.Id);

        public static readonly Dictionary<string, KeyValuePair<string, Kv>[]> GB = new Dictionary<string, KeyValuePair<string, Kv>[]>
        {
            { "armor", new[] { B("Quilted Robe", new Kv { { "mhp", 4 } }), B("Chain Hauberk", new Kv { { "arm", 1 } }), B("Scale Mail", new Kv { { "arm", 1 }, { "mhp", 2 } }), B("Scout Leathers", new Kv { { "mhp", 2 }, { "mv", 1 } }) } },
            { "trinket", new[] { B("Copper Ring", new Kv { { "mhp", 4 } }), B("Bone Charm", new Kv { { "crit", 5 } }), B("Jade Amulet", new Kv { { "leech", 5 } }), B("Light Boots", new Kv { { "mv", 1 } }) } },
        };
        static KeyValuePair<string, Kv> B(string n, Kv st) { return new KeyValuePair<string, Kv>(n, st); }

        // On: slots (or weapon families) that can roll it. V: size at an item level
        public static readonly Affix[] AFFIXES =
        {
            new Affix { Id = "pow", On = new[] { "weapon" }, P = new[] { "Searing", "Brutal" }, S = new[] { "of Might", "of the Lion" }, V = (l, R) => 1 + (R() < .15 * (l - 1) ? 1 : 0) },
            new Affix { Id = "mhp", On = new[] { "weapon", "armor", "trinket" }, P = new[] { "Stout", "Hale" }, S = new[] { "of the Bear", "of Vigor" }, V = (l, R) => 1 + l + Ri(R, 0, 2) },
            new Affix { Id = "arm", On = new[] { "armor" }, P = new[] { "Warded", "Ironbound" }, S = new[] { "of the Tortoise", "of Warding" }, V = (l, R) => 1 },
            new Affix { Id = "mv", On = new[] { "armor", "trinket" }, P = new[] { "Swift", "Fleet" }, S = new[] { "of the Hare", "of Haste" }, V = (l, R) => 1 },
            new Affix { Id = "leech", On = new[] { "weapon", "trinket" }, P = new[] { "Thirsting", "Crimson" }, S = new[] { "of the Bat", "of Hunger" }, V = (l, R) => 4 + l + Ri(R, 0, 3) },
            new Affix { Id = "crit", On = new[] { "weapon", "armor", "trinket" }, P = new[] { "Keen", "Deadly" }, S = new[] { "of the Fox", "of Precision" }, V = (l, R) => 4 + 2 * l + Ri(R, 0, 4) },
            new Affix { Id = "poison", On = new[] { "weapon" }, P = new[] { "Venomous", "Blighted" }, S = new[] { "of the Adder", "of Rot" }, V = (l, R) => l > 2 ? 2 : 1 },
            new Affix { Id = "cdr", On = new[] { "trinket" }, P = new[] { "Quickened", "Ticking" }, S = new[] { "of the Owl", "of Echoes" }, V = (l, R) => 1 },
            new Affix { Id = "rng", On = new[] { "bow", "staff" }, P = new[] { "Farseeing", "Soaring" }, S = new[] { "of the Hawk", "of the Horizon" }, V = (l, R) => 1 },
        };
        public static readonly Dictionary<string, Affix> AF = Index(AFFIXES, a => a.Id);

        static readonly string[] LN_A = { "Ember", "Night", "Grave", "Storm", "Moon", "Ash", "Thorn", "Dusk", "Frost", "Star" };
        static readonly Dictionary<string, string[]> LN_SLOT = new Dictionary<string, string[]>
        {
            { "weapon", new[] { "wake", "song", "fang", "bane", "reaver" } }, { "armor", new[] { "ward", "veil", "mantle", "shell" } }, { "trinket", new[] { "heart", "eye", "whisper", "tear" } },
        };
        static readonly string[] LN_T = { "the Drowned King", "the Last Vigil", "the Hollow Sun", "the First Delver", "the Silent Choir", "the Broken Oath" };

        public static readonly Dictionary<string, string> AIL = new Dictionary<string, string> { { "poison", "pd" }, { "burn", "bd" } };
        static readonly string[] AIL_KEYS = { "poison", "burn" };
    }
}
