using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class ResearchRows {
    // A research ancestor can already be in service and therefore absent from a request list.
    // Add only explicitly named, installed, nationally eligible rows to the research dictionary.
    internal static void Install(ModuleDefinition host,string[] ids) {
        var fleet=host.GetType("SeaPower.UnitUnlock.FleetCatalog");
        var remember=fleet.Methods.Single(m=>m.Name=="RememberAvailable");
        var references=remember.Body.Instructions.Select(i=>i.Operand).OfType<MethodReference>().ToArray();
        var fields=remember.Body.Instructions.Select(i=>i.Operand).OfType<FieldReference>().ToArray();
        var find=references.First(m=>m.Name=="ForUnit");
        var fn=new MethodDefinition("AddInstalledResearchNode",MethodAttributes.Private|MethodAttributes.Static,host.TypeSystem.Void);
        foreach(var t in remember.Parameters.Take(3).Select(p=>p.ParameterType).Concat(new[]{host.TypeSystem.String,host.TypeSystem.Int32}))
            fn.Parameters.Add(new ParameterDefinition(t));
        fleet.Methods.Add(fn);
        var row=new VariableDefinition(find.ReturnType);fn.Body.Variables.Add(row);
        var owner=new VariableDefinition(host.TypeSystem.String);fn.Body.Variables.Add(owner);
        fn.Body.InitLocals=true;var il=fn.Body.GetILProcessor();var done=Instruction.Create(OpCodes.Ret);
        var nation=fields.First(f=>f.Name=="Nation");var allowMember=Instruction.Create(OpCodes.Ldarg_1);
        il.Emit(OpCodes.Ldarg_3);il.Emit(OpCodes.Call,find);il.Emit(OpCodes.Stloc,row);
        il.Emit(OpCodes.Ldloc,row);il.Emit(OpCodes.Brfalse,done);
        il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Call,references.First(m=>m.Name=="CaptainOwner"));il.Emit(OpCodes.Stloc,owner);
        il.Emit(OpCodes.Ldloc,owner);il.Emit(OpCodes.Brfalse,allowMember);
        il.Emit(OpCodes.Ldloc,owner);il.Emit(OpCodes.Ldloc,row);il.Emit(OpCodes.Ldfld,nation);
        il.Emit(OpCodes.Call,references.First(m=>m.Name=="op_Inequality"));il.Emit(OpCodes.Brtrue,done);
        il.Append(allowMember);il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Ldloc,row);il.Emit(OpCodes.Ldfld,nation);
        il.Emit(OpCodes.Call,references.First(m=>m.Name=="MemberNation"));il.Emit(OpCodes.Brfalse,done);
        il.Emit(OpCodes.Ldarg,fn.Parameters[4]);il.Emit(OpCodes.Ldloc,row);il.Emit(OpCodes.Ldfld,((TypeDefinition)find.ReturnType).Fields.Single(f=>f.Name=="LastYear"));
        il.Emit(OpCodes.Call,host.GetType("SeaPower.UnitUnlock.ResearchPolicy").Methods.Single(m=>m.Name=="EligibleYear"));il.Emit(OpCodes.Brfalse,done);
        il.Emit(OpCodes.Ldarg_3);il.Emit(OpCodes.Ldloc,row);il.Emit(OpCodes.Ldfld,nation);il.Emit(OpCodes.Ldarg,fn.Parameters[4]);
        il.Emit(OpCodes.Call,references.First(m=>m.Name=="WindowPrice"));il.Emit(OpCodes.Ldc_I4_0);il.Emit(OpCodes.Blt,done);
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldloc,row);il.Emit(OpCodes.Ldfld,nation);il.Emit(OpCodes.Ldstr,"\t");il.Emit(OpCodes.Ldarg_3);
        il.Emit(OpCodes.Call,references.First(m=>m.Name=="Concat"&&m.Parameters.Count==3));
        il.Emit(OpCodes.Ldloc,row);il.Emit(OpCodes.Callvirt,references.First(m=>m.Name=="set_Item"));il.Append(done);
        // This runs after validation of the scenario/year but before iteration over purchased units.
        var before=remember.Body.Instructions.Single(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name=="CaptainOwner").Next.Next;
        var processor=remember.Body.GetILProcessor();
        foreach(var id in ids.Distinct())foreach(var op in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Ldarg_2),Instruction.Create(OpCodes.Ldstr,id),Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Call,fn)})
            processor.InsertBefore(before,op);
    }
}
