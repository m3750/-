using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class TextRoute {
    internal static void Install(ModuleDefinition host, ModuleDefinition noesis) {
        var session=host.GetType("SeaPower.UnitUnlock.CampaignOpening").NestedTypes.Single(t=>t.Name=="Session");
        var kd=session.Methods.Single(m=>m.Name=="KeyDown");
        var repeat=new FieldDefinition("repeatOpeningText",FieldAttributes.Private,host.TypeSystem.Boolean);
        session.Fields.Add(repeat);
        var repeatGet=(MethodReference)kd.Body.Instructions.Single(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name=="get_IsRepeat").Operand;
        var il=kd.Body.GetILProcessor(); var first=kd.Body.Instructions.First();
        foreach(var item in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_2),Instruction.Create(OpCodes.Callvirt,repeatGet),Instruction.Create(OpCodes.Stfld,repeat)})
            il.InsertBefore(first,item);
        foreach(var m in session.Methods.Where(x=>x.Name=="KeyUp" || x.Name=="FocusLost")){
            var p=m.Body.GetILProcessor();var f=m.Body.Instructions.First();
            foreach(var item in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Stfld,repeat)}) p.InsertBefore(f,item);
        }
        var evt=noesis.GetType("Noesis.UIElement").Events.Single(e=>e.Name=="PreviewTextInput");
        var handler=evt.EventType.Resolve();
        var text=new MethodDefinition("SkipOpeningText",MethodAttributes.Private,host.TypeSystem.Void);
        session.Methods.Add(text);
        foreach(var par in handler.Methods.Single(m=>m.Name=="Invoke").Parameters)
            text.Parameters.Add(new ParameterDefinition(host.ImportReference(par.ParameterType)));
        il=text.Body.GetILProcessor();var done=Instruction.Create(OpCodes.Ret);
        var frame=session.Methods.Single(m=>m.Name=="Frame");
        var methods=frame.Body.Instructions.Where(i=>i.Operand is MethodReference)
            .Select(i=>(MethodReference)i.Operand).ToList();
        var elapsed=methods.First(m=>m.Name=="get_Elapsed"); var ts=new VariableDefinition(elapsed.ReturnType);text.Body.Variables.Add(ts);text.Body.InitLocals=true;
        il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Ldc_I4_1);
        il.Emit(OpCodes.Callvirt,(MethodReference)kd.Body.Instructions.Single(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name=="set_Handled").Operand);
        foreach(var field in new[]{repeat,session.Fields.Single(f=>f.Name=="finishing")}) {
            il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldfld,field);il.Emit(OpCodes.Brtrue,done);
        }
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldfld,session.Fields.Single(f=>f.Name=="gate"));
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldfld,session.Fields.Single(f=>f.Name=="elapsed"));
        il.Emit(OpCodes.Callvirt,elapsed);il.Emit(OpCodes.Stloc,ts);il.Emit(OpCodes.Ldloca,ts);il.Emit(OpCodes.Call,methods.First(m=>m.Name=="get_TotalSeconds"));
        il.Emit(OpCodes.Call,methods.First(m=>m.Name=="CanSkipAt"));il.Emit(OpCodes.Brfalse,done);
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldc_I4_1);il.Emit(OpCodes.Call,session.Methods.Single(m=>m.Name=="Finish"));il.Append(done);
        foreach(var method in new[]{evt.AddMethod,evt.RemoveMethod}) {
            bool add=method==evt.AddMethod; string follow=add?"add_PreviewKeyDown":"remove_PreviewKeyDown";
            var owner=session.Methods.Single(m=>m.HasBody && m.Body.Instructions.Any(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name==follow));
            var before=owner.Body.Instructions.Single(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name==follow).Next;
            il=owner.Body.GetILProcessor();
            foreach(var item in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,session.Fields.Single(f=>f.Name=="cover")),Instruction.Create(OpCodes.Ldarg_0),
                Instruction.Create(OpCodes.Ldftn,text),Instruction.Create(OpCodes.Newobj,host.ImportReference(handler.Methods.Single(m=>m.IsConstructor))),Instruction.Create(OpCodes.Callvirt,host.ImportReference(method))})
                il.InsertBefore(before,item);
        }
    }
}
