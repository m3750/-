using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;

namespace DCMKorean486 {
public static class Messages {
    static readonly List<string> needles = new List<string>();
    static readonly List<Regex> patterns = new List<Regex>();
    static readonly List<string> translations = new List<string>();
    static readonly Dictionary<string,string> cache = new Dictionary<string,string>();
    static Messages() {
        using(var reader = new StreamReader(typeof(Messages).Assembly.GetManifestResourceStream("DCM486.messages.tsv"))) {
            string line;
            while ((line = reader.ReadLine()) != null) {
                if(line.Length == 0) continue;
                var parts = line.Split('\t');
                if(parts.Length != 3) throw new InvalidDataException(line);
                needles.Add(parts[0]);
                patterns.Add(new Regex(parts[1], RegexOptions.IgnoreCase | RegexOptions.CultureInvariant,
                    TimeSpan.FromMilliseconds(40)));
                translations.Add(parts[2]);
            }
        }
    }
    public static string Format(string value) {
        if(string.IsNullOrEmpty(value) || value.Length > 32768 || !HasLatin(value)) return value;
        string current;
        lock(cache) { if(cache.TryGetValue(value,out current)) return current; }
        current = value;
        for(int i=0;i<patterns.Count;i++) {
            if(current.IndexOf(needles[i],StringComparison.OrdinalIgnoreCase)<0) continue;
            try { current=patterns[i].Replace(current, translations[i]); }
            catch(RegexMatchTimeoutException) { continue; }
        }
        lock(cache) { if(cache.Count>=2048) cache.Clear(); cache[value]=current; }
        return current;
    }
    static bool HasLatin(string text) {
        foreach(char c in text) if((c>='A'&&c<='Z')||(c>='a'&&c<='z')) return true;
        return false;
    }
}}
