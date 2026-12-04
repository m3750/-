using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class BranchSize {
    static readonly Dictionary<string,OpCode> Long = typeof(OpCodes).GetFields(BindingFlags.Static|BindingFlags.Public)
        .Where(field=>field.FieldType==typeof(OpCode)).Select(field=>(OpCode)field.GetValue(null)).ToDictionary(op=>op.Name);
    // Cecil preserves short branch encodings when a method is edited. Recompute distances
    // while the instruction references still point to the original, intended destinations.
    internal static void Normalize(MethodDefinition method) {
        var instructions=method.Body.Instructions;
        bool changed;
        do {
            var offsets=new Dictionary<Instruction,int>();
            int cursor=0;
            foreach(var op in instructions){offsets[op]=cursor;cursor+=op.GetSize();}
            changed=false;
            foreach(var op in instructions){
                if(op.OpCode.OperandType!=OperandType.ShortInlineBrTarget)continue;
                var destination=op.Operand as Instruction;
                if(destination==null || !offsets.ContainsKey(destination))throw new InvalidDataException(method.FullName);
                int distance=offsets[destination]-(offsets[op]+op.GetSize());
                if(distance<sbyte.MinValue || distance>sbyte.MaxValue) {
                    var name=op.OpCode.Name;
                    op.OpCode=Long[name.Substring(0,name.Length-2)];
                    changed=true;
                }
            }
        }while(changed);
    }
}
