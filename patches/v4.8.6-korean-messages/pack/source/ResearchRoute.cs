using System;
using System.IO;
using System.Linq;
using System.Reflection;
using Mono.Cecil;
using Mono.Cecil.Cil;

// The procurement button always invokes OrderSelected. AskSelected is nested
// inside that method only in captain mode and has its own career prefix.
class ResearchRoute {
    static void Main(string[] args) {
        using (var host=ModuleDefinition.ReadModule(args[0])) {
            var shop=host.GetType("SeaPower.UnitUnlock.ShopUi");
            var prefix=shop.Methods.Single(m=>m.Name=="OrderPrefix");
            var asks=shop.Fields.Single(f=>f.Name=="fAsks");
            var first=prefix.Body.Instructions[0];
            var dispatch=first.Operand as FieldReference;
            if(first.OpCode!=OpCodes.Ldsfld || dispatch==null || dispatch.Name!="Navigate482")throw new InvalidDataException("Unexpected procurement prefix");
            var code=prefix.Body.GetILProcessor();
            foreach(var op in new[]{
                code.Create(OpCodes.Ldsfld,asks),
                code.Create(OpCodes.Ldarg_0),
                code.Create(OpCodes.Callvirt,host.ImportReference(typeof(FieldInfo).GetMethod("GetValue",new[]{typeof(object)}))),
                code.Create(OpCodes.Unbox_Any,host.TypeSystem.Boolean),
                code.Create(OpCodes.Brfalse,first),
                code.Create(OpCodes.Ldc_I4_1),code.Create(OpCodes.Ret)
            })code.InsertBefore(first,op);
            host.Write(args[1]);
        }
    }
}
