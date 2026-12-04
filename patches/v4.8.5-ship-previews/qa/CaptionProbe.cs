using System;
using System.IO;
using System.Reflection;
class CaptionProbe {
    static void Main(string[] args) {
        Assembly.LoadFrom(args[0]);
        var type = Assembly.LoadFrom(args[1]).GetType("SONSSAM.SeaPower.Korean.Screen216", true);
        var method = type.GetMethod("Display", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
        foreach (var row in new[] {
            new[]{"Missile Cruiser (CG) · 9,600톤 · 19노트", "미사일 순양함 (CG) · 9,600톤 · 19노트"},
            new[]{"Ballistic Missile 잠수함 (SSBN) · 18,750톤", "탄도미사일 잠수함 (SSBN) · 18,750톤"},
            new[]{"Ballistic Missile Submarine (SSBN)", "탄도미사일 잠수함 (SSBN)"},
            new[]{"Patrol Submarine", "초계잠수함"}, new[]{"Patrol submarine", "초계잠수함"},
            new[]{"Diesel-electric attack submarine", "디젤 전기 추진 공격잠수함"},
            new[]{"Diesel-Electric Attack Submarine", "디젤 전기 추진 공격잠수함"},
            new[]{"Midget Submarine", "소형 잠수함"}, new[]{"d9_Missile Cruiser_x","d9_Missile Cruiser_x"}
        }) {
            string result = (string)method.Invoke(null, new object[]{row[0]});
            Console.WriteLine(row[0] + " => " + result);
            if (args.Length == 2 && result != row[1]) throw new InvalidDataException(result);
        }
    }
}
