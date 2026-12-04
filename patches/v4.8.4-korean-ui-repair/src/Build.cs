using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

class Build484 {
    static string work, terms;
    static ModuleDefinition donor;
    static MethodDefinition AddDisplay(ModuleDefinition mod) {
        var type = Merge.AddType(mod,donor,"DCMKorean483.Captions");
        mod.Resources.Add(new EmbeddedResource("DCM483.display.tsv",ManifestResourceAttributes.Private,File.ReadAllBytes(terms)));
        return type.Methods.Single(m=>m.Name=="Display");
    }
    static void OnReturn(ModuleDefinition mod,string type,string name,MethodDefinition formatter) {
        var method=mod.GetType(type).Methods.Single(m=>m.Name==name);
        if(method.ReturnType.FullName!="System.String")throw new InvalidDataException(method.FullName);
        var body=method.Body.GetILProcessor();
        foreach(var end in method.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()) {
            // Incoming branches to a shared return must also pass through the display formatter.
            end.OpCode=OpCodes.Call;end.Operand=formatter;body.InsertAfter(end,Instruction.Create(OpCodes.Ret));
        }
        BranchSize.Normalize(method);
    }
    static void FormatSignatureResult(ModuleDefinition mod,MethodDefinition formatter) {
        var method=mod.GetType("DCM90s.Patch482.Fixes").Methods.Single(m=>m.Name=="Signature");
        var result=method.Parameters.Last();
        if(result.ParameterType.FullName!="System.String&")throw new InvalidDataException(method.FullName);
        var body=method.Body.GetILProcessor();
        foreach(var end in method.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
            end.OpCode=OpCodes.Ldarg;end.Operand=result;
            var at=end;
            foreach(var step in new[]{Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Ldind_Ref),
                    Instruction.Create(OpCodes.Call,formatter),Instruction.Create(OpCodes.Stind_Ref),Instruction.Create(OpCodes.Ret)}){
                body.InsertAfter(at,step);at=step;
            }
        }
        BranchSize.Normalize(method);
    }
    static void PutResource(ModuleDefinition mod,string name,string file) {
        var old=mod.Resources.Single(r=>r.Name==name);var i=mod.Resources.IndexOf(old);
        mod.Resources[i]=new EmbeddedResource(name,old.Attributes,File.ReadAllBytes(Path.Combine(work,file)));
    }
    static void Korean(ModuleDefinition mod) {
        PutResource(mod,"Screen216.xml","newScreen.xml");PutResource(mod,"TranslationDictionary.104.xml","new104.xml");
        var format=AddDisplay(mod);
        OnReturn(mod,"SONSSAM.SeaPower.Korean.Screen216","Display",format);
        // Some original display bindings bypass the Screen216 typed getters and use the Noesis converter.
        OnReturn(mod,"SONSSAM.SeaPower.Korean.DisplayBridge","Translate",format);
        foreach(var i in mod.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions))
            if(i.OpCode==OpCodes.Ldstr && ((string)i.Operand).StartsWith("DCM_KOREAN_LOCAL_ENTRY_READY 2.2.16"))
                i.Operand=(string)i.Operand+"[DCM90s KO 4.8.4] ";
    }
    static void Nested(ModuleDefinition host,string type,string method,bool projects) {
        var init=host.GetType(type).Methods.Single(m=>m.Name==method);
        var encoded=init.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ldstr && ((string)i.Operand).StartsWith("TVq")).ToArray();
        int seen=0;
        foreach(var blob in encoded)using(var input=new MemoryStream(Convert.FromBase64String((string)blob.Operand)))
        using(var mod=ModuleDefinition.ReadModule(input)){
            if(projects ? mod.GetType("DCM90s.Projects.UnitCard")==null : mod.GetType("DCM90s.Patch482.Fixes")==null)continue;
            var format=AddDisplay(mod);
            if(projects){
                OnReturn(mod,"DCM90s.Projects.Pick","get_Text",format);
                foreach(var name in new[]{"get_Nation","get_Status"})OnReturn(mod,"DCM90s.Projects.UnitCard",name,format);
                OnReturn(mod,"DCM90s.Projects.Board","get_Detail",format);
                OnReturn(mod,"DCM90s.Projects.Board","get_Message",format);
            }else{OnReturn(mod,"DCM90s.Patch482.Fixes","Korean",format);FormatSignatureResult(mod,format);}
            using(var output=new MemoryStream()){mod.Write(output);blob.Operand=Convert.ToBase64String(output.ToArray());}seen++;
        }
        if(seen!=1)throw new InvalidDataException(type+"."+method+" embedded component mismatch");
    }
    static void Main(string[] a) {
        work=a[4];terms=a[3];
        using(donor=ModuleDefinition.ReadModule(a[2]))
        using(var mod=ModuleDefinition.ReadModule(a[0])){
            if(mod.GetType("SONSSAM.SeaPower.Korean.Screen216")!=null)Korean(mod);
            else{Nested(mod,"SeaPower.UnitUnlock.Economy","InitProjects",true);Nested(mod,"SeaPower.UnitUnlock.FleetCatalog","InstallFleet",false);}
            mod.Write(a[1]);
        }
    }
}
