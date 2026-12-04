using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Reflection;
using System.Reflection.Emit;
using System.Collections.Generic;
using HarmonyLib;

class LanguageTest {
    const BindingFlags All = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    static string Decode(string value) { return Encoding.UTF8.GetString(Convert.FromBase64String(value)); }
    static void Check(bool condition,string name) { if(!condition)throw new Exception(name); }
    static void Main(string[] args) {
        var game=Assembly.LoadFrom(args[0]);
        var korean=Assembly.LoadFrom(args[1]);
        Func<string,Type> ko=name=>korean.GetType("SONSSAM.SeaPower.Korean."+name,true);
        Func<string,Type> gm=name=>game.GetType("DynamicCampaignMod.Core."+name,true);
        var hooks=ko("OverlayHooks");
        using(var stream=(Stream)ko("DictionaryData").GetMethod("Open",All).Invoke(null,null))
            hooks.GetField("Data",All).SetValue(null,ko("TranslationDictionary").GetMethod("Load",All).Invoke(null,new object[]{stream}));
        var getMethod=ko("ReflectionKeys").GetMethod("Find",All);
        var transpiler=hooks.GetMethod("LiteralTranspiler",All);
        var groups=File.ReadAllLines(args[2]).Select(line=>line.Split('\t').Select(Decode).ToArray()).GroupBy(line=>line[0]);
        int matches=0,contexts=0;
        foreach(var group in groups){
            var m=(MethodBase)getMethod.Invoke(null,new object[]{game,group.Key});
            Check(m!=null,"missing method "+group.Key);
            var raw=PatchProcessor.GetOriginalInstructions(m);
            var before=raw.Where(i=>i.opcode==OpCodes.Ldstr).Select(i=>(string)i.operand).ToArray();
            var translated=(IEnumerable<CodeInstruction>)transpiler.Invoke(null,new object[]{raw,m});
            var after=translated.Where(i=>i.opcode==OpCodes.Ldstr).Select(i=>(string)i.operand).ToArray();
            Check(before.Length==after.Length,group.Key);
            foreach(var row in group){
                var indices=Enumerable.Range(0,before.Length).Where(i=>before[i]==row[1]).ToArray();
                Check(indices.Length>0 && indices.All(i=>after[i]==row[2]),group.Key+" mismatch: "+row[1]);matches++;
            }
            contexts++;
        }
        Console.WriteLine("PASS game 1.0.4 original IL, Korean overlay matching and substitutions: "+matches+" pairs across "+contexts+" methods");
        var h=new Harmony("tests.dcm.jointkorean");
        var hold=gm("Sim.ContactBriefing").GetMethod("HoldPortMission",All);
        var port=Activator.CreateInstance(gm("Data.BaseDefinition"),true);
        port.GetType().GetField("name",All).SetValue(port,"트롬쇠");
        h.Patch(hold,transpiler:new HarmonyMethod(transpiler));
        var sentence=(string)hold.Invoke(null,new[]{port});
        Check(sentence.Contains("트롬쇠") && !sentence.Contains("Hold") && !sentence.Contains("destroy"),sentence);
        Console.WriteLine("PASS "+sentence);
        var weather=Activator.CreateInstance(gm("Sim.BattleWeather"),true);
        var describe=weather.GetType().GetMethod("Describe",All);
        weather.GetType().GetField("Clouds",All).SetValue(weather,"Overcast");
        weather.GetType().GetField("Rain",All).SetValue(weather,true);
        h.Patch(describe,transpiler:new HarmonyMethod(transpiler));
        string phrase=(string)describe.Invoke(weather,null);
        Check(phrase.Contains("비")&&phrase.Contains("노트")&&!phrase.Contains("overcast"),phrase);
        Console.WriteLine("PASS "+phrase);
        var screen=ko("Screen216").GetMethod("Display",All);
        foreach(var expected in new [] {
            new[]{"DDG-54 Curtis Wilbur","DDG-54 커티스 윌버"},new[]{"eu_SPY-1D","SPY-1D"},
            new[]{"MISSING TEXT - [SignatureFamilies]DistinctiveNoise","고유 소음"},new[]{"(2022)","(2022)"},
            new[]{"Nuclear-powered guided missile cruiser","핵추진 유도탄 순양함"},
            new[]{"d9_custom_Curtis Wilbur_x","d9_custom_Curtis Wilbur_x"}}){
            var result=(string)screen.Invoke(null,new object[]{expected[0]});
            Check(result==expected[1],expected[0]+" => "+result);
        }
        Console.WriteLine("PASS original Korean display: six names, labels, identifiers and number checks");
    }
}
