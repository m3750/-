using System;
using System.IO;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace DCMKorean483 {
public static class Captions {
    static readonly Dictionary<string,string> terms = new Dictionary<string,string>(StringComparer.Ordinal);
    static readonly Regex pattern;

    static Captions() {
        var keys = new List<string>();
        using (var data = typeof(Captions).Assembly.GetManifestResourceStream("DCM483.display.tsv"))
        using (var reader = new StreamReader(data, System.Text.Encoding.UTF8)) {
            string line;
            while ((line = reader.ReadLine()) != null) {
                var fields = line.Split('\t');
                if (fields.Length != 2 || fields[0].Length == 0) continue;
                terms.Add(fields[0], fields[1]);
                keys.Add(fields[0]);
            }
        }
        keys.Sort(LongestFirst);
        for (int i = 0; i < keys.Count; i++) keys[i] = Regex.Escape(keys[i]);
        pattern = new Regex(@"(?<![A-Za-z0-9_])(?:" + String.Join("|", keys.ToArray()) + @")(?![A-Za-z0-9_])", RegexOptions.CultureInvariant);
    }
    static int LongestFirst(string a,string b) { return b.Length.CompareTo(a.Length); }
    static string Replace(Match match) { return terms[match.Value]; }

    public static string Display(string value) {
        if (String.IsNullOrEmpty(value)) return value;
        return pattern.Replace(value, Replace);
    }
}}
