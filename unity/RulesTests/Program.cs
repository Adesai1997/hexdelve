// Checks the C# rules against what the JavaScript rules did (fixtures from make_fixtures.js): maps, items, and every step of bot-played runs.
// Usage: dotnet run -- <fixtures dir>   Exits non-zero on the first difference in each part, and writes the C# state there for comparing.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Hexdelve.Rules;

static class Program
{
    static int failures;

    static int Main(string[] args)
    {
        string dir = args.Length > 0 ? args[0] : "fixtures";
        // A language whose minus sign and decimal comma differ from JavaScript's, so no number in a text may depend on the player's settings
        CultureInfo.DefaultThreadCurrentCulture = CultureInfo.CurrentCulture = new CultureInfo("sv-SE");
        Console.WriteLine($"culture {CultureInfo.CurrentCulture.Name}: {(-3).ToString()} {(1.5).ToString()}");
        int ids = 0;
        Rules.NewId = () => Convert36(++ids).PadLeft(7, '0');
        Maps(dir); Items(dir);
        int steps = 0, uis = 0, runs = 0;
        foreach (var f in Directory.GetFiles(dir, "run*.jsonl").OrderBy(x => x, StringComparer.Ordinal)) { var r = Run(f, () => ids, n => ids = n); steps += r.Item1; uis += r.Item2; runs++; }
        Console.WriteLine($"runs: {runs} runs, {steps} steps and {uis} page checks match");
        if (failures > 0) { Console.WriteLine($"FAIL: {failures} part(s) differ"); return 1; }
        Console.WriteLine("PASS: the C# rules do what the JavaScript rules do");
        return 0;
    }

    static string Convert36(int n) { const string a = "0123456789abcdefghijklmnopqrstuvwxyz"; var s = ""; do { s = a[n % 36] + s; n /= 36; } while (n > 0); return s; }

    static string Hash(string s)
    {
        using (var h = SHA256.Create()) return string.Concat(h.ComputeHash(Encoding.UTF8.GetBytes(s)).Take(8).Select(b => b.ToString("x2")));
    }

    static IEnumerable<Dictionary<string, object>> Lines(string file) { foreach (var l in File.ReadLines(file)) if (l.Length > 0) yield return (Dictionary<string, object>)Json.Parse(l); }
    static string Str(Dictionary<string, object> o, string k) { object v; return o != null && o.TryGetValue(k, out v) ? v as string : null; }
    static double? Num(Dictionary<string, object> o, string k) { object v; return o != null && o.TryGetValue(k, out v) && v is double ? (double?)(double)v : null; }

    static void Fail(string what) { Console.WriteLine("DIFF " + what); failures++; }

    static void Maps(string dir)
    {
        int n = 0;
        foreach (var o in Lines(Path.Combine(dir, "maps.jsonl")))
        {
            long seed = (long)Num(o, "seed").Value; int f = (int)Num(o, "f").Value; var m = Rules.GetMap(seed, f);
            var traps = Rules.LayTraps(m, Rules.Rng((double)seed * 17 + f * 977));
            var tree = new Dictionary<string, object>
            {
                { "t", string.Concat(m.T.Select(b => b.ToString(CultureInfo.InvariantCulture))) },
                { "rooms", m.Rooms.Select(r => (object)new Dictionary<string, object> { { "x", (double)r.X }, { "y", (double)r.Y }, { "r", (double)r.R }, { "cells", r.Cells.Select(c => (object)new List<object> { (double)c.x, (double)c.y }).ToList() } }).ToList() },
                { "end", (double)m.End }, { "traps", traps.Select(t => (object)(double)t).ToList() },
            };
            if (Hash(Json.Write(tree, true)) != Str(o, "h")) { Fail($"map seed {seed} floor {f}"); return; }
            n++;
        }
        Console.WriteLine($"maps: {n} floors match");
    }

    static void Items(string dir)
    {
        int n = 0;
        foreach (var o in Lines(Path.Combine(dir, "items.jsonl")))
        {
            var op = (Dictionary<string, object>)o["o"];
            var opts = new ItemOpts { Id = Str(op, "id"), Slot = Str(op, "slot"), Cls = Str(op, "cls"), Q = (int)(Num(op, "q") ?? 0), Min = (int)(Num(op, "min") ?? 0) };
            var it = Rules.GenItem(Rules.Rng(Num(o, "seed").Value), (int)Num(o, "l").Value, opts);
            var got = Json.Write(StateJson.ItemTree(it), true);
            if (got != Str(o, "it")) { Fail($"item {Json.Write(op)}\n  js {Str(o, "it")}\n  c# {got}"); return; }
            n++;
        }
        Console.WriteLine($"items: {n} items match");
    }

    static GameAction Act(Dictionary<string, object> a)
    {
        Func<string, int?> i = k => { var v = Num(a, k); return v != null && v.Value == Math.Floor(v.Value) ? (int?)(int)v.Value : null; };
        return new GameAction
        {
            T = Str(a, "t"), Cls = Str(a, "cls"), Name = Str(a, "name"), Id = Str(a, "id"), O = Str(a, "o"), H = Str(a, "h"), S = Str(a, "s"), Slot = Str(a, "slot"), Of = Str(a, "of"), K = Str(a, "k"),
            X = i("x"), Y = i("y"), R = Num(a, "r"), Fc = Num(a, "fc"), Rev = Num(a, "rev"), Now = Num(a, "now"),
        };
    }

    // What the page would show, built exactly as ui() in make_fixtures.js
    static string Ui(State S, Func<int> idGet, Action<int> idSet)
    {
        int n0 = idGet(); var o = new List<string>();
        foreach (var f in S.Foes)
        {
            o.Add("it " + f.Id + " " + Rules.IntentTxt(S, f));
            if (f.Awake) { var t = Rules.ThreatOf(S, f); o.Add("th " + string.Join(",", t.Go) + "|" + string.Join(",", t.Hit)); }
            o.Add("ef " + string.Join(" ", Rules.Effects(f)));
        }
        foreach (var h in S.Heroes)
        {
            o.Add($"hero {h.Id} sight {Rules.Sight(h)} rh {Rules.RuneHit(S, h)} cs {(Rules.CanStill(S, h) ? 1 : 0)} ef {string.Join(" ", Rules.Effects(h))}");
            foreach (var id in Rules.CL[h.Cls].Sk.Concat(new[] { "revive" }))
            {
                o.Add($"sk {id} {Rules.SkTxt(h, id)} u{(Rules.Useful(S, h, id) ? 1 : 0)} ok{(Rules.SkillOk(S, h, id) ? 1 : 0)}");
                foreach (var f in S.Foes) { var a = Rules.AimAt(S, h, id, f); o.Add("aim " + (a != null ? a.Value.x + "," + a.Value.y : "-") + " " + Rules.PreviewTxt(S, h, id, f, a)); }
            }
            foreach (var u in Rules.UPGRADES) if (Rules.UpHas(h, u.Id)) o.Add($"up {u.Id} {Rules.UpTxt(h, u.Id)} {Rules.UpGain(u.Id)} v{(Rules.UpVoid(h, u.Id) ? 1 : 0)}");
        }
        idSet(n0);
        return string.Join("\n", o);
    }

    static Tuple<int, int> Run(string file, Func<int> idGet, Action<int> idSet)
    {
        string name = Path.GetFileNameWithoutExtension(file); State S = null; int steps = 0, uis = 0;
        foreach (var rec in Lines(file))
        {
            object init;
            if (rec.TryGetValue("init", out init)) { S = StateJson.FromTree((Dictionary<string, object>)Json.Parse((string)init)); idSet(0); continue; }
            int step = (int)Num(rec, "step").Value; var seed = Num(rec, "seed");
            if (seed != null) Rules.NextSeed = () => (long)seed.Value;
            var a = (Dictionary<string, object>)rec["a"];
            bool ok;
            try { ok = Rules.Apply(S, Str(rec, "u"), Act(a)); }
            catch (Exception e) { Fail($"{name} step {step} {Json.Write(a)}: {e}"); return Tuple.Create(steps, uis); }
            string canon = StateJson.Write(S, true);
            if (ok != (bool)rec["ok"] || Hash(canon) != Str(rec, "h"))
            {
                string at = Path.Combine(Path.GetDirectoryName(file), $"{name}-step{step}-csharp.json");
                File.WriteAllText(at, canon);
                Fail($"{name} step {step} {Json.Write(a)}: ok js {rec["ok"]} c# {ok}. C# state in {at}; JS state: node make_fixtures.js --dump {name.Substring(3).TrimStart('0').PadLeft(1, '0')} {step}");
                return Tuple.Create(steps, uis);
            }
            steps++;
            string ui = Str(rec, "ui");
            if (ui != null)
            {
                string got = Ui(S, idGet, idSet);
                if (Hash(got) != ui)
                {
                    string at = Path.Combine(Path.GetDirectoryName(file), $"{name}-step{step}-ui-csharp.txt"); File.WriteAllText(at, got);
                    Fail($"{name} step {step}: the page texts differ. C# texts in {at}"); return Tuple.Create(steps, uis);
                }
                uis++;
            }
        }
        return Tuple.Create(steps, uis);
    }
}
