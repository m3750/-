using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
using FA=Mono.Cecil.FieldAttributes;
using MA=Mono.Cecil.MethodAttributes;
internal static class Rush {
    public static void Add(ModuleDefinition m) {
        var board=m.GetType("DCM90s.Projects.Board");
        var work=m.GetType("DCM90s.Projects.Work");
        Func<string,MethodDefinition> method=n=>board.Methods.Single(x=>x.Name==n);
        var rush=new FieldDefinition("fastResearch",FA.Private,m.TypeSystem.Boolean);
        var active=new FieldDefinition("fastResearchBoard",FA.Private|FA.Static,m.ImportReference(typeof(WeakReference)));
        board.Fields.Add(rush);board.Fields.Add(active);
        var flags=MA.Public|MA.HideBySig|MA.SpecialName;
        var get=new MethodDefinition("get_Rush",flags,m.TypeSystem.Boolean);board.Methods.Add(get);
        var il=get.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldfld,rush);il.Emit(OpCodes.Ret);
        var set=new MethodDefinition("set_Rush",flags,m.TypeSystem.Void);
        set.Parameters.Add(new ParameterDefinition(m.TypeSystem.Boolean));board.Methods.Add(set);
        board.Properties.Add(new PropertyDefinition("Rush",PropertyAttributes.None,m.TypeSystem.Boolean){GetMethod=get,SetMethod=set});
        il=set.Body.GetILProcessor();
        var done=Instruction.Create(OpCodes.Ret);
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldfld,rush);il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Beq,done);
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Stfld,rush);
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Newobj,m.ImportReference(typeof(WeakReference).GetConstructor(new[]{typeof(object)})));il.Emit(OpCodes.Stsfld,active);
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Call,method("Refresh"));il.Append(done);
        var ctor=method(".ctor");var first=ctor.Body.Instructions[0];
        ctor.Body.GetILProcessor().InsertBefore(first,Instruction.Create(OpCodes.Ldnull));
        ctor.Body.GetILProcessor().InsertBefore(first,Instruction.Create(OpCodes.Stsfld,active));
        var fee=work.Methods.Single(x=>x.Name=="Fee");var days=work.Methods.Single(x=>x.Name=="Days");
        var calc=new MethodDefinition("AdjustResearchQuote",MA.Static|MA.Assembly,m.TypeSystem.Int32);
        board.Methods.Add(calc);
        foreach(var type in new[]{m.TypeSystem.Int32,m.TypeSystem.Object,m.TypeSystem.String,fee.Parameters[2].ParameterType,m.TypeSystem.Boolean})
            calc.Parameters.Add(new ParameterDefinition(type));
        calc.Body.InitLocals=true;var local=new VariableDefinition(board);calc.Body.Variables.Add(local);
        il=calc.Body.GetILProcessor();var plain=Instruction.Create(OpCodes.Ldarg_0);
        il.Emit(OpCodes.Ldsfld,active);il.Emit(OpCodes.Brfalse,plain);
        il.Emit(OpCodes.Ldsfld,active);il.Emit(OpCodes.Callvirt,m.ImportReference(typeof(WeakReference).GetProperty("Target").GetGetMethod()));il.Emit(OpCodes.Isinst,board);il.Emit(OpCodes.Stloc,local);
        il.Emit(OpCodes.Ldloc,local);il.Emit(OpCodes.Brfalse,plain);il.Emit(OpCodes.Ldloc,local);il.Emit(OpCodes.Ldfld,rush);il.Emit(OpCodes.Brfalse,plain);
        il.Emit(OpCodes.Ldloc,local);il.Emit(OpCodes.Call,method("get_State"));il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Bne_Un,plain);
        var equals=m.ImportReference(typeof(string).GetMethod("op_Equality",new[]{typeof(string),typeof(string)}));
        il.Emit(OpCodes.Ldloc,local);il.Emit(OpCodes.Call,method("get_Side"));il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Call,equals);il.Emit(OpCodes.Brfalse,plain);
        il.Emit(OpCodes.Ldloc,local);il.Emit(OpCodes.Ldfld,board.Fields.Single(f=>f.Name=="picked"));
        if(!method("Id").IsStatic)il.Emit(OpCodes.Ldloc,local);
        il.Emit(OpCodes.Ldarg_3);il.Emit(OpCodes.Call,method("Id"));il.Emit(OpCodes.Call,equals);il.Emit(OpCodes.Brfalse,plain);
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldc_I4_0);il.Emit(OpCodes.Ble,plain);
        var charge=Instruction.Create(OpCodes.Ldarg_0);
        il.Emit(OpCodes.Ldarg,calc.Parameters[4]);il.Emit(OpCodes.Brfalse,charge);
        // ceil(n/2), computed without overflow
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldc_I4_2);il.Emit(OpCodes.Div);il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldc_I4_1);il.Emit(OpCodes.And);il.Emit(OpCodes.Add);il.Emit(OpCodes.Ret);
        il.Append(charge);il.Emit(OpCodes.Conv_I8);il.Emit(OpCodes.Ldc_I4_3);il.Emit(OpCodes.Conv_I8);il.Emit(OpCodes.Mul);il.Emit(OpCodes.Ldc_I4_1);il.Emit(OpCodes.Conv_I8);il.Emit(OpCodes.Add);il.Emit(OpCodes.Ldc_I4_2);il.Emit(OpCodes.Conv_I8);il.Emit(OpCodes.Div);
        il.Emit(OpCodes.Ldc_I4,int.MaxValue);il.Emit(OpCodes.Conv_I8);il.Emit(OpCodes.Call,m.ImportReference(typeof(Math).GetMethod("Min",new[]{typeof(long),typeof(long)})));il.Emit(OpCodes.Conv_I4);il.Emit(OpCodes.Ret);
        il.Append(plain);il.Emit(OpCodes.Ret);
        foreach(var f in new[]{fee,days}){
            var ret=f.Body.Instructions.Single(i=>i.OpCode==OpCodes.Ret);ret.OpCode=OpCodes.Ldarg_0;
            il=f.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Ldarg_2);il.Emit(f==days?OpCodes.Ldc_I4_1:OpCodes.Ldc_I4_0);il.Emit(OpCodes.Call,calc);il.Emit(OpCodes.Ret);
        }
    }
}
