using System;
using System.IO;
using System.Linq;
using Mono.Cecil;

class Extract {
    static void Main(string[] args) {
        Directory.CreateDirectory(args[1]);
        using (var module = ModuleDefinition.ReadModule(args[0])) {
            foreach (var resource in module.Resources.OfType<EmbeddedResource>()) {
                if (resource.Name == "bindings.tsv" || resource.Name == "catalog.tsv" || resource.Name == "story.tsv")
                    File.WriteAllBytes(Path.Combine(args[1], resource.Name), resource.GetResourceData());
            }
        }
    }
}
