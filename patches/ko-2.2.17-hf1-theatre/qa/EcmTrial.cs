using System;
using System.Collections;
using System.IO;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
class EcmTrial {
 const BindingFlags B=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly a;
 static Type T(string n){return a.GetType(n,true);}
 static object Blank(string n){return FormatterServices.GetUninitializedObject(T(n));}
 static object Get(object x,string n){return x.GetType().GetField(n,B).GetValue(x);}
 static void Set(object x,string n,object v){x.GetType().GetField(n,B).SetValue(x,v);}
 static void Case(string sensor,float km){
 var lib=T("SeaPower.SystemLibraries").GetField("Sensors",B).GetValue(null);
 var record=Activator.CreateInstance(T("SeaPower.EcmRecord"),true);
 Set(record,"MaxRange",km);Set(record,"Type","Universal");Set(record,"Frequencies","X-Band");
 var cache=(IDictionary)Get(lib,"_records");cache[sensor]=record;
 Set(lib,"_version",T("SeaPower.IniHandler").GetProperty("CacheVersion",B).GetValue(null,null));
 var param=Activator.CreateInstance(T("SeaPower.ECMParameters"),B,null,new object[]{sensor},null);
 var actual=(float)Get(param,"_maxRange");
 var vm=Blank("SeapowerUI.JamConeViewModel"); Set(vm,"<Range>k__BackingField",Get(param,"_maxRange"));
 var build=vm.GetType().GetMethod("<.ctor>b__23_4",B);
 var tuple=Activator.CreateInstance(build.GetParameters()[0].ParameterType);
 build.Invoke(vm,new[]{tuple});
 var degrees=(float)Get(Get(vm,"_geometry"),"RangeDegrees");
 double nm=degrees*60.0;
 if(Math.Abs(nm-km/1.852)>0.3)throw new Exception("unexpected distance");
 Console.WriteLine("{0} | input {1:0.###} km | sensor {2:0.000} map units | geometry {3:0.0000} deg (~{4:0.0} NM)",sensor,km,actual,degrees,nm);
 }
 static int Main(string[] args){try{
 a=Assembly.LoadFrom(Path.GetFullPath(args[0]));
 foreach(var line in File.ReadAllLines(args[1])){var row=line.Split('\t');Case(row[0],float.Parse(row[1],CultureInfo.InvariantCulture));}return 0;}catch(Exception e){Console.WriteLine(e.GetBaseException());return 1;}}
}
