using System;
using System.Reflection;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using Row=System.ValueTuple<string,int>;

class DeckChecks {
    const BindingFlags Flags=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
    static Type deck,wings; static Assembly game; static object spec;
    static object New(string type){return Activator.CreateInstance(game.GetType("DynamicCampaignMod.Core."+type,true),true);}
    static void Set(object obj,string field,object value){obj.GetType().GetField(field,Flags).SetValue(obj,value);}
    static object Get(object obj,string field){return obj.GetType().GetField(field,Flags).GetValue(obj);}
    static object Call(string method,params object[] args){return deck.GetMethod(method,Flags).Invoke(null,args);}
    static object Ship(string type,int id){var h=New("State.Hull");Set(h,"UnitIni",type);Set(h,"Id",id);return h;}
    static object State(object hull){var s=New("State.CampaignState");var g=New("State.TaskForce");((IList)Get(g,"Ships")).Add(hull);((IList)Get(s,"TaskForces")).Add(g);return s;}
    static Dictionary<string,int> Layout(object hull){
        var cap=wings.GetMethod("Full",Flags).Invoke(null,new[]{spec,hull});object[] args={hull,cap};Call("Full",args);
        return ((List<Row>)args[1]).ToDictionary(x=>x.Item1,x=>x.Item2);
    }
    static void Test(string name,bool value){if(!value)throw new Exception(name);Console.WriteLine("PASS "+name);}
    static void Main(string[] args){
        game=Assembly.LoadFrom(args[0]);deck=Assembly.LoadFrom(args[1]).GetType("DCM90s.DeckOptions.Entry",true);wings=game.GetType("DynamicCampaignMod.Core.Sim.CarrierWings",true);
        Assembly.LoadFrom(args[2]);
        deck.GetMethod("TriggerEntryPoint",Flags).Invoke(Activator.CreateInstance(deck),null);
        Test("1.0.5 deck hooks installed",Equals(deck.GetField("installed",Flags).GetValue(null),true));
        deck.GetField("full",Flags).SetValue(null,wings.GetMethod("Full",Flags));
        spec=New("Data.ShipSpec");Set(spec,"AirGroup",new List<Row>{new Row("usn_fa-18a",12),new Row("usn_ea-6b",4),new Row("usn_e-2c",4)});
        var original=Ship("usn_cvn_nimitz",71);
        var wanted=new Dictionary<string,int>{{"usn_fa-18c",4},{"usn_fa-18d",4},{"usn_ea-6b_late",2},{"usn_e-2d",2}};
        Call("Joining",spec,original,wanted);var layout=Layout(original);
        Test("C and D share 12 fighter slots",layout["usn_fa-18c"]==4&&layout["usn_fa-18d"]==4&&layout["usn_fa-18a"]==4);
        Test("EA-6B and E-2D retain separate quotas",layout["usn_ea-6b_late"]==2&&layout["usn_e-2d"]==2&&layout["usn_ea-6b"]==2&&layout["usn_e-2c"]==2);
        Test("total capacity unchanged",layout.Values.Sum()==20);
        var other=Ship("usn_cvn_nimitz",72);var baseCaps=Layout(other);
        Test("second carrier and source capacity intact",baseCaps.Count==3&&baseCaps.Values.Sum()==20);
        Test("overbooking shared fighter quota refused",Call("Allocate",baseCaps,new Dictionary<string,int>{{"usn_fa-18c",8},{"usn_fa-18d",8}})==null);
        Test("AEW cannot use vacant fighter slots",Call("Allocate",baseCaps,new Dictionary<string,int>{{"usn_e-2d",5}})==null);
        var ordinary=Ship("other_carrier",73);Call("Joining",spec,ordinary,wanted);Test("other class unchanged",Layout(ordinary).Count==3);
        object[] save={State(original),"{\"version\":1}"};Call("Save",save);
        Test("save carries a per-hull extension",save[1].ToString().Contains("DCM90NimitzLayout03"));
        var restored=Ship("usn_cvn_nimitz",71);Call("Load",save[1],State(restored));
        Test("new hull instance recovers identical layout",Layout(restored).OrderBy(x=>x.Key).SequenceEqual(layout.OrderBy(x=>x.Key)));
        Call("Load",save[1],State(other));Test("different hull ID cannot inherit slots",Layout(other).Count==3);
        Call("Load","{}",State(other));Test("existing save without extension loads",Layout(other).Count==3);
    }
}
