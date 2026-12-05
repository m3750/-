using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

class BuildOpening {
    static FieldDefinition Field(TypeDefinition t, string n) { return t.Fields.Single(f => f.Name == n); }
    static MethodDefinition Method(TypeDefinition t, string n) { return t.Methods.Single(f => f.Name == n); }

    // Import the small optional-input reader, retaining only framework references.
    static MethodDefinition Modern(ModuleDefinition target) {
        using(var src=ModuleDefinition.ReadModule(typeof(ModernKeyboard).Assembly.Location)) {
            var helper=src.GetType("ModernKeyboard");
            var dest=new TypeDefinition("SeaPower.UnitUnlock","OpeningModernKeyboard",helper.Attributes,target.TypeSystem.Object);
            target.Types.Add(dest);
            foreach(var f in helper.Fields) dest.Fields.Add(new FieldDefinition(f.Name,f.Attributes,target.ImportReference(f.FieldType)));
            var old=Method(helper,"Pressed");
            var m=new MethodDefinition(old.Name,old.Attributes,target.TypeSystem.Boolean);
            dest.Methods.Add(m);
            m.Body.InitLocals=old.Body.InitLocals;
            foreach(var v in old.Body.Variables)m.Body.Variables.Add(new VariableDefinition(target.ImportReference(v.VariableType)));
            var map=new Dictionary<Instruction,Instruction>();
            foreach(var i in old.Body.Instructions){
                var n=Instruction.Create(OpCodes.Nop); n.OpCode=i.OpCode; map[i]=n; m.Body.Instructions.Add(n);
            }
            foreach(var i in old.Body.Instructions){
                object o=i.Operand;
                if(o is Instruction)o=map[(Instruction)o];
                else if(o is FieldReference)o=Field(dest,((FieldReference)o).Name);
                else if(o is MethodReference)o=target.ImportReference((MethodReference)o);
                else if(o is TypeReference)o=target.ImportReference((TypeReference)o);
                else if(o is VariableDefinition)o=m.Body.Variables[((VariableDefinition)o).Index];
                map[i].Operand=o;
            }
            foreach(var e in old.Body.ExceptionHandlers) m.Body.ExceptionHandlers.Add(new ExceptionHandler(e.HandlerType) {
                CatchType=target.ImportReference(e.CatchType), TryStart=map[e.TryStart], TryEnd=map[e.TryEnd],
                HandlerStart=map[e.HandlerStart], HandlerEnd=map[e.HandlerEnd]
            });
            return m;
        }
    }

    // Called from the render event, independently of Noesis text and IME routing.
    static MethodDefinition Keyboard(TypeDefinition session, ModuleDefinition legacy, ModuleDefinition core) {
        var m = session.Module;
        var f = new MethodDefinition("FreshKeyboardPress", MethodAttributes.Private | MethodAttributes.Static, m.TypeSystem.Boolean);
        session.Methods.Add(f);
        var il = f.Body.GetILProcessor();
        var modern=Modern(m);
        var disabled=new FieldDefinition("openingLegacyInputUnavailable", FieldAttributes.Private | FieldAttributes.Static, m.TypeSystem.Boolean);
        session.Fields.Add(disabled);
        var result = new VariableDefinition(m.TypeSystem.Boolean);
        f.Body.Variables.Add(result);
        f.Body.InitLocals = true;
        var input = legacy.GetType("UnityEngine.Input");
        var key = core.GetType("UnityEngine.KeyCode");
        var focused = m.ImportReference(Method(core.GetType("UnityEngine.Application"), "get_isFocused"));
        var anyKey = new MethodReference("get_anyKeyDown", m.TypeSystem.Boolean, m.ImportReference(input));
        var down = new MethodReference("GetKeyDown", m.TypeSystem.Boolean, m.ImportReference(input));
        down.Parameters.Add(new ParameterDefinition(m.ImportReference(key)));
        var end = Instruction.Create(OpCodes.Ldloc, result);
        var yes = Instruction.Create(OpCodes.Ldc_I4_1);
        var no = Instruction.Create(OpCodes.Leave, end);
        var first = Instruction.Create(OpCodes.Call, focused);
        il.Append(first);
        il.Emit(OpCodes.Brfalse, no);
        il.Emit(OpCodes.Call, modern); il.Emit(OpCodes.Brtrue, yes);
        il.Emit(OpCodes.Ldsfld, disabled); il.Emit(OpCodes.Brtrue, no);
        il.Emit(OpCodes.Call, anyKey);
        il.Emit(OpCodes.Brfalse, no);
        var codes = key.Fields.Where(x => x.HasConstant).Select(x => Convert.ToInt32(x.Constant))
            .Where(x => x > 0 && x < 323).Distinct().OrderBy(x => x).ToArray();
        if (!codes.Contains(97) || !codes.Contains(27) || !codes.Contains(306)) throw new Exception("Unexpected Unity keyboard enumeration");
        foreach (var code in codes) {
            il.Emit(OpCodes.Ldc_I4, code); il.Emit(OpCodes.Call, down); il.Emit(OpCodes.Brtrue, yes);
        }
        il.Append(no); il.Append(yes); il.Emit(OpCodes.Stloc, result); il.Emit(OpCodes.Leave, end);
        var handler = Instruction.Create(OpCodes.Pop);
        il.Append(handler); il.Emit(OpCodes.Ldc_I4_1); il.Emit(OpCodes.Stsfld, disabled); il.Emit(OpCodes.Leave, end); il.Append(end); il.Emit(OpCodes.Ret);
        var oldCatch = Method(session,"Frame").Body.ExceptionHandlers.First().CatchType;
        f.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch) {
            TryStart=first, TryEnd=handler, HandlerStart=handler, HandlerEnd=end,
            CatchType=oldCatch ?? new TypeReference("System","Exception",m,m.TypeSystem.CoreLibrary)
        });
        return f;
    }

    static void Patch(string source, string output, ModuleDefinition legacy, ModuleDefinition core) {
        using(var m=ModuleDefinition.ReadModule(source)) {
            var gate=m.GetType("SeaPower.UnitUnlock.OpeningKeyGate");
            var session=m.GetTypes().Single(t => t.FullName=="SeaPower.UnitUnlock.CampaignOpening/Session");
            var fresh=Keyboard(session,legacy,core);
            var press=Method(gate,"Press");
            var add=(MethodReference)press.Body.Instructions.Single(i => i.Operand is MethodReference && ((MethodReference)i.Operand).Name=="Add").Operand;
            var can=new MethodDefinition("CanSkipAt",MethodAttributes.Assembly, m.TypeSystem.Boolean);
            can.Parameters.Add(new ParameterDefinition(m.TypeSystem.Double)); gate.Methods.Add(can);
            var il=can.Body.GetILProcessor(); var rejected=Instruction.Create(OpCodes.Ldc_I4_0);
            il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Ldfld,Field(gate,"completed")); il.Emit(OpCodes.Brtrue,rejected);
            il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Ldfld,Field(gate,"ready")); il.Emit(OpCodes.Brfalse,rejected);
            il.Emit(OpCodes.Ldarg_1); il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Ldfld,Field(gate,"acceptAfter"));
            il.Emit(OpCodes.Blt_Un,rejected); il.Emit(OpCodes.Ldc_I4_1); il.Emit(OpCodes.Ret); il.Append(rejected); il.Emit(OpCodes.Ret);
            press.Body=new MethodBody(press); il=press.Body.GetILProcessor();
            var ignore=Instruction.Create(OpCodes.Ldc_I4_0);
            il.Emit(OpCodes.Ldarg_2); il.Emit(OpCodes.Brtrue,ignore);
            il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Ldfld,Field(gate,"held")); il.Emit(OpCodes.Ldarg_1);
            il.Emit(OpCodes.Callvirt,add); il.Emit(OpCodes.Brfalse,ignore);
            il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Ldarg_3); il.Emit(OpCodes.Call,can); il.Emit(OpCodes.Brfalse,ignore);
            il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Ldc_I4_1); il.Emit(OpCodes.Stfld,Field(gate,"completed"));
            il.Emit(OpCodes.Ldc_I4_2); il.Emit(OpCodes.Ret); il.Append(ignore); il.Emit(OpCodes.Ret);

            var frame=Method(session,"Frame"); il=frame.Body.GetILProcessor();
            // Insert before the opened test, outside the existing media-position try.
            var field=frame.Body.Instructions.Single(i => i.OpCode==OpCodes.Ldfld && ((FieldReference)i.Operand).Name=="opened");
            var original=field.Previous;
            foreach(var i in new [] {
                Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,Field(session,"opened")),Instruction.Create(OpCodes.Brfalse,original),
                Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,Field(session,"gate")),Instruction.Create(OpCodes.Ldloc_0),
                Instruction.Create(OpCodes.Call,can),Instruction.Create(OpCodes.Brfalse,original),
                Instruction.Create(OpCodes.Call,fresh),Instruction.Create(OpCodes.Brfalse,original),
                Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Call,Method(session,"Finish")),Instruction.Create(OpCodes.Ret)
            }) il.InsertBefore(original,i);
            foreach(var method in session.Methods.Where(x=>x.HasBody))
                foreach(var i in method.Body.Instructions)
                    if(i.OpCode==OpCodes.Ldstr && (((string)i.Operand).Contains("키 두 번") || ((string)i.Operand).Contains("키를 한 번 더")))
                        i.Operand="아무 키나 누르면 건너뜁니다";
            m.Write(output);
        }
    }
    static void Main(string[] args) {
        using(var legacy=ModuleDefinition.ReadModule(args[0])) using(var core=ModuleDefinition.ReadModule(args[1]))
            for(int i=2;i<args.Length;i+=2) Patch(args[i],args[i+1],legacy,core);
    }
}
