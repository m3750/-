using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Read only the two release inputs. No game DLL or original text is included in the distribution.
class ReadInputs {
    static void Main(string[] args) {
        if (args.Length != 3) throw new ArgumentException("stock DCM DLL, Korean DLL, output directory");
        var directory = Directory.CreateDirectory(args[2]).FullName;
        using (var host = ModuleDefinition.ReadModule(args[0])) {
            foreach (var view in host.Resources.OfType<EmbeddedResource>().Where(v=>v.Name.EndsWith(".xaml")))
                File.WriteAllBytes(Path.Combine(directory,Path.GetFileName(view.Name)),view.GetResourceData());
            using (var dst = File.CreateText(Path.Combine(directory,"literals.tsv"))) {
                foreach (var type in host.GetTypes())
                    foreach (var method in type.Methods.Where(m=>m.HasBody))
                        foreach (var instruction in method.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ldstr)) {
                            var text = ((string)instruction.Operand).Replace("\n","\\n").Replace("\r","\\r");
                            dst.WriteLine(type.FullName+"\t"+method.Name+"\t"+text);
                        }
            }
        }
        using (var translation = ModuleDefinition.ReadModule(args[1])) {
            var dictionary = translation.Resources.OfType<EmbeddedResource>().Single(r=>r.Name=="TranslationDictionary.104.xml");
            File.WriteAllBytes(Path.Combine(directory,dictionary.Name),dictionary.GetResourceData());
        }
    }
}
