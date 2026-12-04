using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Mono.Cecil;

// Extend only the existing, final Korean display pass in the 4.8.4 overlay.
class Captions485 {
    static void Main(string[] args) {
        using (var module = ModuleDefinition.ReadModule(args[0])) {
            var old = module.Resources.OfType<EmbeddedResource>().Single(r => r.Name == "DCM483.display.tsv");
            string existing = Encoding.UTF8.GetString(old.GetResourceData()).TrimEnd('\r', '\n');
            var keys = new HashSet<string>(existing.Split('\n').Select(s => s.Split('\t')[0]));
            var lines = new List<string> { existing };
            foreach (var line in File.ReadAllLines(args[1])) {
                var pair = line.Split('\t');
                if (pair.Length != 2 || pair.Any(string.IsNullOrWhiteSpace)) throw new InvalidDataException(line);
                if (keys.Add(pair[0])) lines.Add(line);
            }
            module.Resources[module.Resources.IndexOf(old)] = new EmbeddedResource(old.Name, old.Attributes,
                Encoding.UTF8.GetBytes(string.Join("\n", lines.ToArray()) + "\n"));
            module.Write(args[2]);
        }
    }
}
