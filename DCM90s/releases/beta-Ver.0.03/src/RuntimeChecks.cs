using System;
using System.Reflection;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.Remoting.Proxies;
using System.Runtime.Remoting.Messaging;
using Row=System.ValueTuple<string,int>;

class RuntimeChecks {
    const BindingFlags F=BindingFlags.Public|BindingFlags.Instance|BindingFlags.Static|BindingFlags.NonPublic;
    static Assembly d; static object spec,plane;
    static Type T(string name){return d.GetType("DynamicCampaignMod.Core."+name,true);}
    static object N(string name){return Activator.CreateInstance(T(name),true);}
    static object Get(object o,string n){return o.GetType().GetField(n,F).GetValue(o);}
    static void Set(object o,string n,object v){o.GetType().GetField(n,F).SetValue(o,v);}
    static object Run(Type t,object obj,string name,params object[] args){return t.GetMethod(name,F).Invoke(obj,args);}
    class Units:RealProxy {
        public Units(Type t):base(t){}
        public override IMessage Invoke(IMessage message){
            var call=(IMethodCallMessage)message;var m=(MethodInfo)call.MethodBase;
            object value=m.Name=="Ship"?spec:m.Name=="Aircraft"?plane:m.Name=="DisplayName"?call.Args[0]:m.ReturnType.IsValueType?Activator.CreateInstance(m.ReturnType):null;
            return new ReturnMessage(value,null,0,call.LogicalCallContext,call);
        }
    }
    static void Check(string name,bool condition){if(!condition)throw new Exception(name);Console.WriteLine("PASS "+name);}
    static void Main(string[] args){
        d=Assembly.LoadFrom(args[0]);Assembly.LoadFrom(args[1]);
        foreach(string path in args.Skip(2)){
            var entry=Assembly.LoadFrom(path).GetTypes().Single(t=>t.Name=="Entry");
            Run(entry,Activator.CreateInstance(entry),"TriggerEntryPoint");
            Check(entry.FullName+" hooked",(bool)entry.GetField("installed",F).GetValue(null));
        }
        spec=N("Data.ShipSpec");plane=N("Data.AircraftSpec");
        ((IList)Get(spec,"Roles")).Add("Carrier");
        Set(spec,"AirGroup",new List<Row>{new Row("usn_fa-18a",12),new Row("usn_ea-6b",4),new Row("usn_e-2c",4)});
        var db=new Units(T("Data.IUnitCatalog")).GetTransparentProxy();var h=N("State.Hull");Set(h,"Id",17);Set(h,"UnitIni","usn_cvn_nimitz");
        var s=N("State.CampaignState");var def=N("Data.CampaignDefinition");Set(s,"Definition",def);Set(s,"PlayerSideId","blue");
        var wing=T("Sim.CarrierWings");var air=Activator.CreateInstance(T("Sim.CarrierAir"),new[]{s,db,null});

        var yards=Activator.CreateInstance(T("Sim.Shipyards"),new[]{s,db});
        var catalog=(IList)Get(def,"catalogue");
        var carrier=N("Data.CatalogueEntry");Set(carrier,"unit","usn_cvn_nimitz");Set(carrier,"side","blue");Set(carrier,"nation","US");catalog.Add(carrier);
        foreach(string type in new[]{"usn_fa-18c","usn_fa-18d","usn_ea-6b_late","usn_e-2d"}){
            var e=N("Data.CatalogueEntry");Set(e,"unit",type);Set(e,"aircraft",true);Set(e,"side","blue");Set(e,"nation","US");Set(e,"cost",50);catalog.Add(e);
        }
        var listed=((IList)Run(yards.GetType(),yards,"WingFor",carrier)).Cast<object>().Select(x=>(string)Get(x,"Type")).ToList();
        Check("native order list includes four catalogued variants",new[]{"usn_fa-18c","usn_fa-18d","usn_ea-6b_late","usn_e-2d"}.All(listed.Contains));
        Check("unlisted variant stays out of shop",!listed.Contains("usn_fa_18c_rsa"));
        var tooMany=new Dictionary<string,int>{{"usn_fa-18c",8},{"usn_fa-18d",8}};
        Check("native order rejects an overbooked wing",Run(yards.GetType(),yards,"WingRefusal",carrier,tooMany)!=null);
        var order=new Dictionary<string,int>{{"usn_fa-18d",4},{"usn_ea-6b_late",2},{"usn_e-2d",2}};
        Run(wing,null,"JoinWith",db,spec,h,order);
        Func<Dictionary<string,int>> aboard=()=>((List<Row>)Run(wing,null,"Aboard",spec,h)).ToDictionary(p=>p.Item1,p=>p.Item2);
        var starting=aboard();Check("joined hull receives only ordered aircraft",starting.Values.Sum()==8&&starting["usn_fa-18d"]==4&&starting["usn_e-2d"]==2);
        Check("carrier accepts new C variant",(bool)Run(air.GetType(),air,"Carries",h,"usn_fa-18c"));
        Check("room reflects all vacant fighter slots",Equals(Run(air.GetType(),air,"Room",h,"usn_fa-18c",null),8));
        var delivered=Run(wing,null,"Give",spec,h,"usn_fa-18c",6);Check("native arrival credits six aircraft exactly once",Equals(delivered,6)&&aboard()["usn_fa-18c"]==6);
        Check("no free or displaced aircraft on transfer",aboard().Values.Sum()==14&&aboard()["usn_fa-18d"]==4);
        Check("only two fighter slots now remain",Equals(Run(air.GetType(),air,"Room",h,"usn_fa-18d",null),2));
        Check("independent AEW slots retained",Equals(Run(air.GetType(),air,"Room",h,"usn_e-2d",null),2));
        var team=N("State.TaskForce");((IList)Get(team,"Ships")).Add(h);((IList)Get(s,"TaskForces")).Add(team);
        // The portable Mono test image omits the SQL/XML data adapters used only by
        // Newtonsoft's optional converters. These fields are plain campaign DTOs.
        if(Environment.GetEnvironmentVariable("DCM_QA_PORTABLE")=="1"){
            var resolver=Assembly.Load("Newtonsoft.Json").GetType("Newtonsoft.Json.Serialization.DefaultContractResolver");
            var converters=resolver.GetField("BuiltInConverters",F);
            var all=(Array)converters.GetValue(null);
            var keep=all.Cast<object>().Where(x=>!new[]{"BinaryConverter","DataSetConverter","DataTableConverter","XmlNodeConverter","EntityKeyMemberConverter"}.Contains(x.GetType().Name)).ToList();
            var filtered=Array.CreateInstance(all.GetType().GetElementType(),keep.Count);
            for(int i=0;i<keep.Count;i++)filtered.SetValue(keep[i],i);
            converters.SetValue(null,filtered);
        }
        var save=T("State.CampaignSave");var header=N("State.CampaignSave+Header");string json=(string)Run(save,null,"Write",s,header);
        Check("native JSON writer preserves deck allocation",json.Contains("DCM90NimitzLayout03"));
        object[] read={json,def,null,null};var loaded=Run(save,null,"Read",read);Check("native JSON loads the campaign",loaded!=null);
        var restored=((IList)Get(((IList)Get(loaded,"TaskForces"))[0],"Ships"))[0];
        var restoredWing=((List<Row>)Run(wing,null,"Aboard",spec,restored)).ToDictionary(p=>p.Item1,p=>p.Item2);
        Check("saved C/D and E-2D counts restored",restoredWing["usn_fa-18c"]==6&&restoredWing["usn_fa-18d"]==4&&restoredWing["usn_e-2d"]==2);
    }
}
