using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

class Build486 {
    static void Main(string[] args) {
        using(var m = ModuleDefinition.ReadModule(args[0]))
        using(var donor = ModuleDefinition.ReadModule(args[1])) {
            var f = Merge.AddType(m, donor, "DCMKorean486.Messages").Methods.Single(x=>x.Name=="Format");
            m.Resources.Add(new EmbeddedResource("DCM486.messages.tsv",ManifestResourceAttributes.Private,File.ReadAllBytes(args[2])));
            foreach(var name in new[]{"Screen216.xml","TranslationDictionary.104.xml"}) {
                var old=m.Resources.Single(r=>r.Name==name);
                m.Resources[m.Resources.IndexOf(old)]=new EmbeddedResource(name,old.Attributes,File.ReadAllBytes(Path.Combine(args[3],name)));
            }
            foreach(var t in new[]{"Screen216","DisplayBridge"}) {
                var method=m.GetType("SONSSAM.SeaPower.Korean."+t).Methods.Single(x=>x.Name==(t=="Screen216"?"Display":"Translate"));
                if(!method.IsStatic || method.Parameters[0].ParameterType.FullName!="System.String")throw new InvalidDataException(t);
                var il=method.Body.GetILProcessor(); var start=method.Body.Instructions[0];
                il.InsertBefore(start, il.Create(OpCodes.Ldarg_0));il.InsertBefore(start, il.Create(OpCodes.Call,f));
                il.InsertBefore(start, il.Create(OpCodes.Starg,method.Parameters[0])); BranchSize.Normalize(method);
            }
            m.Write(args[4]);
        }
    }
}
