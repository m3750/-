using System;
using System.IO;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.Serialization;

class GateChecks {
    const BindingFlags BF=BindingFlags.NonPublic|BindingFlags.Public|BindingFlags.Static|BindingFlags.Instance;
    static Assembly mod,dc;
    static Type E,P,C;
    static object Call(Type t,string name, params object[] args){return t.GetMethod(name,BF).Invoke(null,args);}
    static void Set(object o,string key,object v){o.GetType().GetField(key,BF).SetValue(o,v);}
    static object Get(object o,string key){return o.GetType().GetField(key,BF).GetValue(o);}
    static Type Game(string t){return dc.GetType("DynamicCampaignMod.Core."+t,true);}
    static object New(Type t){return Activator.CreateInstance(t,true);}
    static void Check(string description,bool pass){if(!pass)throw new Exception(description);Console.WriteLine("PASS "+description);}
    static object MakeState(string mode){
        var s=New(Game("State.CampaignState"));var d=New(Game("Data.CampaignDefinition"));
        Set(s,"Definition",d);Set(d,"id","bungalow.atlantic_1972_red_storm_rising");Set(d,"start",new DateTime(1972,7,1));
        Set(s,"PlayerSideId","red");Set(s,"CareerNation",mode=="Career"?"Soviet":null);
        var f=s.GetType().GetField("Mode");f.SetValue(s,Enum.Parse(f.FieldType,mode=="Career"?"Career":"TheatreCommander"));
        var sides=(IList)Get(d,"sides");var a=New(Game("Data.SideDefinition"));Set(a,"id","red");Set(a,"aiOnly",false);
        var nf=a.GetType().GetField("nations"); if(nf.FieldType.IsArray)nf.SetValue(a,new[]{"Soviet","China"});else{var nations=(IList)Get(a,"nations");nations.Add("Soviet");nations.Add("China");}
        sides.Add(a);((IDictionary)Get(s,"Points"))["red"]=400;
        return s;
    }
    static void Main(string[] args){try{Run(args);}catch(Exception ex){while(ex.InnerException!=null)ex=ex.InnerException;Console.WriteLine(ex);Environment.Exit(1);}}
    static void Run(string[] args){
        dc=Assembly.LoadFrom(args[0]);mod=Assembly.LoadFrom(args[1]);E=mod.GetType("SeaPower.UnitUnlock.Economy");P=mod.GetType("SeaPower.UnitUnlock.ResearchPolicy");C=mod.GetType("SeaPower.UnitUnlock.CampaignRules03");
        Call(E,"Bind",Game("State.CampaignState"));E.GetField("ready",BF).SetValue(null,true);
        var rowType=P.GetNestedType("Row",BF);
        var a=FormatterServices.GetUninitializedObject(rowType);var b=FormatterServices.GetUninitializedObject(rowType);
        Set(a,"Nation","Soviet");Set(b,"Nation","China");
        var rows=Array.CreateInstance(rowType,2);rows.SetValue(a,0);rows.SetValue(b,1);
        foreach(var mode in new[]{"Admiral","Career"}){
            var state=MakeState(mode);var owner=(string)Call(E,"CaptainOwner",state,"red");
            var filtered=(Array)Call(C,"ResearchRows",rows,owner);
            Check(mode+" nation filter",filtered.Length==(mode=="Career"?1:2)&&filtered.GetValue(0)==a&&rows.Length==2);
            int free=0,locked=0;
            foreach(object row in (Array)P.GetField("Units",BF).GetValue(null)){
                string n=(string)Get(row,"Nation"),u=(string)Get(row,"Unit");
                if(n!="Soviet")continue;
                var v=(int)Call(E,"PriceFor",state,"red",u,n);
                if(v==0&&!(bool)Call(E,"IsUnlockedFor",state,"red",u,n)&&free==0){
                    Check(mode+" zero-fee project "+u,(bool)Call(E,"ProjectReadyForOrder03",state,"red",u,n));free++;
                }
                if(v>0&&locked==0){ Check(mode+" unpaid project "+u,!(bool)Call(E,"ProjectReadyForOrder03",state,"red",u,n));locked++; }
            }
            Console.WriteLine(mode+" free/paid test cases "+free+"/"+locked);
            string unit="wp_bpk_kotlin_sam";
            var ledger=E.GetNestedType("Ledger",BF);
            var table=E.GetField("States",BF).GetValue(null);
            var record=New(ledger);table.GetType().GetMethod("Add").Invoke(table,new[]{state,record});
            var set=(HashSet<string>)Get(record,"Owned");set.Add((string)Call(E,"OwnedKey","red","Soviet",unit));
            Check(mode+" earned exact ship", (bool)Call(E,"ProjectReadyForOrder03",state,"red",unit,"Soviet"));
            Check(mode+" wrong side locked",!(bool)Call(E,"ProjectReadyForOrder03",state,"blue",unit,"Soviet"));
            Check(mode+" invalid ship locked",!(bool)Call(E,"ProjectReadyForOrder03",state,"red","unit_not_in_database","Soviet"));
            if(mode=="Career")Check("Career wrong nation locked",!(bool)Call(E,"ProjectReadyForOrder03",state,"red",unit,"China"));
            Check(mode+" no point deduction",(int)((IDictionary)Get(state,"Points"))["red"]==400);
        }
        var entryType=Game("Data.CatalogueEntry");var listType=typeof(List<>).MakeGenericType(entryType);
        var original=(IList)New(listType);var proxy=New(entryType);Set(proxy,"unit","ir_ffg_alvand");Set(proxy,"nation","Germany");Set(proxy,"side","blue");Set(proxy,"cost",40);original.Add(proxy);
        var rosterArgs=new object[]{original,"bungalow.atlantic_1972_hold_the_gap","Germany",1972,entryType.GetField("unit")};
        var result=(IList)Call(C,"GermanRoster",rosterArgs);
        Check("German 1972 roster",(string)Get(result[0],"unit")=="dcm90_if_de_tiger"&&(string)Get(original[0],"unit")=="ir_ffg_alvand"&&(int)Get(result[0],"cost")==0);
        Check("German 1972 free unlock",(int)Call(mod.GetType("SeaPower.UnitUnlock.FleetCatalog"),"StartOffer",1972,"Germany","dcm90_if_de_tiger",rosterArgs[1])==0);
        rosterArgs[2]="Iran";Check("other captain untouched",Object.ReferenceEquals(original,Call(C,"GermanRoster",rosterArgs)));
    }
}
