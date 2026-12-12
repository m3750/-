using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Runtime.Serialization;
using HarmonyLib;

partial class Verify {
    // No native flags, charts or portraits are rendered by the console runner.
    sealed class BlankImages : System.Runtime.Remoting.Proxies.RealProxy {
        internal BlankImages(Type type) : base(type) {}
        public override System.Runtime.Remoting.Messaging.IMessage Invoke(System.Runtime.Remoting.Messaging.IMessage request) {
            var call=(System.Runtime.Remoting.Messaging.IMethodCallMessage)request;
            var type=((MethodInfo)call.MethodBase).ReturnType;
            object value=type==typeof(void)||!type.IsValueType?null:Activator.CreateInstance(type);
            return new System.Runtime.Remoting.Messaging.ReturnMessage(value,null,0,call.LogicalCallContext,call);
        }
    }
    static void Set(object o, string field, object value) {
        var f=o.GetType().GetField(field,A);
        f.SetValue(o, f.FieldType.IsEnum ? Enum.ToObject(f.FieldType,value) : value);
    }
    static object Read(object o, string key) { return o.GetType().GetProperty(key).GetValue(o,null); }
    static void VerifyDisplay(Assembly stock, Type plugin, string[] args) {
        var start = stock.GetType("DynamicCampaignMod.UI.Start.StartScreenViewModel");
        var def = stock.GetType("DynamicCampaignMod.Core.Data.CampaignDefinition");
        var bindings = plugin.Assembly.GetManifestResourceStream("bindings.tsv");
        using (var reader = new StreamReader(bindings)) {
            string line;
            while ((line = reader.ReadLine()) != null) {
                var rule=line.Split('\t');
                if (rule[0]=="word") continue;
                var parts=rule[0].Split(new[]{"::"},StringSplitOptions.None);
                var type=stock.GetType(parts[0]);
                MethodBase method=parts[1]==".ctor"?(MethodBase)type.GetConstructors(A).Single(c=>!c.IsStatic):type.GetMethod(parts[1],A);
                var info=Harmony.GetPatchInfo(method);
                if (info==null||!info.Owners.Contains("sonssam.korean105.display."+type.Name+"."+parts[1]))
                    throw new Exception("Unpatched display method "+rule[0]);
                var code=PatchProcessor.GetCurrentInstructions(method);
                if(type.Name == "AdmiraltyViewModel" && parts[1] == "BuildDetail") {
                    foreach (var helper in new[]{"FillCommanderHead","FillDetailRest"}) {
                        var child=type.GetMethod(helper,A);
                        if (!Harmony.GetPatchInfo(child).Owners.Contains("sonssam.korean105.display."+type.Name+"."+helper)) throw new Exception("missing "+helper);
                        code.AddRange(PatchProcessor.GetCurrentInstructions(child));
                    }
                }
                if (!code.Any(i=>i.opcode==OpCodes.Ldstr&&(string)i.operand==D(rule[2]))) throw new Exception("Missing string in executable method "+rule[0]+" "+D(rule[1]));
            }
        }
        Check(true,"all method-specific translations present in patched stock IL");
        var officialPath=Path.Combine(Path.GetDirectoryName(args[2]),"dynamic_campaigns","atlantic_1972_hold_the_gap","campaign.json");
        // This stripped-down Mono runner has no System.Data provider. The input is a game campaign.
        var contracts=Assembly.Load("Newtonsoft.Json").GetType("Newtonsoft.Json.Serialization.DefaultContractResolver");
        var builtins=contracts.GetField("BuiltInConverters",A);
        var original=(Array)builtins.GetValue(null);
        var kept=original.Cast<object>().Where(c=>!new[]{"BinaryConverter","DataSetConverter","DataTableConverter","EntityKeyMemberConverter"}.Contains(c.GetType().Name)).ToArray();
        var available=Array.CreateInstance(original.GetType().GetElementType(),kept.Length);
        Array.Copy(kept,available,kept.Length);
        builtins.SetValue(null,available);
        var official=def.GetMethod("Load",A).Invoke(null,new object[]{officialPath});
        var startConstructor=start.GetConstructors(A).Single(c=>!c.IsStatic);
        var pictures=new BlankImages(startConstructor.GetParameters()[5].ParameterType).GetTransparentProxy();
        var store=new BlankImages(startConstructor.GetParameters()[3].ParameterType).GetTransparentProxy();
        var full=startConstructor.Invoke(new object[]{official,null,null,store,null,pictures,null,null,null});
        Check((string)Read(full,"ModesHeading")=="어떤 방식으로 지휘하시겠습니까?" && (string)Read(full,"Dates")=="시작일 1972년 7월 15일","official 1972 start constructor and date");
        Check((string)Read(Read(full,"Career"),"Name")=="경력" && (string)Read(Read(full,"Theatre"),"Name")=="전구 사령관","career and theatre cards");
        var theatreLine=(string)Read(Read(full,"Theatre"),"TheatreLine");
        Check(theatreLine.Contains("대장")&&theatreLine.Contains("함대")&&theatreLine.Contains("전선")&&!theatreLine.Contains("fleet"),theatreLine);
        var modes=((IEnumerable)Read(full,"Difficulties")).Cast<object>().ToList();
        Check(modes.Any(x=>(string)Read(x,"Name")=="보통" && (string)Read(x,"Id")=="Normal"),"actual difficulty menu and selection ID");
        var side=(string)plugin.GetMethod("Phrasing",A).Invoke(null,new object[]{"<LineBreak/><LineBreak/>Your side: NATO and its allies.<LineBreak/><LineBreak/>Dynamic Campaign Mod."});
        Check(side.Contains("아군 진영: 나토와 우방국.")&&side.EndsWith("다이나믹 캠페인 모드."),"Muse official NATO footer");
        var rows=File.ReadAllLines(args[4]).Where(r=>r.StartsWith("menu\t")).Select(r=>r.Split('\t')).ToList();
        var native=FormatterServices.GetUninitializedObject(start);
        var definition=Activator.CreateInstance(def);
        start.GetField("_campaign",A).SetValue(native,definition);
        foreach(var r in rows){
            def.GetField("id",A).SetValue(definition,r[1]);
            start.GetField("<Title>k__BackingField",A).SetValue(native,D(r[3]).Substring(4));
            start.GetField("<Briefing>k__BackingField",A).SetValue(native,D(r[5]));
            var title=D(r[4]); if(title.StartsWith("DCM "))title=title.Substring(4);
            Check((string)Read(native,"Title")==title&&(string)Read(native,"Briefing")==D(r[6]),"start title and briefing "+r[1]);
        }
        def.GetField("id",A).SetValue(definition,"custom");
        Check((string)Read(native,"Briefing")==D(rows.Last()[5]),"custom start briefing preserved");
        var count=start.GetMethod("Count",A);
        Check((string)count.Invoke(null,new object[]{5,"fleet"})=="함대 5" &&
              (string)count.Invoke(null,new object[]{53,"기지"})=="기지 53" &&
              (string)count.Invoke(null,new object[]{2,"front"})=="전선 2" &&
              (string)count.Invoke(null,new object[]{3,"island"})=="3 islands","theatre counts + custom fallback");
        var choiceType=stock.GetType("DynamicCampaignMod.UI.Start.StartChoice");
        var choice=FormatterServices.GetUninitializedObject(choiceType);
        foreach(var pair in new[]{new[]{"Easy","쉬움"},new[]{"Normal","보통"},new[]{"Hard","어려움"}}) {
            choiceType.GetProperty("Id").SetValue(choice,pair[0],null);
            choiceType.GetProperty("Name").SetValue(choice,pair[0],null);
            Check((string)Read(choice,"Name")==pair[1]&&(string)Read(choice,"Id")==pair[0],"difficulty "+pair[0]);
        }
        var groupType=stock.GetType("DynamicCampaignMod.UI.Strategy.ShipyardGroup");
        var group=FormatterServices.GetUninitializedObject(groupType);
        groupType.GetField("Key",A).SetValue(group,"Carriers");
        groupType.GetProperty("Title").SetValue(group,"Carriers",null);
        Check((string)Read(group,"Title")=="항공모함" && (string)groupType.GetField("Key",A).GetValue(group)=="Carriers","shipyard category and internal key");
        var sim=stock.GetType("DynamicCampaignMod.Core.Sim.Admiralty");
        var advisor=FormatterServices.GetUninitializedObject(sim);
        var state=stock.GetType("DynamicCampaignMod.Core.State.CampaignState");
        sim.GetField("_state",A).SetValue(advisor,Activator.CreateInstance(state));
        var port=Activator.CreateInstance(stock.GetType("DynamicCampaignMod.Core.Data.BaseDefinition"));
        port.GetType().GetField("name",A).SetValue(port,"토르스하운");
        var arrival=sim.GetMethod("ArrivesAt",A);
        Check((string)arrival.Invoke(advisor,new object[]{false,port})=="가장 가까운 아군 항구: 토르스하운" &&
              (string)arrival.Invoke(advisor,new object[]{true,port})=="가장 가까운 아군 비행장: 토르스하운" &&
              arrival.Invoke(advisor,new object[]{false,null})==null,"port and airfield with original place, absent destination");
        var stateValue=sim.GetField("_state",A).GetValue(advisor);
        var tree=Activator.CreateInstance(stock.GetType("DynamicCampaignMod.Core.State.CommandTree"));
        var sectorType=stock.GetType("DynamicCampaignMod.Core.Sim.SectorMap");
        var sectors=sectorType.GetMethod("Load",A).Invoke(null,new object[]{Path.GetDirectoryName(officialPath)});
        var bases=(IEnumerable)def.GetField("bases",A).GetValue(official);
        string sectorId=null;
        foreach(var baseRow in bases) {
            var lat=(double)baseRow.GetType().GetField("lat").GetValue(baseRow);
            var lon=(double)baseRow.GetType().GetField("lon").GetValue(baseRow);
            sectorId=(string)sectorType.GetMethod("SectorAt",new[]{typeof(double),typeof(double)}).Invoke(sectors,new object[]{lat,lon});
            if(sectorId!=null) {Set(port,"lat",lat);Set(port,"lon",lon);break;}
        }
        Check(sectorId!=null,"stock campaign sector for port test");
        Set(stateValue,"Command",tree);Set(stateValue,"Mode",1);Set(stateValue,"Sectors",sectors);
        var nodes=(IList)tree.GetType().GetField("Nodes",A).GetValue(tree);
        foreach(var level in new[]{1,2,4,5}){
            var node=Activator.CreateInstance(stock.GetType("DynamicCampaignMod.Core.State.CommandNode"));
            Set(node,"Id",level);Set(node,"Level",level);Set(node,"ParentId",level==1?0:1);
            if(level==2)Set(node,"SectorId",sectorId);
            nodes.Add(node);
        }
        foreach(var row in new[]{
            new[]{"1","False","소속 함대의 주 항구"},new[]{"1","True","소속 함대의 주 비행장"},
            new[]{"4","True","소속 비행장"},new[]{"5","False","소속 함대에서 가장 가까운 항구"}}) {
            Set(tree,"PlayerNodeId",int.Parse(row[0]));
            var result=(string)arrival.Invoke(advisor,new object[]{bool.Parse(row[1]),port});
            Check(result==row[2]+": 토르스하운","native destination "+result);
        }
        Set(stateValue,"Definition",official);
        Set(stateValue,"Now",def.GetField("start").GetValue(official));
        var clock=stock.GetType("DynamicCampaignMod.Core.Sim.TopBarView");
        Revival(stock,plugin,official,stateValue,args);
        Check((string)clock.GetMethod("DayTitle",A).Invoke(null,new[]{stateValue})=="1일차","top bar day 1");
        var proc=stock.GetType("DynamicCampaignMod.UI.Strategy.ProcurementViewModel");
        var codeDetail=PatchProcessor.GetCurrentInstructions(proc.GetMethod("BuildAskDetail",A));
        foreach (var pair in new[]{new[]{"{0:N0}점","390점"},new[]{"허용 {1} 중 {0} 운용","허용 2 중 0 운용"},
                new[]{"{0}시간 뒤 {1} 도착","8시간 뒤 소속 함대에서 가장 가까운 항구: 토르스하운 도착"}}){
            var format=codeDetail.SingleOrDefault(i=>i.opcode==OpCodes.Ldstr&&Equals(i.operand,pair[0]));
            if(format==null)throw new Exception("format "+pair[0]);
            var vals=pair[0].StartsWith("{0:N0}")?new object[]{390}:pair[0].StartsWith("허용")?new object[]{0,2}:new object[]{8,"소속 함대에서 가장 가까운 항구: 토르스하운"};
            Check(string.Format(CultureInfo.InvariantCulture,(string)format.operand,vals)==pair[1],pair[1]);
        }
    }
}
