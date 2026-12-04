using System;
using System.Linq;
using System.IO;
using System.Reflection;
using System.Reflection.Emit;
using System.Collections.Generic;
using HarmonyLib;
class ShopProbe {
    const BindingFlags Flags=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
    static void Main(string[] a) {
        var stock=Assembly.LoadFrom(a[0]);
        var korean=Assembly.LoadFrom(a[1]);
        Func<string,Type> ko=n=>korean.GetType("SONSSAM.SeaPower.Korean."+n,true);
        var hooks=ko("OverlayHooks");
        using(var stream=(Stream)ko("DictionaryData").GetMethod("Open",Flags).Invoke(null,null))
            hooks.GetField("Data",Flags).SetValue(null,ko("TranslationDictionary").GetMethod("Load",Flags).Invoke(null,new object[]{stream}));
        var yard=stock.GetType("DynamicCampaignMod.UI.Strategy.ProcurementViewModel");
        var tr=hooks.GetMethod("LiteralTranspiler",Flags);
        foreach(var row in new[]{new[]{"get_Header","Shipyard","조선소"},new[]{".ctor","Ships","함정"},new[]{"get_BuildHead","ARRIVES","도착"},new[]{"get_RequestsTitle","Requests","지원 요청"}}){
            var method=row[0]==".ctor"?(MethodBase)yard.GetConstructors(Flags).Single(m=>m.GetParameters().Length>0):yard.GetMethod(row[0],Flags);
            var original=PatchProcessor.GetOriginalInstructions(method);
            var before=original.Where(x=>x.opcode==OpCodes.Ldstr).Select(x=>(string)x.operand).ToList();
            var localized=((IEnumerable<CodeInstruction>)tr.Invoke(null,new object[]{original,method})).Where(x=>x.opcode==OpCodes.Ldstr).Select(x=>(string)x.operand).ToList();
            int i=before.IndexOf(row[1]);
            if(i<0 || localized[i]!=row[2]) throw new Exception(row[1]);
            Console.WriteLine(row[1]+" -> "+localized[i]);
        }
        var rd=stock.GetType("DynamicCampaignMod.UI.Kit.XamlLoader").GetMethod("Read",Flags);
        string name=stock.GetManifestResourceNames().Single(n=>n.EndsWith("ShipyardWindow.xaml"));
        var post=hooks.GetMethod("XamlReadPostfix",Flags);
        if(a.Length>2)new Harmony("local.qa.shipyard").Patch(rd,postfix:new HarmonyMethod(post));
        string rendered=(string)rd.Invoke(null,new object[]{name});
        if(a.Length==2){object[] call={rendered,name};post.Invoke(null,call);rendered=(string)call[0];}
        if(!rendered.Contains("유닛 도감"))throw new Exception("xaml");
        Console.WriteLine("ShipyardWindow.xaml: 유닛 도감");
    }
}
