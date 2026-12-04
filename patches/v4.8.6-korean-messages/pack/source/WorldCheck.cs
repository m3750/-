using System;using System.IO;using System.Reflection;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Runtime.Serialization;using System.Runtime.Remoting.Proxies;using System.Runtime.Remoting.Messaging;using HarmonyLib;
class Behavior {
 static object reportPosition;
 static TPoint? Located<TPoint>(string side,int id) where TPoint:struct { return side=="red" && id==1 ? (TPoint?)reportPosition : null; }
 const BindingFlags B=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly g;static Type world=typeof(DCM90s.World.Balance);
 static Type T(string name){return g.GetType("DynamicCampaignMod.Core."+name,true);}
 static object New(string name){return Activator.CreateInstance(T(name),true);}
 static object Raw(string name){return FormatterServices.GetUninitializedObject(T(name));}
 static void Set(object v,string name,object value){v.GetType().GetField(name,B).SetValue(v,value);}
 static object Get(object v,string name){return v.GetType().GetField(name,B).GetValue(v);}
 static object Invoke(Type t,object o,string name,params object[] a){return t.GetMethods(B).Single(m=>m.Name==name && m.GetParameters().Length==a.Length).Invoke(o,a);}
 static object W(string name,params object[] a){return Invoke(world,null,name,a);}
 static object Call(object o,string name,params object[] a){return Invoke(o.GetType(),o,name,a);}
 static void Assert(bool ok,string s){if(!ok)throw new Exception(s);}
 static void Add(object o,string member,object v){((IList)Get(o,member)).Add(v);}
 static object EnumVal(string type,string val){return Enum.Parse(T(type),val);}
 static Type ListType(Type t){return typeof(List<>).MakeGenericType(t);}
 class Catalog:RealProxy {
  public Catalog(Type t):base(t){}
  public override IMessage Invoke(IMessage i){var m=(IMethodCallMessage)i;object value=m.MethodName=="IsSubmarine"?(object)(m.Args[0].ToString()=="sim-sub"):null;return new ReturnMessage(value,null,0,m.LogicalCallContext,m);}
 }
 public class Tab { public string Name,Count,ToolTip;public Action Command;}
 public class Tabs {public List<Tab> Items=new List<Tab>();}
 public class Group {public object Mover,Position,CourseDeg,ShowCommand,ReferenceCommand;public bool Unknown,Deploy;public string Distance,Name,Summary,Tip;public double ZoneNm,SpeedKnots;}
 public class VmBase {protected Action Command(string why,Action a){return a;}}
 public class Vm:VmBase {public object _sim,_engagement;public Tabs Tabs=new Tabs();public List<Group> Enemies=new List<Group>(),Groups=new List<Group>();private void OnGroupsChanged(){W("RefreshSearch",this);}}
 public enum Vis {Visible,Collapsed} public class Marker {public Vis Visibility{get;set;}} public class Layer {public Marker Marker=new Marker(),Zone=new Marker(),Waypoint=new Marker(),Course=new Marker();}
 static object side(string id,int amount){var s=New("Data.SideDefinition");Set(s,"id",id);Set(s,"startingPoints",amount);return s;}
 static void Main(string[] a){try{Run(a);}catch(Exception e){for(;e!=null;e=e.InnerException)Console.Error.WriteLine(e.ToString().Split(new[]{"--->"},StringSplitOptions.None)[0]);Environment.Exit(1);}}
 static void Run(string[] a){
  g=Assembly.LoadFrom(Path.GetFullPath(a[0]));var mod=Assembly.LoadFrom(Path.GetFullPath(a[1]));
  // Exercise the shipped embedded bootstrap rather than registering the test assembly.
  mod.GetType("SeaPower.UnitUnlock.FleetCatalog").GetMethod("InstallFleet",B).Invoke(null,new object[]{new Harmony("test.boot"),g});
  const string owner="seapower.dcm90s.world.480";
  var hooks=Harmony.GetAllPatchedMethods().Count(m=>Harmony.GetPatchInfo(m).Owners.Contains(owner));
  Assert(hooks==28,"embedded bootstrap registered "+hooks);world=AppDomain.CurrentDomain.GetAssemblies().Where(x=>x.GetName().Name=="DCM90s.World").Last().GetType("DCM90s.World.Balance");
  var d=New("Data.CampaignDefinition");var date=new DateTime(1972,7,15);Set(d,"start",date);
  var s=New("State.CampaignState");Set(s,"Definition",d);Set(s,"Now",date);Set(s,"PlayerSideId","blue");
  var blue=side("blue",400);var red=side("red",400);Set(red,"aiOnly",true);Add(d,"sides",blue);Add(d,"sides",red);
  var ev=New("State.ServiceEvent");Set(ev,"Points",350);var service=New("State.ServiceRecord");Add(service,"Events",ev);Set(s,"Service",service);
  var career=New("Data.CareerStartsDefinition");Set(career,"budget",295);Set(d,"careerStarts",career);
  foreach(var id in new[]{"bungalow.atlantic_1972_hold_the_gap","bungalow.atlantic_1972_red_storm_rising","bungalow.east_asia_1985","bungalow.pacific_1985_red_tide"}){
   Set(d,"id",id);foreach(var mode in new[]{"Career","TheatreCommander"})for(int df=0;df<3;df++){
    var opts=New("State.StartOptions");Set(opts,"Mode",EnumVal("State.CampaignMode",mode));Set(opts,"Difficulty",Enum.ToObject(T("State.Difficulty"),df));Set(s,"Difficulty",Get(opts,"Difficulty"));
    if(df==1)Set(opts,"PlayerSideId","blue");
    object[] nativeArgs={d,null,opts};W("PrepareStart",(object)nativeArgs);Assert((int)Call(opts,"StartingPoints",blue)==new[]{820,550,400}[df] && (int)Call(opts,"StartingPoints",red)==new[]{600,400,300}[df],"player vs AI starting points");
    Assert((int)Invoke(T("Sim.CareerStarts"),null,"Budget",d)==415,"career setup");
    Assert((int)Invoke(T("Sim.Awards"),null,"Points",s)==new[]{560,492,437}[df],"XP");
   }
  }
  object[] defaults={d,null,null};W("PrepareStart",(object)defaults);Assert(defaults[2]!=null && (int)Call(defaults[2],"StartingPoints",blue)>(int)Call(defaults[2],"StartingPoints",red),"unconfigured new game");
  var unit=New("Data.CatalogueEntry");Set(unit,"unit","d9_review_512_plan_type_052b_2004");Set(unit,"cost",539);Set(unit,"limit",12);
  int price=(int)Invoke(T("Sim.Shipyards"),null,"CostOf",null,unit);Assert(price<539&&price>119&&(int)Call(unit,"get_Limit")==2,"native price/limit");
  Set(unit,"unit","vanilla-fixture");Assert((int)Invoke(T("Sim.Shipyards"),null,"CostOf",null,unit)==539 && (int)Call(unit,"get_Limit")==12,"baseline unchanged");
  Set(d,"id","tutorial");Assert((int)Invoke(T("Sim.CareerStarts"),null,"Budget",d)==295 && (int)Invoke(T("Sim.Awards"),null,"Points",s)==350,"training unchanged");
  var shared=new List<string>();Set(unit,"unit","d9_ae_ao_teide_5b7cd4");var groupRule=File.ReadLines("balance476/units.tsv").Select(l=>l.Split('\t')).First(cols=>cols[6].Length>0);Set(unit,"unit",groupRule[0]);object[] ppair={unit,shared};W("Pool",ppair);Assert(shared.Count==2&&shared.Contains(groupRule[0]),"alias cap pool");
  Console.WriteLine("PASS actual start, award and shipyard/limit methods; 4 scenarios x 2 modes x 3 difficulties, default and explicit side, AI and training controls; 052B 539 -> "+price);
  Set(d,"id","bungalow.atlantic_1972_hold_the_gap");var rh=Raw("AI.Rhythm");Set(rh,"_state",s);var ai=New("AI.SideAiState");var rhythm=Get(ai,"Rhythm");var peak=New("AI.Peak");Set(peak,"Region","r");var region=New("AI.RegionPace");((IDictionary)Get(rhythm,"Pace")).Add("r",region);
  var target=New("AI.HisGroup");Set(target,"Counted",8d);
  for(int df=0;df<3;df++){
   Set(s,"Difficulty",Enum.ToObject(T("State.Difficulty"),df));Set(s,"Now",date);Set(rhythm,"LastPeakDue",default(DateTime));
   Set(ai,"TakeoverAt",date);
   var actualFirst=(ValueTuple<DateTime,string>)Call(rh,"NextPeak","red",ai);
   Assert(actualFirst.Item1>=date.AddDays(new[]{7,6,5}[df]),"native first scheduler");
   object[] first={rh,ai,ValueTuple.Create(date,"first")};W("Schedule",first);Assert(((ValueTuple<DateTime,string>)first[2]).Item1==date.AddDays(new[]{7,6,5}[df]),"first peak");
   object[] pr={rh,"Peak",100d,true,target};Assert(!(bool)W("Draw",pr),"no early main fleet");
   pr[1]="Everyday";Assert((bool)W("Draw",pr) && (double)pr[2]<100&&!(bool)pr[3],"early patrol");
   Set(s,"Now",date.AddDays(10));pr=new object[]{rh,"Everyday",100d,true,target};Assert((bool)W("Draw",pr)&&Math.Abs((double)pr[2]-new[]{85,96,104}[df])<.001,"mid");
   Set(s,"Now",date.AddDays(22));Set(rhythm,"LastPeakDue",date.AddDays(21));
   object[] late={rh,ai,ValueTuple.Create(date.AddDays(90),"follow")};W("Schedule",late);Assert(((ValueTuple<DateTime,string>)late[2]).Item1==date.AddDays(22+new[]{8,6,5}[df]),"periodic target");
   var actualLater=(ValueTuple<DateTime,string>)Call(rh,"NextPeak","red",ai);
   Assert(actualLater.Item1>=date.AddDays(21+new[]{8,6,5}[df]) && actualLater.Item1<=date.AddDays(22+new[]{8,6,5}[df]),"native periodic schedule");
   pr=new object[]{rh,"Peak",100d,true,target};Assert((bool)W("Draw",pr) && Math.Abs((double)pr[2]-8*new[]{.95,1.10,1.24}[df])<.001,"responsive draw");
   Set(region,"Top",12d);Set(region,"MineTop",10d);Set(region,"StrongestStrength",8d);Set(region,"MineStrongestStrength",7d);
   object[] budget={rh,ai,peak,null};W("PeakBudget",budget);double small=(double)Get(region,"Top");W("PeakEnd",budget[3],null);
   Set(region,"StrongestStrength",24d);budget[3]=null;W("PeakBudget",budget);Assert((double)Get(region,"Top")>small,"observed strength should raise cap");W("PeakEnd",budget[3],null);Assert((double)Get(region,"Top")==12d,"restore limits");
  }
  Console.WriteLine("PASS opening grace / patrol, middle budget, late cadence and regional fleet response across three difficulties");
  var bounds=New("Data.GeoBounds");Set(bounds,"latMin",-3d);Set(bounds,"latMax",3d);Set(bounds,"lonMin",-3d);Set(bounds,"lonMax",3d);
  var map=Invoke(T("Geo.Heightmap"),null,"Made",bounds,(Func<double,double,short>)((x,y)=>-600));var nav=Activator.CreateInstance(T("Geo.NavGrid"),B,null,new object[]{map,bounds},null);
  var b=Raw("Sim.Battles");Set(b,"_state",s);Set(b,"_nav",nav);Set(b,"_catalog",new Catalog(T("Data.IUnitCatalog")).GetTransparentProxy());
  var sim=Raw("Sim.CampaignSim");Set(sim,"State",s);Set(sim,"Battles",b);Set(sim,"Nav",nav);
  var e=New("State.Engagement");Set(e,"PlayerSideId","blue");Set(e,"EnemySideId","red");Set(e,"At",date);
  var point=Activator.CreateInstance(T("Geo.GeoPoint"),new object[]{0d,0d});var enemyPoint=Activator.CreateInstance(T("Geo.GeoPoint"),new object[]{0d,.92d});Set(e,"Point",point);
  var ours=New("State.TaskForce");Set(ours,"SideId","blue");Set(ours,"Id",1);Set(ours,"Position",point);Add(e,"Contacts",ours);
  var enemy=New("State.TaskForce");Set(enemy,"SideId","red");Set(enemy,"Id",2);Set(enemy,"Position",enemyPoint);var hull=New("State.Hull");Set(hull,"UnitIni","sim-sub");Add(enemy,"Ships",hull);Add(e,"Contacts",enemy);
  Add(s,"TaskForces",ours); Add(s,"TaskForces",enemy);
  var context=New("AI.AiContext");Set(context,"State",s);Set(context,"Ai",ai);
  var orders=Activator.CreateInstance(T("Sim.Orders"),B,null,new object[]{s,nav,null,Get(b,"_catalog")},null);
  Set(context,"Orders",orders);
  var locate=context.GetType().GetField("Locate",B);
  locate.SetValue(context,Delegate.CreateDelegate(locate.FieldType,typeof(Behavior).GetMethod("Located",B).MakeGenericMethod(T("Geo.GeoPoint"))));
  var chase=New("AI.InterceptTask");Set(chase,"MoverId",2);Set(chase,"TargetId",1);Set(chase,"Since",Get(s,"Now"));Set(hull,"Fuel",1d);
  var waypoint=New("State.RoutePoint");Set(waypoint,"Point",enemyPoint);Add(enemy,"Route",waypoint);
  foreach(double latitude in new[]{0d,1.25d}) {
   reportPosition=Activator.CreateInstance(T("Geo.GeoPoint"),new object[]{latitude,0d});Set(ours,"Position",reportPosition);
   bool active=(bool)Call(chase,"Execute",context);
   var route=(IList)Get(enemy,"Route");
   Assert(active && route.Count>0 && Equals(Get(route[route.Count-1],"Point"),reportPosition),"native chase failed to update route");
  }
  for(int di=0;di<3;di++){
   Set(s,"Difficulty",Enum.ToObject(T("State.Difficulty"),di));
   foreach(int days in new[]{0,14,26,38,50}){
    Set(s,"Now",date.AddDays(days));object[] args={s,100.0};W("DayShare",args);
    double expected=100+Math.Max(0,Math.Min(1,(days-14)/24.0))*new[]{12d,20d,28d}[di];
    Assert(Math.Abs((double)args[1]-expected)<1e-6,"world growth "+days);
   }
  }
  Console.WriteLine("PASS strategic AI InterceptTask.Execute re-aimed actual fleet route to two reported locations; DayShare ramp 0/14/26/38/50 in three difficulties.");
  var ranges=T("State.ContactRanges").GetField("OpenSea",B).GetValue(null);Set(e,"Ranges",ranges);
  var vm=new Vm{_sim=sim,_engagement=e};var row=new Group{Mover=enemy};vm.Enemies.Add(row);vm.Groups.Add(new Group{Mover=ours,Position=point,Deploy=true});W("Deployment",vm);
  Assert(vm.Tabs.Items.Count==3&&vm.Tabs.Items[1].Count=="선택","default and controls");
  var pp=(IList)Activator.CreateInstance(ListType(T("Geo.GeoPoint")));pp.Add(point);
  foreach(int nm in new[]{10,20,40}){
   vm.Tabs.Items.First(t=>t.Name.Contains(nm.ToString())).Command();Assert(vm.Tabs.Items.Count(t=>t.Count=="선택")==1,"exclusive choice");
   var picked=Call(b,"EnemyStart",e,enemy,pp);var start=Call(b,"StandOffStart",e,enemy,picked,pp,pp);double miss=(double)Invoke(T("Geo.GeoPoint"),null,"DistanceNm",row.Position,start);Assert(miss>.01 && miss<row.ZoneNm,"chosen tactical start inside search circle "+nm+" error "+miss);double distance=(double)Invoke(T("Geo.GeoPoint"),null,"DistanceNm",point,start);
   Assert(Math.Abs(distance-nm)<.02 && ReferenceEquals(ranges,Get(e,"Ranges")),"native sea approach "+nm+" -> "+distance);
  }
  Assert(row.ZoneNm==30 && row.Unknown,"offset uncertainty");
  var mapItem=new Layer();W("Ring",row,mapItem);Assert(mapItem.Zone.Visibility==Vis.Visible && mapItem.Marker.Visibility==Vis.Collapsed,"uncertainty ring");
  var forecast=Invoke(T("Sim.ContactBriefing"),null,"Believed",sim,e,enemy,null);Assert(Equals(Get(forecast,"Item1"),row.Position) && (double)Get(forecast,"Item2")==30,"briefing estimate");
  var plan=New("State.BattlePlan");Set(plan,"Engagement",e);var u=New("State.BattleUnit");Set(u,"SideId","red");Set(u,"Tag","enemy");Set(u,"Kind",EnumVal("State.BattleUnitKind","Submarine"));Set(u,"Tracked",true);Add(plan,"Units",u);Call(b,"MarkTracks",plan);Assert(!(bool)Get(u,"Tracked"),"starting track erased");
  Set(e,"EnemyAttacks",true);vm=new Vm{_sim=sim,_engagement=e};W("Deployment",vm);Assert(vm.Tabs.Items.Count==0,"defending gets no attack controls");
  var read=New("Sim.BattleExit+Readback");var alive=(IDictionary)Activator.CreateInstance(typeof(Dictionary<,>).MakeGenericType(typeof(string),T("Geo.GeoPoint")));alive.Add("enemy",enemyPoint);Set(read,"Alive",alive);var v=New("Sim.BattleExit+LeaveVerdict");
  Set(v,"Free",true);Set(read,"Hours",.75d);W("ExitVerdict",plan,read,v);Assert(!(bool)Get(v,"Free"),"chase at 45min");
  Set(v,"Free",true);Set(read,"Hours",1.5d);W("ExitVerdict",plan,read,v);Assert((bool)Get(v,"Free"),"genuine escape");
  Set(s,"Difficulty",EnumVal("State.Difficulty","Normal"));object[] chance={b,e,1d};W("AvoidChance",chance);Assert((double)chance[2]==.72,"no guaranteed avoidance");object[] avoid={b,e,true};W("AutoAvoid",avoid);Assert(!(bool)avoid[2],"map auto evade");
  Console.WriteLine("PASS native ocean terrain placement 10/20/40 nm, UI selection callbacks, ASW displaced 30-nm estimate / briefing / initial track; attacker/defender, pursuit/escape; embedded "+hooks+" active hooks");
 }
}
