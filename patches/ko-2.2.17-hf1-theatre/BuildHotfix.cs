using System;
using System.Collections.Generic;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

class BuildHotfix {
    static MethodDefinition Copy(ModuleDefinition dst, TypeDefinition owner, MethodDefinition src) {
        var m = new MethodDefinition(src.Name, src.Attributes, dst.ImportReference(src.ReturnType));
        owner.Methods.Add(m);
        foreach (var p in src.Parameters) m.Parameters.Add(new ParameterDefinition(p.Name, p.Attributes, dst.ImportReference(p.ParameterType)));
        foreach (var v in src.Body.Variables) m.Body.Variables.Add(new VariableDefinition(dst.ImportReference(v.VariableType)));
        m.Body.InitLocals = src.Body.InitLocals;
        var map = new Dictionary<Instruction, Instruction>();
        foreach (var i in src.Body.Instructions) {
            var n = Instruction.Create(OpCodes.Nop);
            n.OpCode = i.OpCode; map.Add(i,n); m.Body.Instructions.Add(n);
        }
        foreach (var i in src.Body.Instructions) {
            object o=i.Operand;
            if (o is Instruction) o=map[(Instruction)o];
            else if (o is MethodReference) o=dst.ImportReference((MethodReference)o);
            else if (o is TypeReference) o=dst.ImportReference((TypeReference)o);
            else if (o is VariableDefinition) o=m.Body.Variables[((VariableDefinition)o).Index];
            else if (o is ParameterDefinition) o=m.Parameters[((ParameterDefinition)o).Index];
            map[i].Operand=o;
        }
        return m;
    }

    static void Main(string[] args) {
        using(var target=ModuleDefinition.ReadModule(args[0]))
        using(var helper=ModuleDefinition.ReadModule(args[1])) {
            if(target.Mvid.ToString()!="3e224357-5274-d81f-9757-e5196149695f")throw new Exception("Expected Korean 2.2.17");
            var src=helper.GetType("PhaseText");
            var hooks=target.GetType("SONSSAM.SeaPower.Korean.OverlayHooks");
            var getter=Copy(target,hooks,src.Methods.Single(m=>m.Name=="DisplayGetter"));
            Copy(target,hooks,src.Methods.Single(m=>m.Name=="PhaseExtraPostfix"));
            var owner=target.GetType("SONSSAM.SeaPower.Korean.Local.KoreanOverlay");
            var install=owner.Methods.Single(m=>m.Name=="Install");
            var dispatch=new MethodDefinition("InstallReviewedLiteral",MethodAttributes.Private,target.TypeSystem.Void);
            owner.Methods.Add(dispatch);
            dispatch.Parameters.Add(new ParameterDefinition("method",ParameterAttributes.None,install.Parameters[0].ParameterType));
            var b=dispatch.Body; b.InitLocals=true;b.Variables.Add(new VariableDefinition(getter.ReturnType));var il=b.GetILProcessor();
            var normal=il.Create(OpCodes.Ldarg_0);
            il.Emit(OpCodes.Ldarg_1); il.Emit(OpCodes.Call,getter); il.Emit(OpCodes.Stloc_0); il.Emit(OpCodes.Ldloc_0);il.Emit(OpCodes.Brfalse,normal);
            il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldloc_0);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldstr,"PhaseExtraPostfix");il.Emit(OpCodes.Call,install);il.Emit(OpCodes.Ret);
            il.Append(normal);il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldstr,"LiteralTranspiler");il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Call,install);il.Emit(OpCodes.Ret);
            var init=owner.Methods.Single(m=>m.Name=="TryApply");
            var lit=init.Body.Instructions.Single(i=>i.OpCode==OpCodes.Ldstr&&(string)i.Operand=="LiteralTranspiler");
            if(lit.Previous.OpCode!=OpCodes.Ldnull||lit.Next.OpCode!=OpCodes.Ldnull||lit.Next.Next.Operand!=install) throw new Exception("Unexpected registration");
            lit.Next.Next.Operand=dispatch;
            foreach(var i in new[]{lit.Previous,lit,lit.Next}){i.OpCode=OpCodes.Nop;i.Operand=null;}
            target.Mvid=new Guid("f6103bc7-45af-4f18-b87c-e0f08c15821e");
            target.Write(args[2]);
        }
    }
}
