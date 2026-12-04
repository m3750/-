using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Xml;
using System.Collections.Generic;
using HarmonyLib;

class WindowProbe {
    const BindingFlags All=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
    static XmlDocument Xml(string value){var doc=new XmlDocument();doc.LoadXml(value);return doc;}
    static void Main(string[] args){
        var game=Assembly.LoadFrom(args[0]);
        var korean=Assembly.LoadFrom(args[1]);
        var resultDir=Directory.CreateDirectory(args[2]);
        Func<string,Type> ko=n=>korean.GetType("SONSSAM.SeaPower.Korean."+n,true);
        var hooks=ko("OverlayHooks");
        using(var data=(Stream)ko("DictionaryData").GetMethod("Open",All).Invoke(null,null))
            hooks.GetField("Data",All).SetValue(null,ko("TranslationDictionary").GetMethod("Load",All).Invoke(null,new object[]{data}));
        var loader=game.GetType("DynamicCampaignMod.UI.Kit.XamlLoader").GetMethod("Read",All);
        new Harmony("dcm.tests.windows484").Patch(loader,postfix:new HarmonyMethod(hooks.GetMethod("XamlReadPostfix",All)));
        var names=game.GetManifestResourceNames().Where(n=>n.EndsWith(".xaml")).OrderBy(n=>n).ToArray();
        foreach(string name in names){
            string value=(string)loader.Invoke(null,new object[]{name});
            Xml(value);
            if(value!=(string)loader.Invoke(null,new object[]{name}))throw new Exception("cache "+name);
            File.WriteAllText(Path.Combine(resultDir.FullName,name),value);
        }
        Console.WriteLine("PASS "+names.Length+" window resources loaded via patched game reader, XML parsed and second read stable");
    }
}
