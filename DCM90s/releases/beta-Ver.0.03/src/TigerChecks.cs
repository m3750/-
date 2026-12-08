using System;
using System.IO;
using System.Reflection;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Runtime.Remoting.Proxies;
using System.Runtime.Remoting.Messaging;

class TigerChecks {
    const BindingFlags F=BindingFlags.Instance|BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic;
    const string Tiger="dcm90_if_de_tiger", Alvand="ir_ffg_alvand";
    static Assembly game, host;
    static Type T(string t){return game.GetType("DynamicCampaignMod.Core."+t,true);}
    static object New(Type t){return Activator.CreateInstance(t,true);}
    static object Get(object o,string k){return o.GetType().GetField(k,F).GetValue(o);}
    static void Set(object o,string k,object v){o.GetType().GetField(k,F).SetValue(o,v);}
    static object Call(Type type,string m,params object[] args){return type.GetMethod(m,F).Invoke(null,args);}
    static void Check(string s,bool ok){if(!ok)throw new Exception(s);Console.WriteLine("PASS "+s);}
    class Units:RealProxy {
        public Units():base(T("Data.IUnitCatalog")){}
        public override IMessage Invoke(IMessage msg){
            var call=(IMethodCallMessage)msg;var m=(MethodInfo)call.MethodBase;
            object v=null;
            if(m.Name=="Ship"){v=New(T("Data.ShipSpec"));Set(v,"IniName",call.Args[0]);Set(v,"TypeAbbr","PTG");}
            else if(m.Name=="DisplayName")v=call.Args[0];
            else if(m.Name=="IsSubmarine")v=((string)call.Args[0]).Contains("_ss");
            else if(m.ReturnType.IsValueType)v=Activator.CreateInstance(m.ReturnType);
            return new ReturnMessage(v,null,0,call.LogicalCallContext,call);
        }
    }
    static List<string> Keys(object list){return ((IEnumerable)list).Cast<object>().Select(x=>(string)Get(x,"Unit")).ToList();}
    static void Main(string[] args){
        try{Run(args);}catch(Exception e){Console.Error.WriteLine(e.GetBaseException());Environment.Exit(1);}
    }
    static void Run(string[] args){
        game=Assembly.LoadFrom(args[0]);host=Assembly.LoadFrom(args[1]);
        var json=Assembly.Load("Newtonsoft.Json");
        if(Environment.GetEnvironmentVariable("DCM_QA_PORTABLE")=="1"){
            var resolver=json.GetType("Newtonsoft.Json.Serialization.DefaultContractResolver");
            var converters=resolver.GetField("BuiltInConverters",F);
            var all=(Array)converters.GetValue(null);
            var keep=all.Cast<object>().Where(c=>!new[]{"BinaryConverter","DataSetConverter","DataTableConverter","XmlNodeConverter","EntityKeyMemberConverter"}.Contains(c.GetType().Name)).ToList();
            var filtered=Array.CreateInstance(all.GetType().GetElementType(),keep.Count);
            for(int i=0;i<keep.Count;i++)filtered.SetValue(keep[i],i);
            converters.SetValue(null,filtered);
        }
        var def=json.GetType("Newtonsoft.Json.JsonConvert").GetMethod("DeserializeObject",new[]{typeof(string),typeof(Type)}).Invoke(null,new object[]{File.ReadAllText(args[3]),T("Data.CampaignDefinition")});
        var db=new Units().GetTransparentProxy();
        var career=T("Sim.CareerStarts");
        object[] de={def,db,"Germany"};object[] no={def,db,"Norway"};
        object cached=Call(career,"Catalogue",de);
        var old=Keys(cached);var norway=Keys(Call(career,"Catalogue",no));
        Check("reported Alvand in original German roster",old.Contains(Alvand)&&!old.Contains(Tiger));
        var entry=Assembly.LoadFrom(args[2]).GetTypes().Single(x=>x.Name=="Entry");
        entry.GetMethod("TriggerEntryPoint").Invoke(New(entry),null);
        Check("hotfix registered",Equals(entry.GetField("installed",F).GetValue(null),true));
        var legacy=host.GetType("SeaPower.UnitUnlock.CampaignRules03",true);
        var startClass=career.GetNestedType("StartClass",F);
        var unmodified=Call(legacy,"GermanRoster",cached,Get(def,"id"),"Germany",1972,startClass.GetField("Unit",F));
        Check("old helper accepts native rows without throwing",Object.ReferenceEquals(cached,unmodified));
        var formation=host.GetType("SeaPower.UnitUnlock.FormationRoster",true);
        var harmony=Assembly.Load("0Harmony").GetType("HarmonyLib.Harmony",true);
        var formationHooks=Activator.CreateInstance(harmony,new object[]{"sonssam.seapower.dcm.kotlinunlock.formation"});
        Call(formation,"Install",formationHooks,game);
        var roster=(IList)Call(career,"Catalogue",de);var current=Keys(roster);
        var wanted=new HashSet<string>(old);wanted.Remove(Alvand);wanted.Add(Tiger);
        Check("German starting ships differ only at Alvand",wanted.SetEquals(current)&&current.Count(u=>u==Tiger)==1&&!current.Contains(Alvand));
        Check("roster cache intact and Norway unchanged",Keys(cached).SequenceEqual(old)&&Keys(Call(career,"Catalogue",no)).SequenceEqual(norway));
        var row=roster.Cast<object>().Single(x=>Equals(Get(x,"Unit"),Tiger));
        Check("selectable surface ship with positive standard and bare-hull cost",(int)Get(row,"Price")>0&&(int)Get(row,"EmptyPrice")>0&&!(bool)Get(row,"Submarine")&&!(bool)Get(row,"StandIn"));
        var settings=Get(def,"careerStarts");var station=((IList)Get(settings,"starts")).Cast<object>().Single(x=>Equals(Get(x,"id"),"htg_de_german_bight"));
        var pick=New(T("Sim.CareerStarts+Pick"));
        ((IList)Get(pick,"Units")).Add(Tiger);
        var value=Call(career,"CostOf",def,db,station,"Germany",pick);
        var refused=Call(career,"Refused",def,db,station,"Germany",pick,null,415);
        Check("native confirmation accepts Tiger and charges standard hull",(int)value==(int)Get(row,"Price")&&refused==null);
        var economy=host.GetType("SeaPower.UnitUnlock.Economy",true);
        Call(economy,"Bind",T("State.CampaignState"));economy.GetField("ready",F).SetValue(null,true);
        var state=New(T("State.CampaignState"));Set(state,"Definition",def);Set(state,"PlayerSideId","blue");Set(state,"CareerNation","Germany");
        var mode=state.GetType().GetField("Mode",F);mode.SetValue(state,Enum.Parse(mode.FieldType,"Career"));
        Check("fresh captain has Tiger with zero research cost",Equals(Call(economy,"IsUnlockedFor",state,"blue",Tiger,"Germany"),true)&&Equals(Call(economy,"PriceFor",state,"blue",Tiger,"Germany"),0));
        Check("request screen accepts Tiger without prior research",Equals(Call(economy,"ProjectReadyForOrder03",state,"blue",Tiger,"Germany"),true));
        var cat=host.GetType("SeaPower.UnitUnlock.Catalog",true);var facts=New(cat.GetNestedType("YardFacts",F));Set(facts,"Side","blue");
        var rowType=host.GetType("SeaPower.UnitUnlock.ResearchPolicy+Row",true);
        var rows=Array.CreateInstance(rowType,2);
        int index=0;foreach(var key in new[]{Tiger,"dcm90_if_de_206"}){var r=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(rowType);Set(r,"Unit",key);Set(r,"Nation","Germany");rows.SetValue(r,index++);}
        Set(facts,"Rows",rows);var table=cat.GetField("YardBySave",F).GetValue(null);table.GetType().GetMethod("Add").Invoke(table,new[]{state,facts});
        Check("research tree hides only starter",Keys(Call(cat,"Researchable",state,"blue",0)).SequenceEqual(new[]{"dcm90_if_de_206"}));
        mode.SetValue(state,Enum.Parse(mode.FieldType,"TheatreCommander"));
        Check("theatre commander retains Tiger project",Keys(Call(cat,"Researchable",state,"blue",0)).Count==2);
        Check("theatre commander receives no automatic ownership",Equals(Call(economy,"IsUnlockedFor",state,"blue",Tiger,"Germany"),false));
        mode.SetValue(state,Enum.Parse(mode.FieldType,"Career"));Set(state,"CareerNation","Norway");
        Check("Norwegian captain receives no German Tiger entitlement",Equals(Call(economy,"IsUnlockedFor",state,"blue",Tiger,"Germany"),false));
        Set(state,"CareerNation","Germany");Set(def,"start",new DateTime(1985,1,1));
        Check("other start year retains original ships and projects",Keys(Call(career,"Catalogue",de)).SequenceEqual(old)&&Keys(Call(cat,"Researchable",state,"blue",0)).Count==2);
    }
}
