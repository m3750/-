using System;
using System.IO;
using System.Reflection;
using System.Runtime.Serialization;
class SearchCheck {
    const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
    static void Main(string[] args) {
        var game = Assembly.LoadFrom(args[0]);
        var entry = game.GetType("SeaPower.MuseumObjectEntry", true);
        var basis = game.GetType("SeaPower.MuseumEntry", true);
        var tree = game.GetType("SeapowerUI.ViewModels.UnitTreeBrowserViewModel", true);
        var matches = tree.GetMethod("MatchesTextSearch", flags | BindingFlags.Static);
        var instance = matches.IsStatic ? null : FormatterServices.GetUninitializedObject(tree);
        var ship = FormatterServices.GetUninitializedObject(entry);
        var name = basis.GetMethod("set_DisplayName", flags);
        var cls = entry.GetMethod("set_DisplayClassName", flags);
        int hits = 0;
        foreach (var line in File.ReadAllLines(args[1])) {
            var fields = line.Split('\t');
            name.Invoke(ship, new object[] { fields[0] });
            cls.Invoke(ship, new object[] { fields[1] });
            for (int i = 2; i < fields.Length; ++i) {
                if (!(bool)matches.Invoke(instance, new object[] { ship, fields[i].ToLowerInvariant(), true }))
                    throw new Exception("Miss: " + fields[0]);
                hits++;
            }
        }
        Console.WriteLine("Game MatchesTextSearch passed: " + hits);
    }
}
