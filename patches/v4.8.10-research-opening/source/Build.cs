using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Build {
    static MethodDefinition M(TypeDefinition t,string n){return t.Methods.Single(m=>m.Name==n);}
    static FieldDefinition F(TypeDefinition t,string n){return t.Fields.Single(f=>f.Name==n);}
    static Instruction[] CallSite(MethodDefinition m,string name){return m.Body.Instructions.Where(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name==name).ToArray();}
    static void Before(MethodDefinition m,Instruction before,params Instruction[] code){var il=m.Body.GetILProcessor();foreach(var i in code)il.InsertBefore(before,i);}
    static string Lines(string source,IEnumerable<string> ids) {
        var existing=new HashSet<string>(source.Split(new[]{'\n','\r'},StringSplitOptions.RemoveEmptyEntries));
        return source.TrimEnd('\n','\r')+"\n"+String.Join("\n",ids.Where(existing.Add))+"\n";
    }
    static void Inner(ModuleDefinition mod, string[][] families) {
        var info=mod.GetType("DCM90s.Projects.Info");
        var res=(EmbeddedResource)mod.Resources.Single(r=>r.Name=="adopted.txt");
        var data=Encoding.UTF8.GetString(res.GetResourceData());
        mod.Resources[mod.Resources.IndexOf(res)]=new EmbeddedResource(res.Name,res.Attributes,Encoding.UTF8.GetBytes(Lines(data,families.Select(q=>q[0]))));
        var family=M(info,"Family");
        var unit=(FieldReference)family.Body.Instructions.First(i=>i.OpCode==OpCodes.Ldfld).Operand;
        var eq=mod.ImportReference(typeof(string).GetMethod("op_Equality",new[]{typeof(string),typeof(string)}));
        var first=family.Body.Instructions.First();
        foreach(var row in families) {
            var next=Instruction.Create(OpCodes.Nop);
            Before(family,first,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,unit),
                Instruction.Create(OpCodes.Ldstr,row[0]),Instruction.Create(OpCodes.Call,eq),
                Instruction.Create(OpCodes.Brfalse,next),Instruction.Create(OpCodes.Ldstr,row[1]),Instruction.Create(OpCodes.Ret),next);
        }
    }
    static void Pair(ModuleDefinition host,string[][] rows) {
        var t=host.GetType("SeaPower.UnitUnlock.WideRoster");var prior=M(t,"AddDcmThreeShips489");
        var w=new MethodDefinition("AddResearchPair4810",MethodAttributes.Static|MethodAttributes.Private,host.TypeSystem.Void);
        t.Methods.Add(w);var il=w.Body.GetILProcessor();
        var add=(MethodReference)CallSite(prior,"Add").First().Operand;
        foreach(var row in rows) {
            if(row.Length!=9)throw new InvalidDataException("Invalid pair table");
            il.Emit(OpCodes.Ldsfld,F(t,"Rows"));il.Emit(OpCodes.Ldstr,row[0]);il.Emit(OpCodes.Ldc_I4,row.Length);il.Emit(OpCodes.Newarr,host.TypeSystem.String);
            for(int i=0;i<row.Length;i++){il.Emit(OpCodes.Dup);il.Emit(OpCodes.Ldc_I4,i);il.Emit(OpCodes.Ldstr,row[i]);il.Emit(OpCodes.Stelem_Ref);}
            il.Emit(OpCodes.Callvirt,add);
        }
        il.Emit(OpCodes.Ret);
        var init=M(t,".cctor");Before(init,init.Body.Instructions.Last(),Instruction.Create(OpCodes.Call,w));
    }
    static void Keyboard(ModuleDefinition host,TypeDefinition input) {
        var t=host.GetType("SeaPower.UnitUnlock.CampaignOpening").NestedTypes.Single(v=>v.Name=="Session");
        var kb=new FieldDefinition("openingKeyboard",FieldAttributes.Private,input);t.Fields.Add(kb);
        var ctor=M(t,".ctor");Before(ctor,ctor.Body.Instructions.Last(),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Newobj,M(input,".ctor")),Instruction.Create(OpCodes.Stfld,kb));
        var frame=M(t,"Frame");var found=CallSite(frame,"FreshKeyboardPress").Single();
        var timeStored=frame.Body.Instructions.First(i=>i.OpCode==OpCodes.Stloc_0);
        var edge=new VariableDefinition(host.TypeSystem.Boolean);frame.Body.Variables.Add(edge);
        Before(frame,timeStored.Next,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,kb),Instruction.Create(OpCodes.Callvirt,M(input,"Poll")),Instruction.Create(OpCodes.Stloc,edge));
        // When the UI thread has already seen a fresh key, skip probing optional Unity backends.
        Before(frame,found,Instruction.Create(OpCodes.Ldloc,edge),Instruction.Create(OpCodes.Brtrue,found.Next.Next));
    }
    public static void Main(string[] args) {
        using(var host=ModuleDefinition.ReadModule(args[0]))
        using(var src=ModuleDefinition.ReadModule(args[2])) {
            var families=File.ReadAllLines(args[3]).Select(l=>l.Split('\t')).ToArray();
            var rows=File.ReadAllLines(args[4]).Select(l=>l.Split('\t')).ToArray();
            Pair(host,rows);
            var allow=M(host.GetType("SeaPower.UnitUnlock.FormationRoster"),"CaptainReviewed").Body.Instructions.Single(i=>i.OpCode==OpCodes.Ldstr);
            allow.Operand=Lines((string)allow.Operand,families.Select(r=>r[0]));
            var packed=M(host.GetType("SeaPower.UnitUnlock.Economy"),"InitProjects").Body.Instructions.Single(i=>i.OpCode==OpCodes.Ldstr && ((string)i.Operand).Length>200000);
            using(var inner=ModuleDefinition.ReadModule(new MemoryStream(Convert.FromBase64String((string)packed.Operand))))
            using(var outStream=new MemoryStream()) {
                Inner(inner,families);inner.Write(outStream);packed.Operand=Convert.ToBase64String(outStream.ToArray());
                if(args.Length>5) File.WriteAllBytes(args[5],outStream.ToArray());
            }
            ResearchRows.Install(host,families.Select(row=>row[0]).Concat(new[]{"d9_wp_rkr_kirov_5ff872","d9_review_1159_wp_rkr_kirov_improved"}).ToArray());
            Keyboard(host,MergeKeyboard.Copy(host,src.GetType("SeaPower.UnitUnlock.OpeningKeyboard")));
            using(var noesis=ModuleDefinition.ReadModule(args[6])) TextRoute.Install(host,noesis);
            host.Write(args[1]);
        }
    }
}
