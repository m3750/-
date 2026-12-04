using System;using System.IO;using System.Reflection;using System.Collections.Generic;using System.Globalization;using System.Linq;using DCM90s.Patch482;
public class RulesCheck {
 const BindingFlags B=BindingFlags.Static|BindingFlags.NonPublic|BindingFlags.Public|BindingFlags.Instance;
 public class Ini{public bool tagged;public bool doesSectionExist(string k){return tagged&&k=="DCM90s482Battle";}}
 public class Scene{public static Scene Instance{get;set;} public Ini MissionIni{get;set;}}
 public class Obj{public string _type{get;set;} public Obj CurrentTarget{get;set;}}
 static Type t=typeof(Fixes);
 static void Set(string field,object v){t.GetField(field,B).SetValue(null,v);}
 static void Assert(bool v,string msg){if(!v)throw new Exception(msg);}
 static float Run(Obj i,Obj d,float f){var a=new object[]{i,d,new ValueTuple<float,Dictionary<string,float>>(f,null)};t.GetMethod("Roll",B).Invoke(null,a);return ((ValueTuple<float,Dictionary<string,float>>)a[2]).Item1;}
 public static void Main(){
 Set("sceneInstance",typeof(Scene).GetProperty("Instance").GetGetMethod());Set("missionIni",typeof(Scene).GetProperty("MissionIni").GetGetMethod());Set("hasSection",typeof(Ini).GetMethod("doesSectionExist"));
 var ship=new Obj{_type="Vessel"};var missile=new Obj{_type="Missile",CurrentTarget=ship};var guard=new Obj{_type="Missile"};
 Scene.Instance=new Scene{MissionIni=new Ini{tagged=true}};Assert(Run(missile,guard,.1f)==.25f && Run(missile,guard,0)==0 && Run(missile,guard,.8f)==.8f,"roll bounds");
 guard.CurrentTarget=ship;Assert(Run(guard,missile,.2f)==.25f,"opposite direction");Assert(Run(missile,ship,.1f)==.1f,"interceptor type");
 missile.CurrentTarget=guard;Assert(Run(missile,guard,.1f)==.1f,"airborne target");missile.CurrentTarget=ship;
 Scene.Instance.MissionIni=new Ini();Assert(Run(missile,guard,.1f)==.1f,"stock scenario");Scene.Instance=null;Assert(Run(missile,guard,.1f)==.1f,"no battle");
 var dict=t.GetField("sensorNames",B).GetValue(null);t.GetMethod("LoadNames",B).Invoke(null,new object[]{"sensors.gz",dict});
 foreach(var s in new[]{"d17s_35ce47f6798d14f502|PS-41","d17s_b60ef0b595e42ad20d|ARTEM62","d17s_ccc24ff3d84c9c16c1|PS-47"}){
 var p=s.Split('|');object[] a={"Radar_"+p[0],p[0]};t.GetMethod("Signature",B).Invoke(null,a);Assert(Equals(a[1],p[1]),p[1]);}
 object[] head={"MISSING TEXT - [SignatureFamilies]DistinctiveNoise"};t.GetMethod("Heading",B).Invoke(null,head);Assert(Equals(head[0],"고유 소음"),"heading");
 var r=new[]{new Fixes.Ring{Lat=42.1,Lon=-23,Nm=30}};var map=Fixes.Zones("[Zones]\r\nNumberOfZones=1\r\nZone1=alpha\r\n[alpha]\r\n",r);
 Assert(map.Contains("Zone2=DCM90s482Estimate2")&&map.Contains("Zone1=alpha")&&Fixes.Zones(map,r)==map,"preserve mission layers");
 Console.WriteLine("PASS 10/20 to 25% symmetric game roll, zero & 80% unchanged, unrelated target and mission excluded; native section visibility and three sensor IDs");
 }
}
