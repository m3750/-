using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Diagnostics;
using System.Runtime.Serialization;
using Mono.Cecil;
using Mono.Cecil.Cil;
class TextCheck {
    const BindingFlags B=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
    static void Main(string[] args) {
        using(var m=ModuleDefinition.ReadModule(args[0])){
            var session=m.GetType("SeaPower.UnitUnlock.CampaignOpening").NestedTypes.Single(t=>t.Name=="Session");
            var text=session.Methods.Single(f=>f.Name=="SkipOpeningText");
            // Replace only the native Noesis handled setter and scene hand-off in the isolated test copy.
            var setter=text.Body.Instructions.Single(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name=="set_Handled");
            setter.Previous.Previous.OpCode=OpCodes.Nop;setter.Previous.OpCode=OpCodes.Nop;setter.OpCode=OpCodes.Nop;setter.Operand=null;
            var finish=session.Methods.Single(f=>f.Name=="Finish");finish.Body=new Mono.Cecil.Cil.MethodBody(finish);
            var il=finish.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldc_I4_1);il.Emit(OpCodes.Stfld,session.Fields.Single(f=>f.Name=="finishing"));il.Emit(OpCodes.Ret);
            var ev=session.Methods.Where(f=>f.HasBody).SelectMany(f=>f.Body.Instructions).Select(i=>i.Operand).OfType<MethodReference>().ToArray();
            foreach(var route in new[]{"add_PreviewTextInput","remove_PreviewTextInput","add_PreviewKeyDown","remove_PreviewKeyDown","Poll"})
                if(!ev.Any(r=>r.Name==route))throw new Exception(route);
            using(var s=new MemoryStream()){
                m.Write(s);var host=Assembly.Load(s.ToArray());var t=host.GetType(session.FullName.Replace('/','+'));
                var gateType=host.GetType("SeaPower.UnitUnlock.OpeningKeyGate");
                foreach(bool ready in new[]{true,false})foreach(bool repeated in new[]{true,false})foreach(bool grace in new[]{true,false}){
                    var x=FormatterServices.GetUninitializedObject(t);var gate=Activator.CreateInstance(gateType,true);
                    t.GetField("gate",B).SetValue(x,gate);t.GetField("elapsed",B).SetValue(x,Stopwatch.StartNew());t.GetField("repeatOpeningText",B).SetValue(x,repeated);
                    if(ready)gateType.GetMethod("Playing",B).Invoke(gate,new object[]{grace?0.0:-3.0});
                    t.GetMethod("SkipOpeningText",B).Invoke(x,new object[]{null,null});
                    if((bool)t.GetField("finishing",B).GetValue(x)!=(ready&&!grace&&!repeated))throw new Exception("text route "+ready+" "+repeated+" "+grace);
                }
            }
        }
        Console.WriteLine("PASS Noesis text path: attachment, detach, readiness, initial grace, repeat suppression, skip.");
    }
}
