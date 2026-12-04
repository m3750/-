using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Globalization;
using System.Security.Cryptography;
using Mono.Cecil;
using Mono.Cecil.Cil;

class Catalog {
    static string B(string s) {return Convert.ToBase64String(Encoding.UTF8.GetBytes(s));}
    static IEnumerable<TypeDefinition> All(IEnumerable<TypeDefinition> ts) {
        foreach(var t in ts) {yield return t; foreach(var k in All(t.NestedTypes))yield return k;}
    }
    static string T(TypeReference t) {
        var inst=t as GenericInstanceType;
        if(inst!=null) return (inst.IsValueType?"valuetype ":"class ")+inst.ElementType.FullName.Replace('/','+')+"<"+string.Join(",",inst.GenericArguments.Select(T))+">";
        if(t is ByReferenceType)return T(((ByReferenceType)t).ElementType)+"&";
        if(t is PointerType)return T(((PointerType)t).ElementType)+"*";
        if(t is ArrayType)return T(((ArrayType)t).ElementType)+"[]";
        if(t is GenericParameter) {
            var g=(GenericParameter)t;return (g.Type==GenericParameterType.Type?"!":"!!")+g.Position;
        }
        switch(t.MetadataType){
            case MetadataType.Boolean:return "bool";case MetadataType.Byte:return "uint8";case MetadataType.SByte:return "int8";
            case MetadataType.Char:return "char";case MetadataType.Int16:return "int16";case MetadataType.UInt16:return "uint16";
            case MetadataType.Int32:return "int32";case MetadataType.UInt32:return "uint32";case MetadataType.Int64:return "int64";case MetadataType.UInt64:return "uint64";
            case MetadataType.Single:return "float32";case MetadataType.Double:return "float64";case MetadataType.Void:return "void";case MetadataType.String:return "string";
            case MetadataType.Object:return "object";case MetadataType.IntPtr:return "nativeint";case MetadataType.UIntPtr:return "nativeuint";case MetadataType.TypedByReference:return "typedref";
            default:return (t.IsValueType?"valuetype ":"class ")+t.FullName.Replace('/','+');
        }
    }
    static string Key(MethodDefinition m){
        int f=(m.IsStatic?0:32)|(m.ExplicitThis?64:0)|((int)m.CallingConvention&31);
        return m.DeclaringType.FullName.Replace('/','+')+"::"+m.Name+"|"+f.ToString("x")+";g"+m.GenericParameters.Count+";"+T(m.ReturnType)+"("+string.Join(",",m.Parameters.Select(p=>T(p.ParameterType)))+")";
    }
    static string Op(Instruction i, Dictionary<Instruction,int> idx) {
        var v=i.Operand;
        if(v==null)return i.OpCode.Name;
        string token;
        if(v is Instruction) token=idx[(Instruction)v].ToString();
        else if(v is Instruction[]) token=string.Join(",",((Instruction[])v).Select(k=>idx[k].ToString()));
        else if(v is VariableDefinition) token=((VariableDefinition)v).Index.ToString();
        else if(v is ParameterDefinition) token=((ParameterDefinition)v).Index.ToString();
        else if(v is MemberReference) token=((MemberReference)v).FullName;
        else token=Convert.ToString(v,CultureInfo.InvariantCulture);
        return i.OpCode.Name+" "+token;
    }
    static void Main(string[] a) {
        using(var mod=ModuleDefinition.ReadModule(a[0]))
        using(var wr=new StreamWriter(a[1],false,new UTF8Encoding(false)))
        using(var hash=SHA256.Create()) {
            foreach(var t in All(mod.Types))foreach(var m in t.Methods) {
                var arr=m.HasBody?m.Body.Instructions.ToArray():new Instruction[0];
                var idx=new Dictionary<Instruction,int>();
                for(int j=0;j<arr.Length;j++) idx[arr[j]]=j;
                var h=BitConverter.ToString(hash.ComputeHash(Encoding.UTF8.GetBytes(string.Join("\n",arr.Select(i=>Op(i,idx)))))).Replace("-","");
                wr.Write(Key(m)+"\t"+h);
                foreach(var i in arr.Where(i=>i.OpCode==OpCodes.Ldstr))wr.Write("\t"+B((string)i.Operand));
                wr.WriteLine();
            }
        }
    }
}
