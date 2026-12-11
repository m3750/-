using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.Serialization;
using System.Runtime.Remoting.Proxies;
using System.Runtime.Remoting.Messaging;
using HarmonyLib;
public class QuoteFixture {
 const BindingFlags B=BindingFlags.Static|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
 static object spec;
 class Catalog:RealProxy {
  public Catalog(Type t):base(t){}
  public override IMessage Invoke(IMessage m){var c=(IMethodCallMessage)m;var f=(MethodInfo)c.MethodBase;
   object v=f.Name=="Ship"?spec:f.Name=="DisplayName"?c.Args[0]:f.ReturnType.IsValueType?Activator.CreateInstance(f.ReturnType):null;
   return new ReturnMessage(v,null,0,c.LogicalCallContext,c);}
 }
 static List<object> NoHome(object def,object state,string side,string nation){return new List<object>();}
 static object Get(object o,string f){return o.GetType().GetField(f,B).GetValue(o);}
 static void Set(object o,string f,object v){o.GetType().GetField(f,B).SetValue(o,v);}
 static object Bare(Type t){return FormatterServices.GetUninitializedObject(t);}
 static void Test(string n,bool v){if(!v)throw new Exception(n);Console.WriteLine("PASS "+n);}
 public static void Run(Assembly native,Assembly yardMod,Assembly addon,object s,object d,string id){
  Func<string,Type>T=n=>native.GetType("DynamicCampaignMod.Core."+n,true);
  Func<string,object>N=n=>Activator.CreateInstance(T(n));
  var a=yardMod.GetType("DCM90s.AlliedYards.Entry");var q=addon.GetType("DCM90s.OrderGate04.Quotes");
  a.GetField("owned",B).SetValue(null,typeof(QuoteFixture).GetMethod("NoHome",B));
  var port=N("Data.BaseDefinition");Set(port,"id","denhelder");Set(port,"side","blue");Set(port,"nation","Netherlands");
  var k=port.GetType().GetField("kind");k.SetValue(port,Enum.Parse(k.FieldType,"Port"));
  ((IList)Get(d,"bases")).Add(port);((IDictionary)Get(d,"yards"))["Netherlands"]="denhelder";((IDictionary)Get(s,"BaseOwner"))["denhelder"]="blue";
  spec=N("Data.ShipSpec");var db=new Catalog(T("Data.IUnitCatalog")).GetTransparentProxy();
  var yards=Activator.CreateInstance(T("Sim.Shipyards"),new[]{s,db});
  var adm=Bare(T("Sim.Admiralty"));Set(adm,"_state",s);Set(adm,"_catalog",db);Set(adm,"Yards",yards);
  var sim=Bare(T("Sim.CampaignSim"));Set(sim,"State",s);Set(sim,"Admiralty",adm);Set(sim,"Shipyards",yards);
  var vmType=native.GetType("DynamicCampaignMod.UI.Strategy.ProcurementViewModel");var vm=Bare(vmType);Set(vm,"_sim",sim);
  var item=N("Data.CatalogueEntry");Set(item,"unit",id);Set(item,"nation","Germany");Set(item,"side","blue");Set(item,"cost",25);
  var r=N("Sim.RequestClass");Set(r,"Entry",item);Set(r,"Unit",id);Set(r,"Nation","Germany");Set(r,"Count",1);Set(r,"Open",true);Set(r,"Cost",25);Set(vm,"_asked",r);Set(vm,"_selected",item);
  var hp=Harmony.GetPatchInfo(vmType.GetMethod("AskSelected",B));Test("actual UI click hook installed",hp!=null&&System.Linq.Enumerable.Contains(hp.Owners,"dcm90s.balance105.quote"));
  var holders=(IDictionary)Get(s,"BaseOwner");
  holders["denhelder"]="red";
  Test("no friendly port stops click",!(bool)q.GetMethod("BeforeClick",B).Invoke(null,new[]{vm}));
  Test("rejected click created no order",((IList)Get(s,"BuildOrders")).Count==0);
  holders["denhelder"]="blue";
  var flags=new object[]{vm,null};
  q.GetMethod("BeforeDraw",B).Invoke(null,flags);Test("display quote has source",flags[1]!=null);
  Test("displayed row costs 32",(int)Get(r,"Cost")==32);Set(vm,"_cost",32);q.GetMethod("AfterDraw",B).Invoke(null,flags);
  q.GetMethod("BeforeDraw",B).Invoke(null,flags);Test("repeated drawing still 32",(int)Get(r,"Cost")==32);q.GetMethod("AfterDraw",B).Invoke(null,flags);
  Test("same quote confirmed",(bool)q.GetMethod("BeforeClick",B).Invoke(null,new[]{vm}));
  object[] begin={adm,r,null};a.GetMethod("Begin",B).Invoke(null,begin);Test("original Begin finds correct yard",a.GetField("chosen",B).GetValue(null)==port);
  Test("quote has not debited wallet",(int)((IDictionary)Get(s,"Points"))["blue"]==184);
  Set(s,"Now",new DateTime(1972,7,22,0,0,1));
  var command=N("State.CommandTree");Set(s,"Command",command);Set(command,"PlayerNodeId",141);
  var node=N("State.CommandNode");Set(node,"Id",141);var level=node.GetType().GetField("Level");
  level.SetValue(node,Enum.Parse(level.FieldType,"TaskGroup"));((IList)Get(command,"Nodes")).Add(node);
  Set(adm,"<NoCounterRoll>k__BackingField",true);
  var ask=adm.GetType().GetMethod("Ask",B);
  Set(r,"Open",false);var lowRank=ask.Invoke(adm,new object[]{r,false});Set(r,"Open",true);
  Test("closed rank row stays refused",Get(lowRank,"Order")==null&&((IList)Get(s,"BuildOrders")).Count==0);
  var wallet=(IDictionary)Get(s,"Points");wallet["blue"]=31;
  var poor=ask.Invoke(adm,new object[]{r,false});
  Test("insufficient funds never charged",Get(poor,"Order")==null&&(int)wallet["blue"]==31&&((IList)Get(s,"BuildOrders")).Count==0);
  wallet["blue"]=184;
  var reply=ask.Invoke(adm,new object[]{r,false});var order=Get(reply,"Order");
  Test("native Ask approves request",order!=null);
  Test("native Grant debits 32 once",(int)((IDictionary)Get(s,"Points"))["blue"]==152);
  Test("one ticket, right destination and cost",((IList)Get(s,"BuildOrders")).Count==1 && (string)Get(order,"YardId")=="denhelder" && (int)Get(order,"Cost")==32);
  var due=(DateTime)order.GetType().GetProperty("Due",B).GetValue(order,null);
  Test("native order not ready before ETA",!(bool)yards.GetType().GetMethod("IsReady",B).Invoke(yards,new[]{order}));
  Set(s,"Now",due.AddSeconds(1));
  var deliver=yards.GetType().GetMethod("Deliver",B);
  var msg=deliver.Invoke(yards,new object[]{order,"denhelder"});Console.WriteLine("deliver result="+msg);
  var groups=(IList)Get(s,"TaskForces");int count=0;
  foreach(object g in groups)foreach(object hull in (IList)Get(g,"Ships"))if(Equals(Get(hull,"UnitIni"),id))count++;
  Test("one Albatros arrives, no remaining ticket",count==1&&((IList)Get(s,"BuildOrders")).Count==0);
  deliver.Invoke(yards,new object[]{order,"denhelder"});
  count=0;foreach(object g in groups)foreach(object hull in (IList)Get(g,"Ships"))if(Equals(Get(hull,"UnitIni"),id))count++;
  Test("repeat delivery gives no additional hull or debit",count==1&&(int)((IDictionary)Get(s,"Points"))["blue"]==152);
 }
}
