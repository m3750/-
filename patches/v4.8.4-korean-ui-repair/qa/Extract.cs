using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
class Extract {
    static void Main(string[] args) {
        using(var host=ModuleDefinition.ReadModule(args[0])){
            foreach(var type in new[]{"SeaPower.UnitUnlock.Economy","SeaPower.UnitUnlock.FleetCatalog"}){
                var method=type.EndsWith("Economy")?"InitProjects":"InstallFleet";
                foreach(var i in host.GetType(type).Methods.Single(m=>m.Name==method).Body.Instructions.Where(i=>i.OpCode==OpCodes.Ldstr && ((string)i.Operand).StartsWith("TVq"))){
                    byte[] bytes=Convert.FromBase64String((string)i.Operand);
                    using(var module=ModuleDefinition.ReadModule(new MemoryStream(bytes))){
                        if(module.GetType("DCMKorean483.Captions")!=null)
                            File.WriteAllBytes(Path.Combine(args[1],method+".dll"),bytes);
                    }
                }
            }
        }
    }
}
