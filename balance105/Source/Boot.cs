using System;
using System.Linq;
using System.Reflection;
using HarmonyLib;
class Boot{
 const BindingFlags B=(BindingFlags)60;
 static bool Capture(string message){Console.WriteLine("HOST "+message);return false;}
 static bool Quiet(){return false;}
 static void Main(string[] args){
 var d=Assembly.LoadFrom(args[0]);var h=Assembly.LoadFrom(args[1]);var t=h.GetType("SeaPower.UnitUnlock.Plugin");var trace=new Harmony("headless.log");
 trace.Patch(t.GetMethod("Log",B),prefix:new HarmonyMethod(typeof(Boot),"Capture"));
 var boot=h.GetType("SeaPower.UnitUnlock.BootReport");foreach(var m in boot.GetMethods(B).Where(x=>x.Name=="Start"))trace.Patch(m,prefix:new HarmonyMethod(typeof(Boot),"Quiet"));
 var bridge=Assembly.LoadFrom(args[2]).GetType("DCM90s.Balance105.Compat");
 bridge.GetMethod("TriggerEntryPoint").Invoke(Activator.CreateInstance(bridge),null);
 var supported=(bool)t.GetMethod("Supported",B).Invoke(null,new object[]{d.ManifestModule.ModuleVersionId});
 Console.WriteLine("contract installed="+supported);if(!supported)Environment.Exit(2);
 var nativeEntry=d.GetType("DynamicCampaignMod.Plugin",true);
 // Headless fixture supplies the same ready field set by the graphics host at startup.
 var ready=(FieldInfo)t.GetMethod("ReadinessField",B).Invoke(null,new object[]{nativeEntry});
 ready.SetValue(null,System.Runtime.Serialization.FormatterServices.GetUninitializedObject(ready.FieldType));
 t.GetMethod("TriggerEntryPoint",B).Invoke(Activator.CreateInstance(t,true),null);
 foreach(var p in t.GetProperties(B))Console.WriteLine(p.Name+"="+p.GetValue(null,null));
 if(!(bool)t.GetProperty("NationalPortsEnabled",B).GetValue(null,null))Environment.Exit(1);
 }
}
