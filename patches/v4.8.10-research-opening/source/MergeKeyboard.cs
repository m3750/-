using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class MergeKeyboard {
    // The self-contained, non-generic input reader references only its own members and the framework.
    internal static TypeDefinition Copy(ModuleDefinition target, TypeDefinition src) {
        var dst = new TypeDefinition(src.Namespace,src.Name,src.Attributes,target.TypeSystem.Object);
        target.Types.Add(dst);
        var fields = src.Fields.ToDictionary(f=>f, f=>new FieldDefinition(f.Name,f.Attributes,target.ImportReference(f.FieldType)));
        foreach (var f in fields.Values) dst.Fields.Add(f);
        var methods = src.Methods.ToDictionary(m=>m, m=>new MethodDefinition(m.Name,m.Attributes,target.ImportReference(m.ReturnType)));
        foreach (var item in methods) {
            var old=item.Key; var m=item.Value; dst.Methods.Add(m);
            foreach(var p in old.Parameters) m.Parameters.Add(new ParameterDefinition(p.Name,p.Attributes,target.ImportReference(p.ParameterType)));
            m.ImplAttributes=old.ImplAttributes;
            if(old.IsPInvokeImpl) {
                var spec=old.PInvokeInfo;
                var lib=target.ModuleReferences.FirstOrDefault(v=>v.Name==spec.Module.Name);
                if(lib==null) {lib=new ModuleReference(spec.Module.Name);target.ModuleReferences.Add(lib);}
                m.PInvokeInfo=new PInvokeInfo(spec.Attributes,spec.EntryPoint,lib);
            }
        }
        foreach(var pair in methods.Where(p=>p.Key.HasBody)) {
            var body=pair.Key.Body; var outBody=pair.Value.Body; outBody.InitLocals=body.InitLocals;
            var variables=body.Variables.ToDictionary(v=>v,v=>new VariableDefinition(target.ImportReference(v.VariableType)));
            foreach(var v in body.Variables) outBody.Variables.Add(variables[v]);
            var labels=body.Instructions.ToDictionary(i=>i,i=>Instruction.Create(OpCodes.Nop));
            foreach(var old in body.Instructions) {
                var i=labels[old]; i.OpCode=old.OpCode; object value=old.Operand;
                if(value is Instruction) value=labels[(Instruction)value];
                else if(value is MethodReference) {
                    var mr=(MethodReference)value;
                    value=mr.DeclaringType.FullName==src.FullName?methods[mr.Resolve()]:target.ImportReference(mr);
                } else if(value is FieldReference) value=fields[((FieldReference)value).Resolve()];
                else if(value is VariableDefinition) value=variables[(VariableDefinition)value];
                else if(value is TypeReference) value=target.ImportReference((TypeReference)value);
                else if(value is ParameterDefinition) value=pair.Value.Parameters[((ParameterDefinition)value).Index];
                i.Operand=value;outBody.Instructions.Add(i);
            }
        }
        return dst;
    }
}
