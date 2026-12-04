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
 static void Matrix(Assembly inner,IDictionary unitRows,object index,List<string[]> list){
  var countries=(IDictionary)index.GetType().GetField("Nations",B).GetValue(index);
  var itemType=T("LegacyRegistry+Item");var listType=typeof(List<>).MakeGenericType(itemType);
  foreach(var q in new[]{new[]{"def","def"},new[]{"player","player"},new[]{"careerNation","nation"}})Bind("Catalog",q[0],typeof(Save),q[1]);
  foreach(var q in new[]{new[]{"startDate","date"},new[]{"allEntries","catalogue"},new[]{"tut","tutorial"},new[]{"sides","sides"}})Bind("Catalog",q[0],typeof(Def),q[1]);
  foreach(var q in new[]{new[]{"sid","id"},new[]{"ai","aiOnly"},new[]{"nations","nations"}})Bind("Catalog",q[0],typeof(Side),q[1]);
  foreach(var q in new[]{new[]{"cap","limit"},new[]{"tier","tier"},new[]{"airFlag","aircraft"}})Bind("Catalog",q[0],typeof(Entry),q[1]);
  Set("Catalog","entryType",typeof(Entry));Set("Catalog","asks",typeof(Check).GetMethod("Asks"));
  Set("Plugin","<CareerEnabled>k__BackingField",true);
  var work=inner.GetType("DCM90s.Projects.Work",true);inner.GetType("DCM90s.Projects.Boot",true).GetMethod("Install",B).Invoke(null,null);
  int count=0;
  foreach(var scen in File.ReadAllLines("matrix.tsv"))foreach(var mode in new[]{"Career","Admiral"}){
   var q=scen.Split('\t');int year=int.Parse(q[1]);string who=q[2],nation=q[3];string[] allies=q[4].Split(',');
   var d=new Def{id=q[0],date=new DateTime(year,1,1)};d.sides.Add(new Side{id=who,nations=allies.ToList()});d.sides.Add(new Side{id="enemy",aiOnly=true,nations=new List<string>{q[5]}});
   var state=new Save{mode=mode,Mode=mode,nation=nation,CareerNation=nation,player=who,PlayerSideId=who,def=d,Definition=d,Now=d.date};state.points[who]=9999;
   Func<string[],bool> active=f=>f[7]=="service" && (bool)Invoke("FormationRoster","CaptainReviewed",f[0]);
   var near=list.Where(f=>f[1]==nation && f[2]!="air" && int.Parse(f[3])>year && int.Parse(f[3])<=year+10 && active(f)).OrderByDescending(f=>int.Parse(f[3])).First();
   var far=list.Where(f=>f[1]==nation && f[2]!="air" && int.Parse(f[3])>year+10 && active(f)).OrderBy(f=>int.Parse(f[3])).First(f=>f[0].Split('_').Last()!=near[0].Split('_').Last());
   var air=list.First(f=>f[1]==nation && f[2]=="air" && int.Parse(f[3])>year+10 && active(f));
   var ally=list.First(f=>allies.Contains(f[1]) && f[1]!=nation && f[2]!="air" && int.Parse(f[3])>year && active(f));
   var enemy=list.First(f=>f[1]==q[5] && f[2]!="air" && int.Parse(f[3])>year && active(f));
   var missing=list.First(f=>f[1]==nation && f[2]=="air" && int.Parse(f[3])>year && active(f) && f[0]!=air[0]);
   countries.Clear();
   foreach(var f in new[]{near,far,air,ally,enemy,missing}){
    if(!countries.Contains(f[1]))countries.Add(f[1],Activator.CreateInstance(listType));
    var item=Activator.CreateInstance(itemType,true);
    foreach(var pair in new Dictionary<string,object>{{"Unit",f[0]},{"Nation",f[1]},{"Kind",f[2]},{"Policy",unitRows[f[0]]},{"Year",int.Parse(f[3])},{"Last",int.Parse(f[4])},{"Cap",int.Parse(f[5])}})
     itemType.GetField(pair.Key,B).SetValue(item,pair.Value);
    ((IList)countries[f[1]]).Add(item);
   }
   d.catalogue.Add(new Entry{nation=nation,side=who,unit=far[0]});
   Func<object,string,bool> usable=(e,k)=>((Entry)e).unit!=missing[0];
   object[] par={state,who,null,new List<Entry>(),usable};
   M("Catalog","ExtendRegistered").MakeGenericMethod(typeof(Entry)).Invoke(null,par);var yard=((IEnumerable<Entry>)par[3]).ToList();
   M("Catalog","Remember").MakeGenericMethod(typeof(Entry)).Invoke(null,new object[]{state,who,yard});
   var offered=yard.Select(e=>e.unit).ToList();
   Must(offered.Contains(near[0]) && offered.Contains(far[0]) && offered.Contains(air[0]) && !offered.Contains(missing[0]) && !offered.Contains(enemy[0]) && offered.Contains(ally[0])==(mode=="Admiral"),"real catalogue "+q[0]+" "+mode+" "+String.Join(",",offered));
   var ar=(Array)Invoke("Catalog","Researchable",state,who,0);Must(ar.Cast<object>().Contains(unitRows[far[0]]) && ar.Cast<object>().Contains(unitRows[air[0]]),"future missing in research board");
   var nearRow=unitRows[near[0]];var farRow=unitRows[far[0]];
   Must((bool)work.GetMethod("Direct",B).Invoke(null,new object[]{state,nearRow}) && !(bool)work.GetMethod("Direct",B).Invoke(null,new object[]{state,farRow}),"direct tier");
   int quoted=(int)Invoke("Economy","PriceFor",state,who,near[0],nation);
   object[] debit={state,who,near[0],nation,quoted,""};
   Must(quoted>0 && (bool)M("Economy","TryUnlockFor").Invoke(null,debit) && state.points[who]==9999-quoted,"direct buy "+q[0]+" "+mode+" "+debit[5]);
   Must(!(bool)M("Economy","TryUnlockFor").Invoke(null,debit) && state.points[who]==9999-quoted,"repeat debit");
   foreach(var later in new[]{far,air}){
    object[] early={state,who,later[0],nation,1,""};Must(!(bool)M("Economy","TryUnlockFor").Invoke(null,early) && early[5].ToString().Contains("연구기관") && state.points[who]==9999-quoted,"late purchase guard");
   }
   var labs=(Array)Invoke("ResearchInstitutions","For",state,who);var lab=labs.Cast<object>().First(j=>(bool)Invoke("ResearchInstitutions","Applies",j,nation));
   object[] order={state,who,farRow,lab};int fee=(int)work.GetMethod("Fee",B).Invoke(null,order),days=(int)work.GetMethod("Days",B).Invoke(null,order);
   string msg=(string)work.GetMethod("Start",B).Invoke(null,new object[]{state,who,farRow,lab,fee,days});
   Must(fee>0 && days>0 && state.points[who]==9999-quoted-fee,"actual research order "+msg);
   state.Now=state.Now.AddDays(days);work.GetMethod("Tick",B).Invoke(null,new object[]{state});
   Must((bool)Invoke("Economy","IsUnlockedFor",state,who,far[0],nation),"late research completion");
   count++;
  }
  Console.WriteLine("PASS "+count+" campaign/mode pairs: empty-yard enumeration, paid and researched ships, aircraft, issuer, DB rejection, no duplicate charge");
 }
 static void Main(string[] arg){
  a=Assembly.LoadFrom(Path.GetFullPath(arg[0]));
  if(arg.Length>2 && arg[2]=="jit") {
   foreach(var method in T("FleetCatalog").GetMethods(B).Where(m=>m.DeclaringType==T("FleetCatalog")))RuntimeHelpers.PrepareMethod(method.MethodHandle);
   foreach(var pair in new[]{new[]{"FormationRoster","Append"},new[]{"Catalog","ExtendRegistered"},new[]{"Economy","TryUnlockFor"}}){
    var m=M(pair[0],pair[1]);if(m.IsGenericMethodDefinition)m=m.MakeGenericMethod(typeof(Entry));RuntimeHelpers.PrepareMethod(m.MethodHandle);
   }
  }
  var rowType=T("ResearchPolicy+Row");var index=Activator.CreateInstance(T("LegacyRegistry+Index"),true);
  var byUnit=(IDictionary)index.GetType().GetField("ByUnit",B).GetValue(index);
  var byNation=(IDictionary)index.GetType().GetField("ByCountry",B).GetValue(index);
  var list=File.ReadAllLines("test_registry.tsv").Select(s=>s.Split('\t')).ToList();
  foreach(var f in list){
   var stage=Enum.ToObject(T("ResearchPolicy+Maturity"),f[7]=="fiction"?2:f[7]=="cancelled"?1:0);
   var row=Activator.CreateInstance(rowType,B,null,new object[]{f[1],f[0],f[2]=="air"?"air":"naval",int.Parse(f[3]),f[6]=="1",stage,int.Parse(f[4])},null);
   byUnit.Add(f[0],row);byNation.Add(f[1]+"\t"+f[0],row);
  }
  Set("LegacyRegistry","data",index);Set("Plugin","<ModernEnabled>k__BackingField",true);
  var d=new Def{id="bungalow.atlantic_1972_hold_the_gap",date=new DateTime(1972,7,15)};d.sides.Add(new Side{id="blue",nations=new List<string>{"US","UK"}});
  var state=new Save{mode="Career",player="blue",nation="US",def=d};
  foreach(var pair in new[]{new[]{"mode","mode"},new[]{"player","player"},new[]{"careerNation","nation"},new[]{"def","def"}})Bind("Economy",pair[0],typeof(Save),pair[1]);
  foreach(var p in new[]{new[]{"date","date"},new[]{"scenarioId","id"},new[]{"tutorial","tutorial"},new[]{"factions","sides"}})Bind("Economy",p[0],typeof(Def),p[1]);
  foreach(var p in new[]{new[]{"sideId","id"},new[]{"sideAI","aiOnly"},new[]{"nations","nations"}})Bind("Economy",p[0],typeof(Side),p[1]);
  foreach(var f in new[]{"unit","side","nation"})Bind("Catalog",f,typeof(Entry),f);Bind("Catalog","id",typeof(Def),"id");
  string burke="d9_review_909_usn_ddg_arleigh_burke_flight1_1991";
  Func<string,int,int> cost=(k,y)=>(int)Invoke("FormationRoster","CaptainResearchCost",k,(string)rowType.GetField("Nation",B).GetValue(byUnit[k]),y);
  Func<string,int> atStart=k=>(int)Invoke("FormationRoster","CaptainStartPrice",1972,"US",k,d.id);
  Must(cost(burke,1972)>0 && cost(burke,1985)>0 && atStart(burke)==-1,"Burke paid and after-start");
  var paid=list.First(f=>f[1]=="US" && (bool)Invoke("FormationRoster","CaptainReviewed",f[0]) && atStart(f[0])>0);
  var free=list.First(f=>f[1]=="US" && atStart(f[0])==0);
  string foreign=list.First(f=>f[1]=="UK" && (bool)Invoke("FormationRoster","CaptainReviewed",f[0]))[0];
  var test=new List<Entry>{new Entry{unit="stock"},new Entry{unit=free[0]},new Entry{unit=paid[0]},new Entry{unit=paid[0]},new Entry{unit=foreign},new Entry{unit=burke}};
  var u=typeof(Entry).GetField("unit");var formed=(List<Entry>)Invoke("FormationRoster","CaptainFormation",d,d.id,"US",1972,test,u);
  var marks=T("FormationRoster").GetField("Marks",B).GetValue(null);var markMethod=marks.GetType().GetMethod("TryGetValue");
  object[] paidMark={test[2],null};object[] freeMark={test[1],null};
  Must(formed.Count==3 && (bool)markMethod.Invoke(marks,paidMark) && !(bool)markMethod.Invoke(marks,freeMark),"native fee mark, remove duplicate, foreign and future");
  var mark=paidMark[1];Must((string)mark.GetType().GetField("Nation",B).GetValue(mark)=="US" && mark.GetType().GetField("Def",B).GetValue(mark)==d,"fee owner and scenario");
  var reserved=new HashSet<string>();Invoke("FleetCatalog","ReserveStart",reserved,paid[0],"US",1972,d.id);Must(reserved.Count==0,"scenario not visible cannot reserve paid");
  Invoke("FleetCatalog","ReserveStart",reserved,"stock","US",1972,d.id);Must(reserved.Contains("stock"),"stock reservation");
  Must(object.ReferenceEquals(test,Invoke("FormationRoster","CaptainFormation",d,"tutorial","US",1972,test,u)),"tutorial unchanged");
  var own=new Entry{unit=burke,nation="US",side="blue"};var other=new Entry{unit=foreign,nation="UK",side="blue"};
  var yard=new List<Entry>{own,other};
  state.mode="Admiral";Invoke("Catalog","CaptainYard",yard,state,"blue",d,1972);
  Must((bool)Invoke("Catalog","IsTarget",state,own),"commander sees future research target");
  state.mode="Career";
  if(arg.Length>2 && arg[2]=="jit") {
   RuntimeHelpers.PrepareMethod(M("Catalog","CaptainYard").MethodHandle);
  }
  string future="d9_review_910_usn_ddg_arleigh_burke_flight1_1997";
  Must(cost(future,1972)>0 && cost(future,1985)>0,"1997 outside both campaigns");
  Must((bool)Invoke("Economy","CaptainEligible",burke,1972,state,"blue"),"year bound applies to entry point");
  d.id="bungalow.east_asia_1985";d.date=new DateTime(1985,7,15);
  Must((bool)Invoke("Economy","CaptainEligible",burke,1985,state,"blue"),"1991 allowed in 1985");
  Must((int)Invoke("Economy","CaptainYardPrice",1985,"US",future,state,"blue")>0,"1997 yard price blocked");
  d.id="bungalow.atlantic_1972_hold_the_gap";d.date=new DateTime(1972,7,15);
  // Exercise a real institute order and the completion ledger while the campaign clock stays in 1972.
  var redDef=new Def{id="bungalow.atlantic_1972_red_storm_rising",date=d.date};
  redDef.sides.Add(new Side{id="red",nations=new List<string>{"Soviet"}});
  var red=new Save{mode="Career",Mode="Career",player="red",PlayerSideId="red",nation="Soviet",CareerNation="Soviet",def=redDef,Definition=redDef,Now=d.date};
  red.points.Add("red",9999);
  Bind("Economy","points",typeof(Save),"points");Set("Economy","ready",true);
  Bind("NationalPorts","scenario",typeof(Def),"id");
  string ship=list.First(f=>f[1]=="Soviet" && f[7]=="service" && int.Parse(f[3])>1972 &&
       int.Parse(f[3])>1982 && f[2]!="air" && cost(f[0],1972)>0)[0];
  var rr=new Entry{unit=ship,nation="Soviet",side="red"};
  var redList=new List<Entry>{rr};
  Invoke("Catalog","CaptainYard",redList,red,"red",redDef,1972);
  Must(redList.Count==1 && (bool)Invoke("Catalog","IsTarget",red,rr),"paid ongoing career");
  M("Catalog","Remember").MakeGenericMethod(typeof(Entry)).Invoke(null,new object[]{red,"red",redList});
  var candidates=(Array)Invoke("Catalog","Researchable",red,"red",0);
  Must(candidates.Length==1 && candidates.GetValue(0)==byUnit[ship],"visible to project UI");
  object[] buy={red,"red",ship,"Soviet",cost(ship,1972),""};
  Must(!(bool)M("Economy","TryUnlockFor").Invoke(null,buy) && buy[5].ToString().Contains("연구기관") && red.points["red"]==9999,"instant purchase prevented before debit");
  if(arg.Length>3) {
   AppDomain.CurrentDomain.AssemblyResolve+=(ss,ev)=>new AssemblyName(ev.Name).Name==a.GetName().Name?a:null;
   var inner=Assembly.Load(File.ReadAllBytes(arg[3]));var work=inner.GetType("DCM90s.Projects.Work",true);
   var info=inner.GetType("DCM90s.Projects.Info",true);
   var adopted=(HashSet<string>)info.GetField("Adopted",B).GetValue(null);Must(adopted.Contains(ship),"ship in research tree");
   var options=(Array)Invoke("ResearchInstitutions","For",red,"red");Must(options.Length>0,"institution offered");
   var lab=options.GetValue(0);var row=byUnit[ship];object[] order={red,"red",row,lab};
   int fee=(int)work.GetMethod("Fee",B).Invoke(null,order);
   int days=(int)work.GetMethod("Days",B).Invoke(null,order);
   var qb=inner.GetType("DCM90s.Projects.Board",true);
   var pg=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(T("ResearchPage"));
   T("ResearchPage").GetField("state",B).SetValue(pg,red);T("ResearchPage").GetField("side",B).SetValue(pg,"red");
   var qbInstance=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(qb);
   qb.GetField("host",B).SetValue(qbInstance,pg);
   qb.GetField("picked",B).SetValue(qbInstance,qb.GetMethod("Id",B).Invoke(qbInstance,new object[]{row}));
   qb.GetField("fastResearch",B).SetValue(qbInstance,true);qb.GetField("fastResearchBoard",B).SetValue(null,new WeakReference(qbInstance));
   int fastFee=(int)work.GetMethod("Fee",B).Invoke(null,order),fastDays=(int)work.GetMethod("Days",B).Invoke(null,order);
   Must(fastFee==(fee*3+1)/2 && fastDays==(days+1)/2,"selected lab quote");
   work.GetMethod("Start",B).Invoke(null,new object[]{red,"red",row,lab,fee,days});
   Must(red.points["red"]==9999,"stale quote must not charge");
   Console.WriteLine("PASS actual standard "+fee+"/"+days+" -> rush "+fastFee+"/"+fastDays+" and stale quote");
   fee=fastFee;days=fastDays;
   var txt=work.GetMethod("Start",B).Invoke(null,new object[]{red,"red",row,lab,fee,days});
   Must(red.points["red"]==9999-fee && fee>0 && days>0,"research debit: "+txt);
   object[] progress={red,"red",row};
   Must(!(bool)work.GetMethod("Done",B).Invoke(null,progress) && !(bool)Invoke("Economy","IsUnlockedFor",red,"red",ship,"Soviet"),"not ready at order time");
   red.Now=red.Now.AddDays(days);work.GetMethod("Tick",B).Invoke(null,new object[]{red});
   Must((bool)work.GetMethod("Done",B).Invoke(null,progress) && red.points["red"]==9999-fee,"completion credited once");
   Must((bool)Invoke("Economy","IsUnlockedFor",red,"red",ship,"Soviet") && !(bool)M("Economy","TryUnlockFor").Invoke(null,buy) && buy[5].ToString().Contains("이미"),"request gate recognizes completion without new charge");
   var ca=new Def{id="bungalow.atlantic_1972_hold_the_gap",date=d.date};
   ca.sides.Add(new Side{id="blue",nations=new List<string>{"US","UK"}});ca.sides.Add(new Side{id="red",nations=new List<string>{"Soviet"}});
   var us=new Save{mode="Career",Mode="Career",nation="US",CareerNation="US",PlayerSideId="blue",player="blue",def=ca,Definition=ca,Now=d.date};us.points.Add("blue",9999);
   string s1="d9_usn_dd_spruance_bf3583",s2="d9_usn_dd_spruance_abl_f428f6";
   string otherId=list.First(f=>f[1]=="US" && f[7]=="service" && f[2]=="ship" && int.Parse(f[3])>1972 && int.Parse(f[3])<=1982 && cost(f[0],1972)>0 && !f[0].Contains("spruance"))[0];
   var projectIds=new[]{s1,s2,otherId};
   var projects=projectIds.Select(k=>new Entry{unit=k,side="blue",nation="US"}).ToList();
   // Run the actual research catalogue + manager. Port tests are separate from ledger tests.
   Invoke("Catalog","CaptainYard",projects,us,"blue",ca,1972);
   M("Catalog","Remember").MakeGenericMethod(typeof(Entry)).Invoke(null,new object[]{us,"blue",projects});
   var rawEntry=new Entry{unit="usn_dd_spruance",nation="US",side="blue"};
   var rawYard=new List<Entry>{rawEntry,new Entry{unit=s1,nation="US",side="blue"}};
   Must((bool)Invoke("Catalog","CaptainYard",rawYard,us,"blue",ca,1972) && rawYard.Count==1 && rawYard[0].unit==s1 && (bool)Invoke("Catalog","IsTarget",us,rawYard[0]),"native alias does not duplicate registered project");
   var rawOnly=new List<Entry>{rawEntry};
   Invoke("Catalog","CaptainYard",rawOnly,us,"blue",ca,1972);
   Must(rawOnly.Count==1 && rawOnly[0].unit==s1 && (bool)Invoke("Catalog","IsTarget",us,rawOnly[0]) && rawEntry.unit=="usn_dd_spruance","native stock alias gets project, scenario definition preserved");
   var nativeBurke=new Entry{unit="usn_ddg_arleigh_burke_flight1_1991",nation="US",side="blue"};
   var early=(List<Entry>)Invoke("FormationRoster","CaptainFormation",ca,ca.id,"US",1972,new List<Entry>{nativeBurke},u);
   Must(early.Count==0,"raw 1991 Burke blocked by 1982 limit");
   early=(List<Entry>)Invoke("FormationRoster","CaptainFormation",ca,"bungalow.east_asia_1985","US",1985,new List<Entry>{nativeBurke},u);
   Must(early.Count==1 && early[0].unit==burke && nativeBurke.unit.EndsWith("1991"),"raw Burke cannot bypass 1985 campaign research on first formation");
   var reserve=new HashSet<string>();Must(!(bool)Invoke("FleetCatalog","ReserveYard",reserve,rawEntry.unit,us,"blue",ca,1972) && reserve.Count==0,"parked raw project cannot hide a yard study");
   var ar=(Array)Invoke("Catalog","Researchable",us,"blue",0);
   Must(ar.Length==3,"three registered projects, actual "+ar.Length+" priced "+String.Join(",",projectIds.Select(k=>cost(k,1972).ToString())));
   Func<string,object> rowOf=k=>byUnit[k];
   Func<string,object> parent=k=>work.GetMethod("Parent",B).Invoke(null,new object[]{us,"blue",rowOf(k)});
   Must(parent(s2)==rowOf(s1),"actual Spruance ABL upgrade depends on earlier hull");
   var choices=(Array)Invoke("ResearchInstitutions","For",us,"blue");
   var matching=choices.Cast<object>().Where(c=>(bool)Invoke("ResearchInstitutions","Applies",c,"US")).ToArray();
   Must(matching.Length>=2,"two applicable institutes");
   Func<string,object,string> startJob=(k,c)=>{
       object[] par={us,"blue",rowOf(k),c};int q=(int)work.GetMethod("Fee",B).Invoke(null,par);
       int t=(int)work.GetMethod("Days",B).Invoke(null,par);
       return (string)work.GetMethod("Start",B).Invoke(null,new object[]{us,"blue",rowOf(k),c,q,t});
   };
   var cx=matching[0];var cy=matching[1];
   string status=startJob(s2,cy);Must(us.points["blue"]==9999,"successor blocked before first order "+status);
   status=startJob(s1,cx);int balance=us.points["blue"];Must(balance<9999,"predecessor started "+status);
   status=startJob(otherId,cx);Must(us.points["blue"]==balance && status.Contains("다른 과제"),"same institute refuses another order "+status);
   status=startJob(otherId,cy);Must(us.points["blue"]<balance,"second institute starts independent order "+status);
   balance=us.points["blue"];status=startJob(s2,cy);Must(us.points["blue"]==balance,"no debit while occupied");
   us.Now=us.Now.AddDays(370);work.GetMethod("Tick",B).Invoke(null,new object[]{us});
   status=startJob(s2,cx);Must(us.points["blue"]<balance,"upgrade starts after completion on freed institute "+status);
   var boardType=inner.GetType("DCM90s.Projects.Board",true);
   var page=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(T("ResearchPage"));
   T("ResearchPage").GetField("state",B).SetValue(page,us);T("ResearchPage").GetField("side",B).SetValue(page,"blue");
   var board=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(boardType);boardType.GetField("host",B).SetValue(board,page);
   var viewFilter=boardType.GetNestedTypes(B).Single(t=>t.Name=="<Refresh>c__AnonStorey5");
   var filterInstance=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(viewFilter);
   viewFilter.GetField("$this",B).SetValue(filterInstance,board);
   Must((bool)viewFilter.GetMethod("<>m__1",B).Invoke(filterInstance,new object[]{rowOf(s1)}),"completed research shown even with no seen-jobs history");
   foreach(var yy in new[]{1972,1985}){
       var boundary=list.First(f=>int.Parse(f[3])==yy+10 && cost(f[0],yy)>0);
       var next=list.First(f=>int.Parse(f[3])==yy+11);
       Must(!(bool)Invoke("FleetCatalog","Beyond",boundary[0],yy) && (bool)Invoke("FleetCatalog","Beyond",next[0],yy),"inclusive calendar boundary");
   }
   Must((bool)Invoke("FleetCatalog","Beyond","plan_type_052b_2004",1985),"workshop source ID covered");
   var sovietCard=options.Cast<object>().First(c=>(bool)Invoke("ResearchInstitutions","Applies",c,"Soviet") && !(bool)Invoke("ResearchInstitutions","Applies",c,"US"));
   Must((int)Invoke("FleetCatalog","Opinion",us,"blue",cx,0)==1,"friendly own institute");
   Must((int)Invoke("FleetCatalog","Opinion",us,"blue",sovietCard,0)==-1,"opposing institute");

   var uk=new Save{mode="Career",Mode="Career",nation="UK",CareerNation="UK",PlayerSideId="blue",player="blue",def=ca,Definition=ca,Now=d.date};uk.points.Add("blue",9999);
   var daring=new[]{"d9_review_722_rn_ddg_type45","d9_review_723_rn_ddg_type45_22","d9_review_724_rn_ddg_type45_26"};
   var fleet45=daring.Select(k=>new Entry{unit=k,side="blue",nation="UK"}).ToList();
   Invoke("Catalog","CaptainYard",fleet45,uk,"blue",ca,1972);M("Catalog","Remember").MakeGenericMethod(typeof(Entry)).Invoke(null,new object[]{uk,"blue",fleet45});
   var p45=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(T("ResearchPage"));T("ResearchPage").GetField("state",B).SetValue(p45,uk);T("ResearchPage").GetField("side",B).SetValue(p45,"blue");
   var helper=Assembly.LoadFrom(Path.GetFullPath(arg[4])).GetType("DCM90s.Patch482.Fixes",true);helper.GetField("catalog",B).SetValue(null,T("Catalog"));
   var board45=Activator.CreateInstance(boardType,B,null,new object[]{p45},null);
   Action<string,string> jump=(target,expected)=>{
    helper.GetMethod("Focus",B).Invoke(null,new object[]{board45,uk,"blue",target});
    Must(Equals(boardType.GetField("picked",B).GetValue(board45),"UK/"+expected),"jump to "+expected);
   };
   jump(daring[1],daring[0]);Must(uk.points["blue"]==9999,"navigation free");
   var teacher=((Array)Invoke("ResearchInstitutions","For",uk,"blue")).Cast<object>().First(c=>(bool)Invoke("ResearchInstitutions","Applies",c,"UK"));
   object[] rootStudy={uk,"blue",rowOf(daring[0]),teacher};
   int f45=(int)work.GetMethod("Fee",B).Invoke(null,rootStudy),d45=(int)work.GetMethod("Days",B).Invoke(null,rootStudy);
   work.GetMethod("Start",B).Invoke(null,new object[]{uk,"blue",rowOf(daring[0]),teacher,f45,d45});
   jump(daring[1],daring[0]);uk.Now=uk.Now.AddDays(d45);work.GetMethod("Tick",B).Invoke(null,new object[]{uk});
   jump(daring[1],daring[1]);jump(daring[2],daring[1]);Must(uk.points["blue"]==9999-f45,"one debit");
   Console.WriteLine("PASS Daring 2009 -> 2022 -> 2026, selected project while pending and once completed");
   var pacific=new Def{id="bungalow.pacific_1985_red_tide",date=new DateTime(1985,6,1)};
   pacific.sides.Add(new Side{id="blue",nations=new List<string>{"US","Japan","Australia"}});pacific.sides.Add(new Side{id="red",nations=new List<string>{"Soviet","China"}});
   var america=new Save{mode="Career",Mode="Career",nation="US",CareerNation="US",PlayerSideId="blue",player="blue",def=pacific,Definition=pacific,Now=pacific.date};america.points["blue"]=9999;
   string firstFlight="d9_review_927_usn_ddg_arleigh_burke_flight3_2023", stevens="d9_review_928_usn_ddg_arleigh_burke_flight3_2027";
   var americanRows=new[]{firstFlight,stevens}.Select(k=>new Entry{unit=k,side="blue",nation="US"}).ToList();
   Invoke("Catalog","CaptainYard",americanRows,america,"blue",pacific,1985);M("Catalog","Remember").MakeGenericMethod(typeof(Entry)).Invoke(null,new object[]{america,"blue",americanRows});
   var researchPage=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(T("ResearchPage"));
   T("ResearchPage").GetField("state",B).SetValue(researchPage,america);T("ResearchPage").GetField("side",B).SetValue(researchPage,"blue");
   var pacificBoard=Activator.CreateInstance(boardType,B,null,new object[]{researchPage},null);
   helper.GetMethod("Focus",B).Invoke(null,new object[]{pacificBoard,america,"blue",stevens});
   Console.WriteLine("Ted selected "+boardType.GetField("picked",B).GetValue(pacificBoard)+"; visible: "+string.Join(",",((Array)Invoke("Catalog","Researchable",america,"blue",0)).Cast<object>().Select(t=>t.GetType().GetField("Unit",B).GetValue(t)).Take(10)));
   Must(Equals(boardType.GetField("picked",B).GetValue(pacificBoard),"US/"+firstFlight),"Ted Stevens should select Flight III 2023");
   Must(america.points["blue"]==9999,"no navigation charge");
   Console.WriteLine("PASS Ted Stevens -> Flight III 2023 first, 1985 US captain, no points spent.");
   var gb=((Array)T("ResearchInstitutions").GetField("Cards",B).GetValue(null)).Cast<object>().First(c=>(bool)Invoke("ResearchInstitutions","Applies",c,"UK") && !(bool)Invoke("ResearchInstitutions","Applies",c,"US"));
   Must((int)Invoke("FleetCatalog","Opinion",us,"blue",gb,0)==0 && (int)Invoke("FleetCatalog","Opinion",us,"blue",gb,1)==1,"neutral ally, improved after cooperation");
   var fresh=new Save{mode="Admiral",Mode="Admiral",player="blue",PlayerSideId="blue",def=ca,Definition=ca,Now=d.date};fresh.points["blue"]=9999;
   var both=new List<Entry>{new Entry{unit=s1,nation="US",side="blue"},new Entry{unit=s2,nation="US",side="blue"}};
   Invoke("Catalog","CaptainYard",both,fresh,"blue",ca,1972);M("Catalog","Remember").MakeGenericMethod(typeof(Entry)).Invoke(null,new object[]{fresh,"blue",both});
   inner.GetType("DCM90s.Projects.Boot",true).GetMethod("Install",B).Invoke(null,null);
   Must((bool)work.GetMethod("StudyBlocked",B).Invoke(null,new object[]{fresh,"blue",rowOf(s2)}),"research successor blocked before predecessor");
   int direct=(int)Invoke("Economy","PriceFor",fresh,"blue",s2,"US");object[] pay={fresh,"blue",s2,"US",direct,""};
   Must(direct>0 && (bool)M("Economy","TryUnlockFor").Invoke(null,pay) && fresh.points["blue"]==9999-direct,"near hull can pay directly even before earlier research");
   Matrix(inner,byUnit,index,list);
   var game=Assembly.LoadFile(Path.GetFullPath("DCM.dll"));Invoke("FleetCatalog","InstallFleet",null,game);
   var ce=game.GetType("DynamicCampaignMod.Core.Data.CatalogueEntry",true);var nativeEntry=Activator.CreateInstance(ce);ce.GetField("unit").SetValue(nativeEntry,"plan_type_052b_2019");
   object[] pc={nativeEntry,(int?)null};M("FleetCatalog","Cap").Invoke(null,pc);Must((int)pc[1]==2,"052B cap");
   object[] pool={nativeEntry,new List<string>()};M("FleetCatalog","Pool").Invoke(null,pool);Must(((List<string>)pool[1]).Count==6,"shared 052B pool across variants");
   var gameShip=game.GetType("DynamicCampaignMod.Core.Data.ShipSpec",true);
   var spec=Activator.CreateInstance(gameShip);gameShip.GetField("IniName",B).SetValue(spec,"plan_type_052b_2004");gameShip.GetField("DisplacementT",B).SetValue(spec,5850d);
   object[] empty={spec,null,209,1};M("FleetCatalog","Empty").Invoke(null,empty);Must((int)empty[3]==84,"empty cost native hook using actual game spec");
   empty[3]=77;M("FleetCatalog","Empty").Invoke(null,empty);Must((int)empty[3]==77,"normal empty hull price preserved");
   Must((int)Invoke("FleetCatalog","Hull",539,5850d)==84,"052B empty hull price safeguard");
   Must((string)Invoke("FleetCatalog","LocalLabel","usn_cgn_alaska")=="[IF] 알래스카급 CGN-42","direct screen ID");
   Console.WriteLine("PASS 1972/1985 horizon, real family order + payment, shared lab exclusivity and reuse, three opinions, hull cap + alias pool + display label");
   Console.WriteLine("PASS red 1972 post-start research, order/debit, clock completion, request ownership: "+ship+" fee "+fee+" days "+days);
  }
  var result=new List<string>();
  foreach(var f in list)foreach(int year in new[]{1972,1985}){
   int price=cost(f[0],year);int setup=(int)Invoke("FormationRoster","CaptainStartPrice",year,f[1],f[0],year==1972?d.id:"bungalow.east_asia_1985");
   bool later=(bool)Invoke("FormationRoster","CaptainLater",byUnit[f[0]],year);
   var rule=Invoke("CuratedRoster","Get",f[0]);string src=rule==null?"":(string)rule.GetType().GetField("Source",B).GetValue(rule);
   result.Add(string.Join("\t",new[]{f[0],year.ToString(),price.ToString(),setup.ToString(),later?"1":"0",src??"",rule==null?"-":rule.GetType().GetField("Year",B).GetValue(rule).ToString()}));
   if((bool)Invoke("FormationRoster","CaptainReviewed",f[0])){
     int service=int.Parse(f[3]);
     if(service>year){
        Must(price>0 && (service<=year+10?setup==price:setup<0),"naval tier "+f[0]+" "+price+" "+setup);
     }
    }
  }
  File.WriteAllLines(arg[1],result);
  Console.WriteLine("PASS "+list.Count+" registry entries, "+(list.Count*2)+" prices, native/paid/foreign/duplicate/future/registry gates. Example "+paid[0]+" "+atStart(paid[0])+"; Burke "+cost(burke,1972));
 }
}
