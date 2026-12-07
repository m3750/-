using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal class Build {
    static MethodDefinition Find(ModuleDefinition m, string type, string name) {
        return m.Types.Single(t => t.Name == type).Methods.Single(x => x.Name == name);
    }
    static Instruction A(int index) {
        return Instruction.Create(new [] {OpCodes.Ldarg_0,OpCodes.Ldarg_1,OpCodes.Ldarg_2,OpCodes.Ldarg_3}[index]);
    }
    static Instruction Call(MethodReference m) { return Instruction.Create(OpCodes.Call,m); }
    static Instruction Ret() {return Instruction.Create(OpCodes.Ret);}
    static void BeforeReturns(MethodDefinition f, Func<Instruction[]> build) {
        var il=f.Body.GetILProcessor();
        foreach(var ret in f.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()) {
            ret.OpCode=OpCodes.Nop;
            Instruction prior=ret;
            foreach(var i in build()) { il.InsertAfter(prior,i); prior=i; }
            il.InsertAfter(prior,Ret());
        }
    }
    static void Main(string[] args) {
        using(var assembly=AssemblyDefinition.ReadAssembly(args[0]))
        using(var rules=AssemblyDefinition.ReadAssembly(args[1])) {
            var m=assembly.MainModule;
            var type=MergeKeyboard.Copy(m,rules.MainModule.Types.Single(t=>t.Name=="CampaignRules03"));
            var econ=m.Types.Single(t=>t.Name=="Economy");
            var owned=Find(m,"Economy","IsUnlockedFor");
            // When the unit temporarily drops out of Allowed (e.g. port lost), preserve a
            // completed project as research credit. National ports and rank still gate the order.
            var instructions=owned.Body.Instructions;
            var allowedCall=instructions.Single(x=>x.Operand==Find(m,"Economy","Allowed"));
            var branch=allowedCall.Next.Next.Next;
            if(branch.OpCode!=OpCodes.Brfalse)throw new Exception("Unknown research ledger branch");
            var no=(Instruction)branch.Operand;
            if(no.OpCode!=OpCodes.Ldc_I4_0)throw new Exception("Unknown empty research row");
            var exit=no.Next;
            var ledgerField=instructions.Single(x=>x.Operand is FieldReference && ((FieldReference)x.Operand).Name=="Owned");
            var contains=instructions.Single(x=>x.Operand is MethodReference && ((MethodReference)x.Operand).Name=="Contains");
            var member=Find(m,"FleetCatalog","MemberNation"); if(member.IsPrivate)member.IsAssembly=true;
            var fallback=A(3); branch.Operand=fallback;
            var check=owned.Body.GetILProcessor();
            foreach(var op in new[]{fallback,Call(Find(m,"Economy","Id")),Instruction.Create(OpCodes.Brfalse,no),
                A(0),A(1),A(3),Call(member),Instruction.Create(OpCodes.Brfalse,no),
                A(3),A(2),Call(Find(m,"ResearchPolicy","Find")),Instruction.Create(OpCodes.Brfalse,no),
                Instruction.Create(OpCodes.Ldloc_3),Instruction.Create(OpCodes.Ldfld,(FieldReference)ledgerField.Operand),
                A(1),A(3),A(2),Call(Find(m,"Economy","OwnedKey")),
                Instruction.Create(OpCodes.Callvirt,(MethodReference)contains.Operand),Instruction.Create(OpCodes.Br,exit)})
                check.InsertBefore(no,op);
            var ready=new MethodDefinition("ProjectReadyForOrder03",
                MethodAttributes.Assembly|MethodAttributes.Static,m.TypeSystem.Boolean);
            econ.Methods.Add(ready);
            foreach(var p in owned.Parameters) ready.Parameters.Add(new ParameterDefinition(p.Name,p.Attributes,p.ParameterType));
            var il=ready.Body.GetILProcessor();
            var yes=Instruction.Create(OpCodes.Ldc_I4_1);
            foreach(var i in new[]{A(0),A(1),A(2),A(3),Call(owned),Instruction.Create(OpCodes.Brtrue,yes),
                    A(0),A(1),A(2),A(3),Call(Find(m,"Economy","PriceFor")),Instruction.Create(OpCodes.Ldc_I4_0),
                    Instruction.Create(OpCodes.Ceq),Ret(),yes,Ret()}) il.Append(i);
            // Work.Done already uses precisely this predicate. Leave price calculation, time,
            // underlying ownership, points, rank, port and availability checks intact.
            var sites=new Dictionary<string,string[]> {
                {"CareerUi",new[]{"MarkRows","ResearchOnly","Click"}},
                {"ShopUi",new[]{"VisibleUnlock","FillRow","DisplayOrder","OrderPrefix"}},
                {"FleetCatalog",new[]{"GuideShop","PartnerBlock"}},
                {"NationalPorts",new[]{"Studied"}}
            };
            foreach(var site in sites) foreach(var name in site.Value) {
                var f=Find(m,site.Key,name);
                var uses=f.Body.Instructions.Where(i=>i.Operand==owned).ToArray();
                if(uses.Length==0)throw new Exception("Unknown order gate "+site.Key+"."+name);
                foreach(var i in uses)i.Operand=ready;
            }
            var filter=Find(m,"Catalog","Researchable");
            BeforeReturns(filter,()=>new[]{A(0),A(1),Call(Find(m,"Economy","CaptainOwner")),
                Call(type.Methods.Single(x=>x.Name=="ResearchRows")),Instruction.Create(OpCodes.Castclass,filter.ReturnType)});
            var formation=Find(m,"FormationRoster","CaptainFormation");
            BeforeReturns(formation,()=>new[]{A(1),A(2),A(3),Instruction.Create(OpCodes.Ldarg,formation.Parameters[5]),
                Call(type.Methods.Single(x=>x.Name=="GermanRoster"))});
            var start=Find(m,"FleetCatalog","StartOffer");
            var first=start.Body.Instructions[0];il=start.Body.GetILProcessor();
            foreach(var i in new[]{A(0),A(1),A(3),Call(type.Methods.Single(x=>x.Name=="GermanStart")),Instruction.Create(OpCodes.Brfalse,first),
                A(2),Instruction.Create(OpCodes.Ldstr,"dcm90_if_de_tiger"),
                Call(m.ImportReference(typeof(string).GetMethod("op_Equality",new[]{typeof(string),typeof(string)}))),
                Instruction.Create(OpCodes.Brfalse,first),Instruction.Create(OpCodes.Ldc_I4_0),Ret()}) il.InsertBefore(first,i);
            assembly.Write(args[2]);
        }
    }
}
