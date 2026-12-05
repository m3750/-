using System;using System.IO;using System.Linq;using System.Reflection;using System.Runtime.CompilerServices;using System.Collections;using System.Collections.Generic;
class Check {
 const BindingFlags B=BindingFlags.Static|BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public;
 static Assembly a;static Type T(string n){return a.GetType("SeaPower.UnitUnlock."+n,true);}
 static MethodInfo M(string t,string n){return T(t).GetMethods(B).Single(m=>m.Name==n);}
 static object Invoke(string t,string n,params object[] x){return M(t,n).Invoke(null,x);}
 static void Set(string t,string n,object x){T(t).GetField(n,B).SetValue(null,x);}
 static void Must(bool v,string why){if(!v)throw new Exception(why);}
 public class Entry {public string unit,nation,side;public int tier;public bool aircraft;public int? limit;}
 public class Def {public string id;public DateTime date;public bool tutorial;public List<Entry> catalogue=new List<Entry>();public List<Side> sides=new List<Side>();}
 public class Side {public string id;public bool aiOnly;public List<string> nations=new List<string>();}
 public class Save{public string mode,nation,player;public Def def,Definition; public DateTime Now; public string PlayerSideId,Mode,CareerNation; public Dictionary<string,int> points=new Dictionary<string,int>();}
 static void Bind(string host,string field,Type type,string from){Set(host,field,type.GetField(from));}
 public static bool Asks(Save s){return s.mode=="Career";}

 static void Main(string[] args){
  a=Assembly.LoadFrom(Path.GetFullPath(args[0]));
  var inner=Assembly.LoadFrom(Path.GetFullPath(args[1]));
  Set("AssetAdmission","Probe",(Func<string,string,bool>)((kind,file)=>true));
  var index=Invoke("LegacyRegistry","Load",Path.GetFullPath(args[2]));
  Set("LegacyRegistry","data",index);
  var rows=(IDictionary)index.GetType().GetField("ByUnit",B).GetValue(index);
  var countries=(IDictionary)index.GetType().GetField("Nations",B).GetValue(index);
  Console.WriteLine("physical rows: "+String.Join(" ",rows.Keys.Cast<string>()));
  foreach(var field in new[]{"mode","player","careerNation","def"})Bind("Economy",field,typeof(Save),field=="careerNation"?"nation":field);
  foreach(var p in new[]{new[]{"date","date"},new[]{"scenarioId","id"},new[]{"tutorial","tutorial"},new[]{"factions","sides"}})Bind("Economy",p[0],typeof(Def),p[1]);
  foreach(var p in new[]{new[]{"sideId","id"},new[]{"sideAI","aiOnly"},new[]{"nations","nations"}})Bind("Economy",p[0],typeof(Side),p[1]);
  foreach(var f in new[]{"unit","side","nation"})Bind("Catalog",f,typeof(Entry),f);
  Bind("Catalog","id",typeof(Def),"id");
  foreach(var q in new[]{new[]{"def","def"},new[]{"player","player"},new[]{"careerNation","nation"}})Bind("Catalog",q[0],typeof(Save),q[1]);
  foreach(var q in new[]{new[]{"startDate","date"},new[]{"allEntries","catalogue"},new[]{"tut","tutorial"},new[]{"sides","sides"}})Bind("Catalog",q[0],typeof(Def),q[1]);
  foreach(var q in new[]{new[]{"sid","id"},new[]{"ai","aiOnly"},new[]{"nations","nations"}})Bind("Catalog",q[0],typeof(Side),q[1]);
  foreach(var q in new[]{new[]{"cap","limit"},new[]{"tier","tier"},new[]{"airFlag","aircraft"}})Bind("Catalog",q[0],typeof(Entry),q[1]);
  Set("Catalog","entryType",typeof(Entry));Set("Catalog","asks",typeof(Check).GetMethod("Asks"));
  Set("Plugin","<CareerEnabled>k__BackingField",true);
  var work=inner.GetType("DCM90s.Projects.Work",true);inner.GetType("DCM90s.Projects.Boot",true).GetMethod("Install",B).Invoke(null,null);

  Set("Plugin","<ModernEnabled>k__BackingField",true);
  Bind("Economy","points",typeof(Save),"points");Set("Economy","ready",true);Bind("NationalPorts","scenario",typeof(Def),"id");
  var keyboard=T("OpeningKeyboard");
  var edge=keyboard.GetMethod("Advance",B);
  for(int key=8;key<255;key++){
    var a1=new byte[256];var a2=new byte[256];a2[key]=128;
    Must(!(bool)edge.Invoke(null,new object[]{a1,a2,false}),"inherited key");
    Must(!(bool)edge.Invoke(null,new object[]{a1,a2,true}),"held key");
    a2[key]=1;Must(!(bool)edge.Invoke(null,new object[]{a1,a2,true}),"toggle");
    a2[key]=128;Must((bool)edge.Invoke(null,new object[]{a1,a2,true}),"fresh key "+key);
  }
  foreach(var method in T("CampaignOpening+Session").GetMethods(B).Where(m=>new[]{"KeyDown","Open","Frame","SkipOpeningText","<Abort>m__7"}.Contains(m.Name)))RuntimeHelpers.PrepareMethod(method.MethodHandle);
  var rowType=T("ResearchPolicy+Row");var id=rowType.GetField("Unit",B);var info=inner.GetType("DCM90s.Projects.Info");
  foreach(string nation in new[]{"Soviet","RoC"})foreach(string mode in new[]{"Career","Admiral"}){
    string side=nation=="Soviet"?"red":"blue";
    var d=new Def{id="bungalow.pacific_1985_red_tide",date=new DateTime(1985,1,1)};
    d.sides.Add(new Side{id=side,nations=new List<string>{nation}});d.sides.Add(new Side{id="enemy",aiOnly=true,nations=new List<string>{nation=="Soviet"?"RoC":"Soviet"}});
    var state=new Save{mode=mode,Mode=mode,nation=nation,CareerNation=nation,player=side,PlayerSideId=side,def=d,Definition=d,Now=d.date};state.points[side]=9999;
    Func<object,string,bool> usable=(e,k)=>true;object[] par={state,side,null,new List<Entry>(),usable};
    M("Catalog","ExtendRegistered").MakeGenericMethod(typeof(Entry)).Invoke(null,par);var yard=((IEnumerable<Entry>)par[3]).ToList();
    M("Catalog","Remember").MakeGenericMethod(typeof(Entry)).Invoke(null,new object[]{state,side,yard});
    var projects=((Array)Invoke("Catalog","Researchable",state,side,0)).Cast<object>().ToList();
    Console.WriteLine(nation+" "+mode+" yard="+String.Join(",",yard.Select(e=>e.unit))+" projects="+String.Join(",",projects.Select(r=>id.GetValue(r))));
    var expected=nation=="Soviet"?new[]{"wp_rkr_lider","wp_rkr_brezhnev","wp_bpk_azov","sov_polnocny_c"}:new[]{"roc_ptg_haiou"};
    var page=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(T("ResearchPage"));
    T("ResearchPage").GetField("state",B).SetValue(page,state);T("ResearchPage").GetField("side",B).SetValue(page,side);
    var boardType=inner.GetType("DCM90s.Projects.Board",true);
    var board=Activator.CreateInstance(boardType,B,null,new object[]{page},null);
    var grouped=new List<string>();
    foreach(var fam in (IEnumerable)boardType.GetProperty("Trees",B).GetValue(board,null)){
      var cards=((IEnumerable)fam.GetType().GetProperty("Children",B).GetValue(fam,null)).Cast<object>().ToList();
      var anchor=fam.GetType().GetProperty("Anchor",B).GetValue(fam,null);if(anchor!=null)cards.Add(anchor);
      grouped.AddRange(cards.Select(card=>(string)card.GetType().GetProperty("Unit",B).GetValue(card,null)));
    }
    Console.WriteLine("Research tree cards "+String.Join(",",grouped));
    foreach(var k in expected){
      Must(grouped.Contains(k),"missing family card in rendered view model "+k);
      Must(rows.Contains(k)&&projects.Contains(rows[k]),"missing research "+k);
      var family=(string)info.GetMethod("Family",B).Invoke(null,new[]{rows[k]});
      var parent=work.GetMethod("Parent",B).Invoke(null,new[]{state,side,rows[k]});
      var title=(string)info.GetMethod("Title",B).Invoke(null,new[]{rows[k]});
      Must(title!=null && title.Any(ch=>ch>='가'&&ch<='힣'),"missing Korean title "+k+" "+title);
      var previous=parent==null?"":(string)id.GetValue(parent);
      Console.WriteLine(k+" "+family+" parent="+previous);
      if(k=="wp_rkr_lider") Must(previous=="wp_rkr_brezhnev","Lider parent "+previous);
      if(k=="wp_bpk_azov") Must(previous=="d9_wp_bpk_kara_6ec3d8","Azov parent "+previous);
      if(k=="wp_rkr_brezhnev") Must(previous.Contains("kirov"),"1293 parent "+previous);
      Must(!String.IsNullOrEmpty(family),"unassigned");
    }
    foreach(var route in new[]{new[]{"d9_review_1085_wp_bdk_ivan_rogov","sov_polnocny_c","Soviet"},new[]{"d9_review_814_roc_ptg_kuanghua6_preview","roc_ptg_haiou","RoC"}}) {
      if(nation!=route[2])continue;
      Must(projects.Contains(rows[route[0]]),"missing successor "+route[0]);
      var prev=work.GetMethod("Parent",B).Invoke(null,new[]{state,side,rows[route[0]]});
      Must(prev!=null && (string)id.GetValue(prev)==route[1],"wrong successor "+route[0]);
    }
    if(nation=="Soviet"){
      var lider=rows["wp_rkr_lider"];
      Must((bool)work.GetMethod("StudyBlocked",B).Invoke(null,new[]{state,side,lider}),"Lider should need 1293");
      object[] charge={state,side,"wp_rkr_brezhnev",nation,Invoke("Economy","PriceFor",state,side,"wp_rkr_brezhnev",nation),""};
      Must((bool)M("Economy","TryUnlockFor").Invoke(null,charge),"unlock 1293 "+charge[5]);
      Must(!(bool)work.GetMethod("StudyBlocked",B).Invoke(null,new[]{state,side,lider}),"Lider still blocked");
      var labs=(Array)Invoke("ResearchInstitutions","For",state,side);
      var lab=labs.Cast<object>().First(j=>(bool)Invoke("ResearchInstitutions","Applies",j,nation));
      object[] job={state,side,lider,lab};
      int days=(int)work.GetMethod("Days",B).Invoke(null,job),fee=(int)work.GetMethod("Fee",B).Invoke(null,job);
      int before=state.points[side];var message=work.GetMethod("Start",B).Invoke(null,new object[]{state,side,lider,lab,fee,days});
      Must(fee>0 && days>0 && state.points[side]==before-fee,"Lider start "+message);
      state.Now=state.Now.AddDays(days);work.GetMethod("Tick",B).Invoke(null,new object[]{state});
      Must((bool)Invoke("Economy","IsUnlockedFor",state,side,"wp_rkr_lider",nation),"Lider completion");
      Console.WriteLine("Lider project completed after 1293");
    }
    Must(!projects.Contains(rows[nation=="Soviet"?"roc_ptg_haiou":"wp_rkr_lider"]),"enemy leak");
  }
 }
}
