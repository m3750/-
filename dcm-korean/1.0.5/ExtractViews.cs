using System.IO;
using System.Linq;
using Mono.Cecil;
class ExtractViews {
    static void Main(string[] args) {
        using (var m = ModuleDefinition.ReadModule(args[0])) {
            foreach (var view in m.Resources.OfType<EmbeddedResource>().Where(r => r.Name.EndsWith(".xaml")))
                File.WriteAllBytes(Path.Combine(args[1], Path.GetFileName(view.Name)), view.GetResourceData());
        }
    }
}
