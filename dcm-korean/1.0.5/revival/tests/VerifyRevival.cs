using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Runtime.Serialization;
using HarmonyLib;

partial class Verify {
    static void Revival(Assembly stock, Type plugin, object campaign, object state, string[] args) {
        Func<string,Type> t = name => stock.GetType("DynamicCampaignMod." + name,true);
        const string vm = "UI.Start.CareerSetupViewModel";
        const string adm = "UI.Strategy.AdmiraltyViewModel";
        Func<MethodBase,string,bool> calls = (m,callee) => PatchProcessor.GetCurrentInstructions(m).Any(i =>
            i.opcode == OpCodes.Call && Equals(i.operand,plugin.GetMethod(callee,A)));
        Func<string,string,string> map = (fn,src) => (string)plugin.GetMethod(fn,A).Invoke(null,new object[]{src});
        var word=plugin.GetMethod("DisplayWord",A);
        var sourceDirectory=Path.GetDirectoryName(args[6]);
        int n=0;
        foreach(var r in File.ReadAllLines(Path.Combine(sourceDirectory,"bindings_word_additions.tsv")).Select(s=>s.Split('\t'))) {
            if ((string)word.Invoke(null,new object[]{D(r[1])})!=D(r[2]))throw new Exception("display word "+D(r[1]));
            n++;
        }
        Check(n==34 && map("DisplayWord","Hold")=="Hold" && map("PostureText","Hold")=="대기" &&
            map("PostureText","Custom")=="Custom","34 career words, posture-only Hold and unknown-word fallback");
        foreach(var name in new[]{"Record","Group","get_StrengthName","get_FlawName","get_StrengthKind","get_FlawKind","get_RankTitle","ListModPortraits"})
            Check(calls(t(vm).GetMethod(name,A),"DisplayWord"),"career binding "+name);
        var careerCtor=t(vm).GetConstructors(A).Single(c=>!c.IsStatic);
        var careerCode=PatchProcessor.GetCurrentInstructions(careerCtor);
        foreach(var fld in new[]{"Branch","name"}) {
            var owner = fld=="Branch"?"Background":"TraitDefinition";
            Check(careerCode.Select((i,k)=>new{i,k}).Any(x=>x.i.opcode==OpCodes.Ldfld && x.i.operand is FieldInfo &&
                ((FieldInfo)x.i.operand).DeclaringType.Name==owner && ((FieldInfo)x.i.operand).Name==fld &&
                Equals(careerCode[x.k+1].operand,word)),"career constructor binds "+owner+"."+fld);
        }
        Check(calls(careerCtor,"CareerTitle"),"career campaign title uses official catalog");
        var careerVm=FormatterServices.GetUninitializedObject(t(vm));
        var fixtureDef=Activator.CreateInstance(t("Core.Data.CampaignDefinition"));
        var book=Activator.CreateInstance(t("Core.Data.CommanderBook"));
        var trait=Activator.CreateInstance(t("Core.Data.TraitDefinition"));
        Set(trait,"id","glory_seeker"); Set(trait,"name","Glory-seeker");
        ((IList)book.GetType().GetField("traits",A).GetValue(book)).Add(trait);
        Set(fixtureDef,"commanders",book); Set(careerVm,"_campaign",fixtureDef); Set(careerVm,"_flaw","glory_seeker");
        Check(Equals(Read(careerVm,"FlawName"),"공명심") && Equals(trait.GetType().GetField("name",A).GetValue(trait),"Glory-seeker")
            && Equals(trait.GetType().GetField("id",A).GetValue(trait),"glory_seeker"),"actual trait getter and unchanged trait ID/data");
        var stance=t("Core.State.Stance");
        var source=(string)t("Core.State.CommandRules").GetMethod("Describe",A,null,new[]{stance},null)
            .Invoke(null,new[]{Enum.Parse(stance,"Hold")});
        Check(map("PostureText",source)=="대기","native stance output in current loader configuration");
        var award=PatchProcessor.GetCurrentInstructions(t("UI.CampaignUI").GetMethod("ShowAward",A));
        Check(award.Count(i=>i.opcode==OpCodes.Ldstr && Equals(i.operand,"citation"))==5,"five award window IDs retained");
        foreach(var m in new[]{"MakeOrganigram","FillDetailRest","FillHanded","StateOf"})
            Check(calls(t(adm).GetMethod(m,A),"PostureText"),"posture "+m);
        Check(calls(t(adm).GetMethods(A).Single(m=>m.Name=="FillRow"&&m.GetParameters().Length==4),"PostureText") &&
              calls(t("UI.Mission.MissionPanelViewModel").GetConstructors(A).Single(c=>!c.IsStatic),"PostureText"),"posture row and mission card");
        var row=t("UI.Viewer.RowItem");
        var item=FormatterServices.GetUninitializedObject(row);
        foreach(var kv in new[]{new[]{"Hold","거리 유지"},new[]{"Hold next","다음 구간부터 거리 유지"},new[]{"Close","Close"}}) {
            row.GetProperty("HoldText").SetValue(item,kv[0],null);
            Check(Equals(Read(item,"HoldText"),kv[1]),"battle range "+kv[0]);
        }
        var build=t("Core.Sim.Story").GetMethod("BuildOpening",A);
        var paper=t("Core.Sim.BriefingPaper").GetMethod("Paper",A);
        Check(calls(build,"OpeningText") && calls(paper,"OpeningText") &&
              calls(t("Core.Sim.Admiralty").GetMethod("FirstOrderOf",A),"OrderTitle") &&
              calls(t("UI.Map.AdmiraltyMarks").GetMethod("Mark",A),"OrderTitle"),"all four native story paths");
        var sources=File.ReadAllLines(args[6]).Select(s=>s.Split('\t')).ToList();
        foreach (var r in sources.Where(r=>r[0]=="story.opening")) {
            var en=D(r[1]);var ko=D(r[2]);
            var brief=Activator.CreateInstance(t("Core.Sim.Briefing"));
            var paragraphs=new List<string>{en,"Other campaign text"};
            brief.GetType().GetMethod("Add",A).Invoke(brief,new object[]{"SITUATION",paragraphs});
            string output=(string)paper.Invoke(null,new[]{brief});
            Check(output.Contains(ko)&&output.Contains("Other campaign text")&&!output.Contains(en),"English archived report displayed in Korean");
            var original=(string)brief.GetType().GetMethod("Text",A).Invoke(brief,null);
            Check(original.Contains(en)&&!original.Contains(ko),"archived report source preserved");
            var koOnly=new List<string>{ko};
            Check(ReferenceEquals(koOnly,plugin.GetMethod("OpeningText",A).Invoke(null,new object[]{koOnly})),"already translated paragraph preserved");
        }
        var title=sources.Single(r=>r[0]=="firstOrder.title");
        Check(map("OrderTitle",D(title[1]))==D(title[2])&& map("OrderTitle",D(title[2]))==D(title[2]) &&
              map("OrderTitle","Custom order")=="Custom order","map and first-order exact-match dictionary");
        var markFn=t("UI.Map.AdmiraltyMarks").GetMethod("Mark",A);
        var order=Activator.CreateInstance(t("Core.State.AdmiraltyOrder"));
        Set(order,"Title",D(title[1]));
        var mark=markFn.Invoke(null,new[]{null,order,Activator.CreateInstance(markFn.GetParameters()[2].ParameterType),(object)true});
        Check(Equals(mark.GetType().GetField("Title",A).GetValue(mark),D(title[2])) &&
            Equals(order.GetType().GetField("Title",A).GetValue(order),D(title[1])),"saved English order displayed in Korean with original order preserved");
        var before=Harmony.GetPatchInfo(build).Transpilers.Count;
        plugin.GetMethod("TriggerEntryPoint",A).Invoke(Activator.CreateInstance(plugin),null);
        Check(Harmony.GetPatchInfo(build).Transpilers.Count==before,"repeat entry does not add another story hook");
        Set(state,"PlayerSideId","blue");
        var report=build.Invoke(null,new object[]{state,null});
        var rendered=(string)report.GetType().GetMethod("Text",A).Invoke(report,null);
        Check(sources.Where(r=>r[0]=="story.opening").Any(r=>rendered.Contains(D(r[2]))),"live 1972 campaign data through Story.BuildOpening");
    }
}
