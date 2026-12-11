using System;
using System.Reflection;
using System.Linq;
using System.Collections;
using System.Runtime.Serialization;
using HarmonyLib;
class MinorFixture{
 const BindingFlags B=(BindingFlags)60;
 static object Field(object i,string n){return i.GetType().GetField(n,B).GetValue(i);}
 static void Put(object i,string n,object value){i.GetType().GetField(n,B).SetValue(i,value);}
 static void Check(string n,bool pass){if(!pass)throw new Exception(n);Console.WriteLine("PASS "+n);}
 static void Main(string[] args){
  var native=Assembly.LoadFrom(args[0]);var host=Assembly.LoadFrom(args[1]);var addon=Assembly.LoadFrom(args[2]);
  var plugin=addon.GetType("DCM90s.Balance105.MinorPolicy");
  object entrypoint=Activator.CreateInstance(plugin);plugin.GetMethod("TriggerEntryPoint").Invoke(entrypoint,null);
  Check("minor runtime installed",Equals(plugin.GetField("attached",B).GetValue(null),true));
  var e=host.GetType("SeaPower.UnitUnlock.Economy");var p=host.GetType("SeaPower.UnitUnlock.ResearchPolicy");
  e.GetMethod("InitProjects",B).Invoke(null,null);
  Check("real embedded project fee handler hooked",Equals(plugin.GetField("projectAttached",B).GetValue(null),true));
  var project=((Delegate)e.GetField("ProjectView",B).GetValue(null)).Method.DeclaringType.Assembly;
  var board=project.GetType("DCM90s.Projects.Board");
  var st=native.GetType("DynamicCampaignMod.Core.State.CampaignState");var dt=native.GetType("DynamicCampaignMod.Core.Data.CampaignDefinition");
  var s=Activator.CreateInstance(st);var d=Activator.CreateInstance(dt);
  Put(s,"Definition",d);Put(s,"PlayerSideId","blue");Put(s,"CareerNation","Germany");Put(d,"id","bungalow.atlantic_1972_hold_the_gap");Put(d,"start",new DateTime(1972,7,1));
  var mode=st.GetField("Mode"); mode.SetValue(s,Enum.Parse(mode.FieldType,"Career"));
  e.GetMethod("Bind",B).Invoke(null,new object[]{st});e.GetField("ready",B).SetValue(null,true);
  var rt=p.GetNestedType("Row",B);
  var row=FormatterServices.GetUninitializedObject(rt);Put(row,"Unit","dcm90_if_de_206");Put(row,"Nation","Germany");Put(row,"ServiceYear",1973);Put(row,"LastYear",2011);Put(row,"Derivative",true);Put(row,"Stage",Enum.Parse(rt.GetField("Stage",B).FieldType,"Fictional"));
  var registry=host.GetType("SeaPower.UnitUnlock.LegacyRegistry");var idx=Activator.CreateInstance(registry.GetNestedType("Index",B),true);
  ((IDictionary)Field(idx,"ByCountry"))["Germany\tdcm90_if_de_206"]=row;((IDictionary)Field(idx,"ByUnit"))["dcm90_if_de_206"]=row;registry.GetField("data",B).SetValue(null,idx);
  Func<int,bool,int> q=(cost,time)=>(int)board.GetMethod("AdjustResearchQuote",B).Invoke(null,new object[]{cost,s,"blue",row,time});
  Check("live 1972 price table agrees on 206",Equals(p.GetMethod("Price",B).Invoke(null,new object[]{1972,"Germany","dcm90_if_de_206"}),15));
  Check("quoted project 15 to 12",q(15,false)==12);
  Check("better institute price kept",q(10,false)==10);Check("time, blocked and free intact",q(15,true)==15&&q(-1,false)==-1&&q(0,false)==0);
  var it=native.GetType("DynamicCampaignMod.Core.Data.CatalogueEntry");var item=Activator.CreateInstance(it);Put(item,"unit","dcm90_if_de_tiger");Put(item,"nation","Germany");Put(item,"side","blue");Put(item,"limit",1);
  ((IList)Field(d,"catalogue")).Add(item);
  var yt=native.GetType("DynamicCampaignMod.Core.Sim.Shipyards");var yard=Activator.CreateInstance(yt,new[]{s,null});
  Func<object> lookup=()=>((IEnumerable)yt.GetMethod("CatalogueOf",B).Invoke(yard,new object[]{"blue"})).Cast<object>().First();
  Check("catalogue displays 12; stored limit still 1",Equals(Field(lookup(),"limit"),12)&&Equals(Field(item,"limit"),1));
  var limits=native.GetType("DynamicCampaignMod.Core.Sim.ClassLimits");
  Check("native final cap hook registered",Harmony.GetPatchInfo(limits.GetMethod("Full",B)).Owners.Contains("dcm90s.balance105.captains"));
  var buildT=native.GetType("DynamicCampaignMod.Core.State.CampaignState").GetField("BuildOrders").FieldType.GetGenericArguments()[0];
  var order=Activator.CreateInstance(buildT);Put(order,"UnitIni","dcm90_if_de_tiger");Put(order,"SideId","blue");Put(order,"Count",1);
  var orders=(IList)Field(s,"BuildOrders");orders.Add(order);
  Func<bool> full=()=>(bool)limits.GetMethod("Full",B).Invoke(null,new[]{s,null,item});
  Check("native limit permits another Tiger with one booked",!full());for(int i=1;i<12;i++)orders.Add(order);
  Check("native limit rejects thirteenth Tiger",full());orders.Clear();
  Put(item,"pool","shared");Check("pooled limit intact",Equals(Field(lookup(),"limit"),1));Put(item,"pool",null);
  Put(d,"id","bungalow.east_asia_1985");Put(d,"start",new DateTime(1985,4,1));Put(s,"CareerNation","Argentina");Put(item,"nation","Argentina");Put(item,"unit","d9_review_039_ara_meko360h2");Put(item,"limit",6);
  Check("Argentina 1985 cap 4",Equals(Field(lookup(),"limit"),4));
  Put(d,"id","bungalow.atlantic_1972_hold_the_gap");Put(d,"start",new DateTime(1972,7,1));
  Check("Argentina 1972 cap intact",Equals(Field(lookup(),"limit"),6));
  Check("foreign research cost intact",q(15,false)==15);
  Put(d,"id","bungalow.east_asia_1985");Put(d,"start",new DateTime(1985,4,1));Put(s,"CareerNation","Spain");
  Put(item,"nation","Spain");Put(item,"unit","d9_review_011_ae_ffg_baleares_late");Put(item,"limit",5);
  Put(order,"UnitIni","d9_review_010_ae_ffg_baleares");for(int i=0;i<4;i++)orders.Add(order);
  Check("Spain 4 earlier hulls permit one refit",!full());orders.Add(order);
  Check("Spain 5 earlier hulls block sixth across variants",full());
  var members=(IEnumerable)limits.GetMethod("UnitsOf",B).Invoke(null,new[]{d,lookup()});
  Check("display and order use same Spanish pool",members.Cast<string>().Distinct().Count()==2);orders.Clear();
  Put(s,"CareerNation","Germany");mode.SetValue(s,Enum.Parse(mode.FieldType,"TheatreCommander"));Check("admiral fee intact",q(15,false)==15);
  mode.SetValue(s,Enum.Parse(mode.FieldType,"Career"));
  foreach(var line in System.IO.File.ReadLines(args[3]).Skip(1)){
   var c=line.Split('\t');if(c.Length<8)continue;
   string stage=c[7]=="fiction"?"Fictional":c[7]=="service"?"InService":"NeverBuilt";
   var rr=Activator.CreateInstance(rt,B,null,new object[]{c[1],c[0],c[2],int.Parse(c[3]),c[6]=="1",Enum.Parse(rt.GetField("Stage",B).FieldType,stage),int.Parse(c[4])},null);
   ((IDictionary)Field(idx,"ByCountry"))[c[1]+"\t"+c[0]]=rr;
   ((IDictionary)Field(idx,"ByUnit"))[c[0]]=rr;
  }
  int eligible=0,skipped=0;
  foreach(string line in System.IO.File.ReadLines(args[4])){
   var c=line.Split('\t');int year=int.Parse(c[0]),old=int.Parse(c[3]);
   Put(d,"id",year==1972?"bungalow.atlantic_1972_hold_the_gap":"bungalow.east_asia_1985");Put(d,"start",new DateTime(year,1,1));Put(s,"CareerNation",c[1]);
   row=p.GetMethod("Find",B).Invoke(null,new object[]{c[1],c[2]});
   int live=(int)p.GetMethod("Price",B).Invoke(null,new object[]{year,c[1],c[2]});
   if(live!=old){Console.WriteLine("DIFF "+line+" live="+live);skipped++;if(q(old,false)!=old)throw new Exception("mismatched base fee");continue;}
   if(q(old,false)!=(4*old+2)/5)throw new Exception("project quote "+line);
   eligible++;
  }
  Console.WriteLine("PASS actual project quotes vs registry: "+eligible+" matched, "+skipped+" skipped on live price mismatch");
  Check("research preview and checkout both hooked",new[]{"Preview","Quote"}.All(m=>Harmony.GetPatchInfo(e.GetMethod(m,B)).Owners.Contains("dcm90s.balance105.captains")));
 }
}
