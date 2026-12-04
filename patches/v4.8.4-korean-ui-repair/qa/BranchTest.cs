using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
class BranchTest {
    // Removing only each injected return formatter reconstructs the original instruction sequence.
    // A branch originally aimed at a return must land on the formatter, including short branches
    // that still point inside the method but accidentally wrapped to another instruction.
    static void Main(string[] args) {
        using(var baseline=ModuleDefinition.ReadModule(args[0]))
        using(var fixedMod=ModuleDefinition.ReadModule(args[1])){
            int count=0;
            foreach(var spec in new[]{new[]{"Screen216","Display"},new[]{"DisplayBridge","Translate"}}) {
                var methods=new[]{baseline,fixedMod}.Select(mod=>mod.GetType("SONSSAM.SeaPower.Korean."+spec[0]).Methods.Single(m=>m.Name==spec[1])).ToArray();
                var before=methods[0].Body.Instructions.ToList();var after=methods[1].Body.Instructions.ToList();
                var oldIndex=before.Select((op,i)=>new {op,i}).ToDictionary(v=>v.op,v=>v.i);
                var mapped=new Dictionary<Instruction,int>();int n=0;
                for(int j=0;j<after.Count;j++){
                    var op=after[j];
                    mapped[op]=n;
                    if(op.OpCode==OpCodes.Call && ((MethodReference)op.Operand).DeclaringType.FullName=="DCMKorean483.Captions"){
                        if(before[n].OpCode!=OpCodes.Ret || after[j+1].OpCode!=OpCodes.Ret)throw new Exception("return");
                        mapped[after[++j]]=n;
                    }
                    n++;
                }
                if(n!=before.Count)throw new Exception("alignment");
                foreach(var op in after){
                    var original=before[mapped[op]];
                    if(original.Operand is Instruction){
                        if(!(op.Operand is Instruction) || oldIndex[(Instruction)original.Operand]!=mapped[(Instruction)op.Operand])throw new Exception(spec[1]+": branch "+original.Offset);
                        count++;
                    }
                    if(original.Operand is Instruction[]){
                        var items=(Instruction[])op.Operand;
                        if(!((Instruction[])original.Operand).Select(p=>oldIndex[p]).SequenceEqual(items.Select(p=>mapped[p])))throw new Exception("switch");
                        count+=items.Length;
                    }
                }
            }
            Console.WriteLine("PASS "+count+" original Korean display control-flow destinations preserved");
        }
    }
}
