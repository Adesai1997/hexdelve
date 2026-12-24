// The game state as plain objects, field for field as index.html keeps it (see SHAPE in tests/saves.js).
// Fields that JavaScript leaves out until they are set (Foe.El, Loot.Used, Item.W) are null or false here.
using System.Collections.Generic;

namespace Hexdelve.Core
{
    public abstract class Unit
    {
        public string Id;
        public int X, Y, Hp, Mhp, Arm;
        // Effects by name, as JavaScript keeps them: a key that is there with 0 is not the same as no key
        public Dictionary<string, int> St = new Dictionary<string, int>();

        public int S(string k) { int v; return St.TryGetValue(k, out v) ? v : 0; }
        public bool Has(string k) { return S(k) != 0; }
    }

    public class Hero : Unit
    {
        public string Owner, Name, Cls;
        public int Lvl, Pow, Mv, Ap, Mp, Due;
        public Dictionary<string, int> Cd = new Dictionary<string, int>();
        public bool Down;
        public List<string> Up = new List<string>();
        public List<string> Pick = new List<string>();
        public List<string> Items = new List<string>();
        public Dictionary<string, Item> Eq = new Dictionary<string, Item> { { "weapon", null }, { "armor", null }, { "trinket", null } };

        public Item EqAt(string slot) { Item it; return Eq.TryGetValue(slot, out it) ? it : null; }

        // h[k] for the stats that gear and upgrades bake in
        public int Flat(string k)
        {
            switch (k) { case "pow": return Pow; case "mhp": return Mhp; case "arm": return Arm; case "mv": return Mv; }
            return 0;
        }

        public void AddFlat(string k, int v)
        {
            switch (k) { case "pow": Pow += v; break; case "mhp": Mhp += v; break; case "arm": Arm += v; break; case "mv": Mv += v; break; }
        }
    }

    public class Foe : Unit
    {
        public string Kind;
        public int Dmg, G;
        public bool Awake;
        public string El; // null: not an elite
    }

    public class Loot
    {
        public string K; // chest, shrine or stairs
        public int X, Y;
        public bool Used;
    }

    public class Item
    {
        public string Id, Slot, Base, N, W; // W: weapon family, null for armor and trinkets
        public int Rar, Ilvl;
        public List<string> Af = new List<string>();
        public Dictionary<string, int> St = new Dictionary<string, int>();

        public int S(string k) { int v; return St.TryGetValue(k, out v) ? v : 0; }

        public Item Clone()
        {
            return new Item { Id = Id, Slot = Slot, Base = Base, N = N, W = W, Rar = Rar, Ilvl = Ilvl, Af = new List<string>(Af), St = new Dictionary<string, int>(St) };
        }
    }

    public class LogLine { public string T, K; }

    public class Fx { public int X, Y; public string S, C; }

    // The last chest opened: its roll number, the hero, the items, those worn at once and those left behind
    public class Found
    {
        public double N;
        public string H;
        public List<Item> Items = new List<Item>();
        public List<string> Eq = new List<string>();
        public List<string> Lost = new List<string>();
    }

    public class State
    {
        public double V = Rules.SAVEV;
        public string Code, By, Phase = "lobby", Mode = "explore", Seen = "", Tf = "";
        public double Created;
        public long Seed = 1;
        public int Floor = 1, Round, Rev, Rc, Vault = -1, Haven = -1, Fc;
        public List<Hero> Heroes = new List<Hero>();
        public List<Foe> Foes = new List<Foe>();
        public List<Loot> Loot = new List<Loot>();
        public Dictionary<string, bool> Ready = new Dictionary<string, bool>();
        public List<LogLine> Log = new List<LogLine>();
        public List<Fx> Fx = new List<Fx>();
        public List<Item> Bag = new List<Item>();
        public Found Found;
        public List<int> Traps = new List<int>();
        public long? Lseed, Useed;
        public double At, F; // online: time of the last action, lease number of the last write
        public List<string> Did = new List<string>();
        public Dictionary<string, bool> Away = new Dictionary<string, bool>();
        public bool Solo; // put on by the page for a solo game. Saved, but dropped on load (see StateJson.FromTree)

        // JavaScript keys a missing player id as "null"
        public static string Key(string uid) { return uid ?? "null"; }
        public bool IsReady(string uid) { bool v; return Ready.TryGetValue(Key(uid), out v) && v; }
        public bool IsAway(string uid) { bool v; return Away.TryGetValue(Key(uid), out v) && v; }
    }

    // One action, as a page sends it. Anything may be missing, so every field can be null
    public class GameAction
    {
        public string T, Cls, Name, Id, O, H, S, Slot, Of, K;
        public int? X, Y;
        public double? R, Fc, Rev, Now;
    }

    // What a skill would do to a foe (preview in index.html)
    public class Preview
    {
        public int D, B, Flank, Crit, Max;
        public bool Sure;
        public string Kills; // yes, crit or ""
    }

    public class HitInfo { public string Id, N; public int D; public bool Down; }

    // One foe's turn, played or foretold (foeTurn and intent in index.html)
    public class FoeTurn
    {
        public string K = "none";
        public int Calls;
        public List<HitInfo> Hits = new List<HitInfo>();
        public string AtId, AtN; // the hero it went for
        public int? Rune;
        public string Who, W;
        public int N;
        public int X, Y; // where it ends up (intent only)
    }

    public class Threat { public List<int> Go = new List<int>(), Hit = new List<int>(); }

    public class PathResult { public int[] D, P; }

    public class FoeStepResult { public int[] D; public List<int> Q, Runes; public bool Bold; }
}
