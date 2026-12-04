using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using System.Runtime.Serialization;
using HarmonyLib;
class ScreenshotProbe {
    const BindingFlags Flags=BindingFlags.NonPublic|BindingFlags.Public|BindingFlags.Instance|BindingFlags.Static;
    static void Main(string[] args) {
        var game=Assembly.LoadFrom(args[0]);
        var ko=Assembly.LoadFrom(args[1]);
        var screen=ko.GetType("SONSSAM.SeaPower.Korean.Screen216");
        const string id="sonssam.seapower.dcm.korean.local";
        screen.GetMethod("Install",Flags).Invoke(null,new object[]{game,new Harmony(id),false});
        int rows=0,fail=0;
        foreach(var line in File.ReadAllLines(args[2])) {
            var parts=line.Split('\t'); var key=parts[0].Split('.');
            var ns=key[0]=="LogLineItem"?"Viewer":key[0]=="AwayReportViewModel"?"Report":"Strategy";
            var type=game.GetType("DynamicCampaignMod.UI."+ns+"."+key[0],true);
            var getter=type.GetMethod("get_"+key[1],Flags);
            if(Harmony.GetPatchInfo(getter)==null || !Harmony.GetPatchInfo(getter).Owners.Contains(id))throw new Exception("Hook not installed "+parts[0]);
            
            string actual;
            if(key[1]=="MsgParagraphs"){
                // Noesis creates native brushes in this view's type initializer.
                // Execute the actual registered paragraph postfix on the getter's list.
                var original=new List<string>{parts[1]};
                object[] output={original};
                var postfix=Harmony.GetPatchInfo(getter).Postfixes.Single(p=>p.owner==id).PatchMethod;
                postfix.Invoke(null,output);
                actual=((List<string>)output[0])[0];
                if(original[0]!=parts[1])throw new Exception("Stored message was modified");
            } else {
                var vm=FormatterServices.GetUninitializedObject(type);
                type.GetField("<"+key[1]+">k__BackingField",Flags).SetValue(vm,parts[1]);
                actual=(string)getter.Invoke(vm,null);
            }
            if(parts[2].Split('|').Any(x=>!actual.Contains(x))||parts[3].Split('|').Any(x=>actual.IndexOf(x,StringComparison.OrdinalIgnoreCase)>=0)) {
                Console.Error.WriteLine("FAIL "+(rows+1)+" "+parts[0]+" "+actual); fail++;
            }
            rows++;
        }
        if(fail>0) Environment.Exit(1);
        Console.WriteLine("PASS "+rows+" screen samples via actual DCM getters and runtime-installed hooks, including uppercase paper and saved-message state.");
    }
}
