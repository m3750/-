using System;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Linq;
class YardChecks {
 const BindingFlags B=BindingFlags.Instance|BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic;
 static object N(Type t){return Activator.CreateInstance(t,true);}
 static void S(object o,string n,object v){o.GetType().GetField(n,B).SetValue(o,v);}
 static object G(object o,string n){return o.GetType().GetField(n,B).GetValue(o);}
 static void Check(string name,bool pass){if(!pass)throw new Exception(name);Console.WriteLine("PASS "+name);}
 static void Main(string[] args){var d=Assembly.LoadFrom(args[0]);var m=Assembly.LoadFrom(args[1]);var y=Assembly.LoadFrom(args[2]).GetType("DCM90s.AlliedYards.Entry");
 Func<string,Type>T=s=>d.GetType("DynamicCampaignMod.Core."+s,true);var state=N(T("State.CampaignState"));var def=N(T("Data.CampaignDefinition"));S(state,"Definition",def);
 var econ=m.GetType("SeaPower.UnitUnlock.Economy");econ.GetMethod("Bind",B).Invoke(null,new object[]{state.GetType()});y.GetField("knownOwner",B).SetValue(null,econ.GetMethod("CaptainOwner",B));
 var f=state.GetType().GetField("Mode");f.SetValue(state,Enum.Parse(f.FieldType,"Career"));S(state,"PlayerSideId","blue");S(state,"CareerNation","Germany");
 IDictionary yards=(IDictionary)G(def,"yards");yards["Germany"]="faslane";yards["US"]="norfolk";
 var bases=(IList)G(def,"bases");var holders=(IDictionary)G(state,"BaseOwner");
 foreach(var spec in new[]{new[]{"faslane","UK"},new[]{"norfolk","US"}}){var p=N(T("Data.BaseDefinition"));S(p,"id",spec[0]);S(p,"side","blue");S(p,"nation",spec[1]);var k=p.GetType().GetField("kind");k.SetValue(p,Enum.Parse(k.FieldType,"NavalBase"));bases.Add(p);holders[spec[0]]="blue";}
 Action<string,List<object>> fill=(n,list)=>y.GetMethod("AddPorts",B).Invoke(null,new object[]{def,state,"blue",n,list});
 var sites=new List<object>();fill("Germany",sites);Check("German captain -> configured friendly Faslane",sites.Count==1&&Equals(G(sites[0],"id"),"faslane"));
 sites.Clear();holders["faslane"]="red";fill("Germany",sites);Check("lost preferred yard -> open alternate",sites.Count==1&&Equals(G(sites[0],"id"),"norfolk"));
 sites.Clear();holders["norfolk"]="red";fill("Germany",sites);Check("all yards unavailable",sites.Count==0);
 holders["faslane"]="blue";fill("France",sites);Check("other nation not entitled",sites.Count==0);sites.Add(new object());fill("Germany",sites);Check("ordinary national yard takes priority",sites.Count==1);
 f.SetValue(state,Enum.Parse(f.FieldType,"TheatreCommander"));sites.Clear();fill("Germany",sites);Check("no change to admiral yard rules",sites.Count==0);
 var premium=y.GetMethod("Premium",B);Check("quote 100 -> 125, 41 -> 52",Equals(premium.Invoke(null,new object[]{100}),125)&&Equals(premium.Invoke(null,new object[]{41}),52));
 }
}
