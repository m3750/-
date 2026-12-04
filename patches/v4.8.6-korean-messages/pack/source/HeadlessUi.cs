using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
class HeadlessUi {
    // The harness can't create Noesis native brushes. This isolated copy omits only
    // procurement color initialization, preserving the shipped order-command methods.
    static void Main(string[] a) {
        var resolver=new DefaultAssemblyResolver();
        foreach(var dir in Environment.GetEnvironmentVariable("MONO_PATH").Split(System.IO.Path.PathSeparator))resolver.AddSearchDirectory(dir);
        using(var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{AssemblyResolver=resolver})) {
            var ctor=m.GetType("DynamicCampaignMod.UI.Strategy.ProcurementViewModel").Methods.Single(x=>x.Name==".cctor");
            var fields=ctor.Body.Instructions.Where(i=>i.OpCode==OpCodes.Stsfld).Select(i=>((FieldReference)i.Operand).FieldType.Name);
            if(!fields.All(f=>f=="SolidColorBrush" || f=="Brush"))throw new Exception("Non-brush initialization");
            ctor.Body.Instructions.Clear();ctor.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));m.Write(a[1]);
        }
    }
}
