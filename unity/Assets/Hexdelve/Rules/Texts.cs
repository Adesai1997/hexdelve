// The lines the page shows about units, foes' intents and skill previews, worded as in index.html
using System.Collections.Generic;
using System.Linq;

namespace Hexdelve.Rules
{
    public static partial class Rules
    {
        public static List<string> Effects(Unit u)
        {
            var o = new List<string>();
            if (u.Has("stun")) o.Add("Stunned: loses its next " + (u.S("stun") > 1 ? TurnsN(u.S("stun")) : "turn") + ".");
            if (u.Has("root")) o.Add("Rooted: can\u2019t move for " + TurnsN(u.S("root")) + ".");
            if (u.Has("poison")) o.Add("Poisoned: " + u.S("pd") + " damage a turn, " + TurnsN(u.S("poison")) + " left.");
            if (u.Has("burn")) o.Add("On fire: " + u.S("bd") + " damage a turn, " + TurnsN(u.S("burn")) + " left.");
            if (u.Has("vuln")) o.Add("Doomed: takes 50% more damage from hits, " + TurnsN(u.S("vuln")) + " left.");
            if (u.Has("guard")) o.Add("Guarding: +2 armor this round.");
            if (u.Has("taunt")) o.Add("Taunting: foes within 5 go for this hero this round.");
            return o;
        }

        public static string IntentTxt(State S, Foe f)
        {
            var o = Intent(S, f); bool far = o.X != f.X || o.Y != f.Y; string n = o.AtN; string call = o.Calls != 0 ? "Likely to call up servants. " : "";
            string burst = f.El == "explosive" ? ", and to burst" : "";
            // Why it waits or cannot come closer stays unsaid, as the reason may be a foe out of sight
            switch (o.K)
            {
                case "asleep": return "Asleep. It has not noticed you.";
                case "rest": return "Likely to lose track of you and settle down.";
                case "poison": return "Likely to die of poison before it acts" + burst + ".";
                case "stun": return "Stunned, so it loses its coming turn.";
                case "blast": return "Likely to be caught in a blast before it acts" + burst + ".";
                case "mend":
                    {
                        var w = S.Foes.FirstOrDefault(x => x.Id == o.W);
                        return "Likely to mend " + (w != null && Vis(S).Contains(I(w.X, w.Y)) ? o.Who : "a foe out of sight") + " for " + o.N + ".";
                    }
                case "go":
                    {
                        bool rune = o.Rune != null && o.Rune.Value != 0;
                        if (o.Hits.Count == 0)
                            return call + (f.Has("root") ? "Likely to stay put: it is rooted and can\u2019t reach " + n + "."
                                : far ? "Likely to " + (rune ? "cross a rune for " + o.Rune + " damage" : "move towards " + n) + ", but can\u2019t attack this turn."
                                : "Likely to wait: it can\u2019t get any closer to " + n + ".");
                        var dn = o.Hits.Where(x => x.Down).ToList(); var ail = FO[f.Kind].Ail;
                        return call + "Likely to " + (rune ? "cross a rune for " + o.Rune + " damage and attack" : far ? "come and attack" : "attack") + " "
                            + ListN(o.Hits.Select(x => x.N + " for " + x.D).ToList()) + " damage"
                            + (ail != null && dn.Count < o.Hits.Count ? ail == "burn" ? " and set them on fire" : " and poison them" : "") + "."
                            + (dn.Count > 0 ? " That would bring down " + ListN(dn.Select(x => x.N).ToList()) + "." : "");
                    }
            }
            return "Likely to wait.";
        }

        // n: what the line starts with, the skill's name by default
        public static string PreviewTxt(State S, Hero h, string id, Foe f, (int x, int y)? a = null, string n = null)
        {
            var p = PreviewOf(S, h, id, f, a); if (p == null) return "";
            var why = new List<string>();
            if (p.Flank != 0) why.Add("flank +" + p.Flank);
            if (f.Arm != 0) why.Add("armor -" + f.Arm);
            if (f.Has("vuln")) why.Add("doom +50%");
            if (p.Sure) why.Add("crit 100%");
            if (p.B != 0) why.Add("with a burst");
            string w = string.Join(", ", why);
            string s = (string.IsNullOrEmpty(n) ? SK[id].N : n) + ": " + p.D + " damage" + (w.Length > 0 ? " (" + w + ")" : "")
                + (p.Crit != 0 && !p.Sure ? ", or " + p.Max + " with a crit (" + p.Crit + "% chance)" : "") + ". "
                + (p.Kills == "yes" ? "That kills it." : (p.Kills != "" ? "A crit would kill it. " : "") + "Leaves it at " + Js.Num(f.Hp - p.D) + " HP.");
            if (p.Kills != "" && f.El == "explosive")
            {
                var by = Live(S).Where(o => Hd(o.X, o.Y, f.X, f.Y) == 1).ToList(); string then = p.Kills == "crit" ? "Its burst would then" : "Its burst would";
                s += by.Count > 0 ? " " + then + " hit " + ListN(by.Select(o => o.Name + " for " + HeroTakes(o, Blast(f))).ToList()) + "." : " " + then + " reach no hero.";
            }
            return s;
        }
    }
}
