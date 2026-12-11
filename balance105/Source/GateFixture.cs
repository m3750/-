using System;
using System.IO;
using System.Collections;
using System.Reflection;
using System.Runtime.Serialization;
using System.Linq;
class GateFixture {
 const BindingFlags B=BindingFlags.Static|BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public;
 static Assembly host,native;
 static Type H(string s){return host.GetType("SeaPower.UnitUnlock."+s,true);}
 static Type N(string s){return native.GetType("DynamicCampaignMod.Core."+s,true);}
 static object New(Type t){return Activator.CreateInstance(t,true);}
 static object Get(object o,string f){return o.GetType().GetField(f,B).GetValue(o);}
 static void Set(object o,string f,object v){o.GetType().GetField(f,B).SetValue(o,v);}
 static object Call(Type t,string n,params object[] a){return t.GetMethod(n,B).Invoke(null,a);}
 static void Check(string n,bool v){if(!v)throw new Exception(n);Console.WriteLine("PASS "+n);}
 static object Row(object idx,string id,int year,int last) {
  var r=FormatterServices.GetUninitializedObject(H("ResearchPolicy+Row"));Set(r,"Nation","Germany");Set(r,"Unit",id);Set(r,"Field","naval");Set(r,"ServiceYear",year);Set(r,"LastYear",last);
  ((IDictionary)Get(idx,"ByCountry"))["Germany\t"+id]=r;((IDictionary)Get(idx,"ByUnit"))[id]=r;return r;
 }
 public static void Main(string[] args) {
  native=Assembly.LoadFrom(args[0]);host=Assembly.LoadFrom(args[1]);var addon=Assembly.LoadFrom(args[2]);
  var ports=H("NationalPorts");var policy=H("ResearchPolicy");var eco=H("Economy");
  var s=New(N("State.CampaignState"));var d=New(N("Data.CampaignDefinition"));Set(s,"Definition",d);
  Set(d,"id","bungalow.atlantic_1972_hold_the_gap");Set(d,"start",new DateTime(1972,7,1));Set(s,"PlayerSideId","blue");Set(s,"CareerNation","Germany");
  var mode=s.GetType().GetField("Mode");mode.SetValue(s,Enum.Parse(mode.FieldType,"Career"));
  var side=New(N("Data.SideDefinition"));Set(side,"id","blue");Set(side,"aiOnly",false);var ns=side.GetType().GetField("nations");
  if(ns.FieldType.IsArray)ns.SetValue(side,new[]{"Germany"});else ((IList)Get(side,"nations")).Add("Germany");
  ((IList)Get(d,"sides")).Add(side);((IDictionary)Get(s,"Points"))["blue"]=184;
  Call(eco,"Bind",s.GetType());eco.GetField("ready",B).SetValue(null,true);
  ports.GetField("date",B).SetValue(null,d.GetType().GetField("start"));ports.GetField("def",B).SetValue(null,s.GetType().GetField("Definition"));
  var idx=New(H("LegacyRegistry+Index"));H("LegacyRegistry").GetField("data",B).SetValue(null,idx);
  string id="d9_review_105_fgs_cg_albatros";var r=Row(idx,id,1976,2005);var br=Row(idx,"d9_review_206_ger_ffg_bremen",1982,2022);
  Check("host registry looks up exact Albatros row",Call(policy,"Find","Germany",id)==r);
  Check("1972 host price -1",Equals(Call(policy,"Price",1972,"Germany",id),-1));
  Check("1976 host price 0",Equals(Call(policy,"Price",1976,"Germany",id),0));
  Func<object,string,bool> studied=(row,who)=>(bool)Call(ports,"Studied",s,who,row);
  Call(eco,"AfterRead",File.ReadAllText(args[4]),s);
  Check("completed save, unpatched Studied denies",!studied(r,"blue"));
  Console.WriteLine("precheck owned="+Call(eco,"IsUnlockedFor",s,"blue",id,"Germany")+" allowed="+(Call(eco,"Allowed",s,"blue",id,"Germany")!=null));
  Assembly yardMod=null;
  if(args.Length>5){
   yardMod=Assembly.LoadFrom(args[5]);var entry03=yardMod.GetType("DCM90s.AlliedYards.Entry");
   entry03.GetMethod("TriggerEntryPoint").Invoke(New(entry03),null);
   Check("original AlliedYards hooks active",(bool)entry03.GetField("installed",B).GetValue(null));
  }
  var entry=addon.GetType("DCM90s.OrderGate04.Entry");entry.GetMethod("TriggerEntryPoint").Invoke(New(entry),null);
  Check("overlay actually hooked host",Equals(entry.GetField("loaded",B).GetValue(null),true));
  Call(eco,"AfterRead",File.ReadAllText(args[3]),s);Check("July 21 in progress denied",!studied(r,"blue"));
  Call(eco,"AfterRead",File.ReadAllText(args[4]),s);Check("July 22 completed allowed",studied(r,"blue"));
  Check("other side denied",!studied(r,"red"));Check("unfinished Bremen denied",!studied(br,"blue"));
  var bans=(IDictionary)H("ReviewedCampaignResearch").GetField("ExcludedYears",B).GetValue(null);
  object prev=bans[id];bans[id]=new[]{1972};Check("overlapping explicit year exclusion denied",!studied(r,"blue"));
  if(prev==null)bans.Remove(id);else bans[id]=prev;
  Set(r,"LastYear",1971);Check("overlapping retirement denied",!studied(r,"blue"));Set(r,"LastYear",2005);
  Set(d,"start",new DateTime(1976,1,1));Call(eco,"AfterRead",File.ReadAllText(args[3]),s);Check("free route unchanged",studied(r,"blue"));
  Check("points untouched",Equals(((IDictionary)Get(s,"Points"))["blue"],184));
  if(yardMod!=null){
   Set(d,"start",new DateTime(1972,7,1));Call(eco,"AfterRead",File.ReadAllText(args[4]),s);
   QuoteFixture.Run(native,yardMod,addon,s,d,id);
  }
 }
}
