using System;using System.IO;using System.Linq;using System.Reflection;using System.Collections;using System.Runtime.Serialization;
class SaveCheck {
 const BindingFlags B=BindingFlags.Static|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
 static void Set(object o,string n,object v){o.GetType().GetField(n,B).SetValue(o,v);}
 static void Main(string[] a){
  var native=Assembly.LoadFrom(a[0]);var host=Assembly.LoadFrom(a[1]);var overlay=Assembly.LoadFrom(a[2]);
  var json=Assembly.Load("Newtonsoft.Json");
  // Headless test process only. Mono here lacks optional SQL/XML converters.
  var conv=json.GetType("Newtonsoft.Json.Serialization.DefaultContractResolver").GetField("BuiltInConverters",B);var old=(Array)conv.GetValue(null);
  var retain=old.Cast<object>().Where(x=>!new[]{"BinaryConverter","DataSetConverter","DataTableConverter","XmlNodeConverter","EntityKeyMemberConverter"}.Contains(x.GetType().Name)).ToList();
  var filtered=Array.CreateInstance(old.GetType().GetElementType(),retain.Count);for(int i=0;i<retain.Count;i++)filtered.SetValue(retain[i],i);conv.SetValue(null,filtered);
  Func<string,Type> H=n=>host.GetType("SeaPower.UnitUnlock."+n,true);
  var dt=native.GetType("DynamicCampaignMod.Core.Data.CampaignDefinition");
  object def=json.GetType("Newtonsoft.Json.JsonConvert").GetMethod("DeserializeObject",new[]{typeof(string),typeof(Type)}).Invoke(null,new object[]{File.ReadAllText(a[3]),dt});
  var eco=H("Economy");var st=native.GetType("DynamicCampaignMod.Core.State.CampaignState");
  eco.GetMethod("Bind",B).Invoke(null,new object[]{st});eco.GetField("ready",B).SetValue(null,true);
  var ports=H("NationalPorts");ports.GetField("date",B).SetValue(null,dt.GetField("start"));ports.GetField("def",B).SetValue(null,st.GetField("Definition"));
  var idx=Activator.CreateInstance(H("LegacyRegistry+Index"),true);H("LegacyRegistry").GetField("data",B).SetValue(null,idx);
  var r=FormatterServices.GetUninitializedObject(H("ResearchPolicy+Row"));string id="d9_review_105_fgs_cg_albatros";
  Set(r,"Nation","Germany");Set(r,"Unit",id);Set(r,"Field","naval");Set(r,"ServiceYear",1976);Set(r,"LastYear",2005);
  ((IDictionary)idx.GetType().GetField("ByCountry",B).GetValue(idx))["Germany\t"+id]=r;((IDictionary)idx.GetType().GetField("ByUnit",B).GetValue(idx))[id]=r;
  var et=overlay.GetType("DCM90s.OrderGate04.Entry");et.GetMethod("TriggerEntryPoint").Invoke(Activator.CreateInstance(et),null);
  for(int i=4;i<a.Length;i++){
    string raw=File.ReadAllText(a[i]);object[] args={raw,def,null,null};
    var s=native.GetType("DynamicCampaignMod.Core.State.CampaignSave").GetMethod("Read",B).Invoke(null,args);
    if(s==null)throw new Exception("Native read failed: "+args[3]);
    eco.GetMethod("AfterRead",B).Invoke(null,new object[]{raw,s});
    bool ok=(bool)ports.GetMethod("Studied",B).Invoke(null,new[]{s,"blue",r});
    if(ok!=(i==5))throw new Exception("unexpected rights on actual loaded state: "+ok);
    Console.WriteLine("PASS native CampaignSave.Read + AfterRead + hooked Studied: "+Path.GetFileName(a[i])+" = "+ok);
  }
 }
}
