using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Security.Cryptography;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal sealed class Merge
{
    ModuleDefinition src,dst;
    TypeDefinition input,output;
    Dictionary<MethodDefinition,MethodDefinition> methods=new Dictionary<MethodDefinition,MethodDefinition>();
    Dictionary<FieldDefinition,FieldDefinition> fields=new Dictionary<FieldDefinition,FieldDefinition>();
    TypeReference Import(TypeReference t){
        if(t.FullName==input.FullName)return output;
        var own=dst.GetType(t.FullName);
        if(t.Scope.Name==src.Name && own!=null)return own;
        return dst.ImportReference(t);
    }
    MethodReference Import(MethodReference m){
        if(m.DeclaringType.FullName==input.FullName)return methods[m.Resolve()];
        if(m.DeclaringType.Scope.Name==src.Name){
            TypeDefinition own=dst.GetType(m.DeclaringType.FullName);
            if(own==null)throw new Exception("Missing donor dependency "+m.FullName);
            return own.Methods.Single(x=>x.FullName==m.FullName);
        }
        return dst.ImportReference(m);
    }
    FieldReference Import(FieldReference f){
        if(f.DeclaringType.FullName==input.FullName)return fields[f.Resolve()];
        return dst.ImportReference(f);
    }
    internal static TypeDefinition AddType(ModuleDefinition dst,ModuleDefinition src,string name) {
        var merge = new Merge { dst = dst, src = src, input = src.GetType(name) };
        if (merge.input == null || dst.GetType(name) != null)
            throw new InvalidDataException("Unexpected donor type " + name);
        merge.Transplant();
        return merge.output;
    }
    void Transplant(){
        output=new TypeDefinition(input.Namespace,input.Name,input.Attributes,Import(input.BaseType)); dst.Types.Add(output);
        foreach(var f in input.Fields){
            var field=new FieldDefinition(f.Name,f.Attributes,Import(f.FieldType));output.Fields.Add(field);fields.Add(f,field);
            if(f.HasConstant)field.Constant=f.Constant;
        }
        foreach(var m in input.Methods){
            var method=new MethodDefinition(m.Name,m.Attributes,Import(m.ReturnType)){ImplAttributes=m.ImplAttributes,CallingConvention=m.CallingConvention};
            foreach(var p in m.Parameters)method.Parameters.Add(new ParameterDefinition(p.Name,p.Attributes,Import(p.ParameterType)));
            output.Methods.Add(method);methods.Add(m,method);
        }
        foreach(var pair in methods){
            var a=pair.Key;var b=pair.Value; var body=new MethodBody(b);b.Body=body;
            body.InitLocals=a.Body.InitLocals;body.MaxStackSize=a.Body.MaxStackSize;
            foreach(var v in a.Body.Variables)body.Variables.Add(new VariableDefinition(Import(v.VariableType)));
            var instructions=new Dictionary<Instruction,Instruction>();
            foreach(var i in a.Body.Instructions){var n=Instruction.Create(OpCodes.Nop);n.OpCode=i.OpCode;body.Instructions.Add(n);instructions.Add(i,n);}
            foreach(var i in a.Body.Instructions){
                object v=i.Operand;
                if(v is MethodReference)v=Import((MethodReference)v);
                else if(v is FieldReference)v=Import((FieldReference)v);
                else if(v is TypeReference)v=Import((TypeReference)v);
                else if(v is Instruction)v=instructions[(Instruction)v];
                else if(v is Instruction[])v=((Instruction[])v).Select(x=>instructions[x]).ToArray();
                else if(v is VariableDefinition)v=body.Variables[((VariableDefinition)v).Index];
                else if(v is ParameterDefinition)v=b.Parameters[((ParameterDefinition)v).Index];
                else if(v!=null && !(v is string || v.GetType().IsPrimitive))throw new Exception("Unknown IL operand "+v.GetType());
                instructions[i].Operand=v;
            }
            Func<Instruction,Instruction> get=x=>x==null?null:instructions[x];
            foreach(var e in a.Body.ExceptionHandlers){
                var n=new ExceptionHandler(e.HandlerType){TryStart=get(e.TryStart), TryEnd=get(e.TryEnd), HandlerStart=get(e.HandlerStart), HandlerEnd=get(e.HandlerEnd), FilterStart=get(e.FilterStart), CatchType=e.CatchType==null?null:Import(e.CatchType)};
                body.ExceptionHandlers.Add(n);
            }
        }
    }
}
