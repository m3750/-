using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using AnchorChain;
using HarmonyLib;
using BepInEx.Logging;

namespace DCM90s.OrderGate04 {
    [ACPlugin("dcm90s.ordergate04","DCM90s Order Gate 0.04","0.0.4",new string[]{},
        new string[]{"dynamiccampaignmod","sonssam.seapower.dcm.kotlinunlock","dcm90s.beta03.yards"})]
    public sealed class Entry : IAnchorChainMod {
        const string BaseHost="d6e0aa750987ff23a2599ca7e3b1e2acd2d55966be37706e80036d7a8052ea9b";
        const string CareerHost="cf93d31ae2f84a6539230f7f81ed481d2b44c8a2ef8cb4fda8b237ce9fb9589a";
        const string Native="b816459dba7fb76b56460006aeabd4e5cce0fe930f8025a72b040af039d07c25";
        const string YardAddon="a460c4a09e15d3e9426664795c5f60b3a1ad8340416ae4c20481132891de5ea7";
        internal const BindingFlags B=BindingFlags.Static|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
        static readonly ManualLogSource Log=Logger.CreateLogSource("DCM90s Order Gate 04");
        static bool loaded, warned;
        static MethodInfo price,eligibleYear,allowed,earned,rule,managed,modern;
        static FieldInfo definition,date,unit,nation,field,last,earliest,excluded,ruleYear;
        static readonly HashSet<string> shadowedIds=new HashSet<string>(StringComparer.Ordinal) {
            "dcm90_if_us_seawolf","dcm90_if_udaloy2","dcm90_if_877v","d9_wp_ss_kilo_df6ae0_e"
        };
        internal static MethodInfo Method(Type t,string name,int arity) {
            return t.GetMethods(B).Single(m=>m.Name==name && m.GetParameters().Length==arity);
        }
        internal static FieldInfo Field(Type t,string name) {return t.GetField(name,B)??throw new MissingFieldException(t.FullName,name);}
        internal static object Get(object o,string name) {return Field(o.GetType(),name).GetValue(o);}
        internal static void Set(object o,string name,object value) {Field(o.GetType(),name).SetValue(o,value);}
        internal static Assembly Loaded(string name) {return AppDomain.CurrentDomain.GetAssemblies().SingleOrDefault(a=>a.GetName().Name==name);}
        static string Digest(Assembly assembly) {
            using(var stream=File.OpenRead(assembly.Location))using(var sha=SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();
        }
        internal static void Warn(Exception error) {if(!warned){warned=true;Log.LogWarning(error.GetBaseException().Message);}}
        public void TriggerEntryPoint() {
            if(loaded)return;
            var h=new Harmony("dcm90s.ordergate04");
            try {
                var host=Loaded("SeaPower.UnitUnlock"); var native=Loaded("DynamicCampaignMod");
                if(host==null||native==null||Digest(native)!=Native){Log.LogWarning("SKIP: native DCM fingerprint");return;}
                var hash=Digest(host);
                if(hash!=BaseHost&&hash!=CareerHost){Log.LogWarning("SKIP: host fingerprint");return;}
                var ports=Bind(host);
                h.Patch(Method(ports,"Studied",3),postfix:new HarmonyMethod(typeof(Entry),"Studied"));
                loaded=true;Log.LogInfo("READY gate");
            } catch(Exception ex){h.UnpatchSelf();Log.LogError(ex);return;}
            var q=new Harmony("dcm90s.orderquote04");
            try {
                var yards=Loaded("DCM90s.AlliedYards");
                if(yards==null||Digest(yards)!=YardAddon){Log.LogInfo("SKIP: AlliedYards not available for quote integration");return;}
                Quotes.Install(q,Loaded("DynamicCampaignMod"),yards); Log.LogInfo("READY quote");
            }catch(Exception ex){Log.LogError(ex);try{q.UnpatchSelf();}catch(Exception cleanup){Log.LogError(cleanup);}}
        }
        internal static Type Bind(Assembly host) {
            Func<string,Type> t=n=>host.GetType("SeaPower.UnitUnlock."+n,true);
            var p=t("NationalPorts"); var pol=t("ResearchPolicy");var row=pol.GetNestedType("Row",B);var c=t("CuratedRoster");
            definition=Field(p,"def");date=Field(p,"date");
            nation=Field(row,"Nation");unit=Field(row,"Unit");field=Field(row,"Field");last=Field(row,"LastYear");
            price=Method(pol,"Price",3);eligibleYear=Method(pol,"EligibleYear",2);
            earliest=Field(t("ReviewedCampaignResearch"),"Earliest");excluded=Field(t("ReviewedCampaignResearch"),"ExcludedYears");
            rule=Method(c,"Get",1);ruleYear=Field(rule.ReturnType,"Year");managed=Method(t("OpponentYards"),"Managed",1);
            modern=Method(t("Plugin"),"get_ModernEnabled",0);allowed=Method(t("Economy"),"Allowed",4);
            earned=Method(t("Economy"),"IsUnlockedFor",4);return p;
        }
        // Existing positive and zero paths keep their result. Reclassify only an
        // Earliest rejection, never an explicit year exclusion or a shadowed project.
        internal static void Studied(object __0,string __1,object __2,ref bool __result) {
            if(__result||__0==null||__2==null||String.IsNullOrEmpty(__1))return;
            try {
                if(!Equals(field.GetValue(__2),"naval"))return;
                var id=(string)unit.GetValue(__2);var country=(string)nation.GetValue(__2);
                if(String.IsNullOrEmpty(id)||String.IsNullOrEmpty(country)||shadowedIds.Contains(id))return;
                var min=(Dictionary<string,int>)earliest.GetValue(null);
                int first;if(!min.TryGetValue(id,out first))return;
                var def=((FieldInfo)definition.GetValue(null)).GetValue(__0);
                int year=((DateTime)((FieldInfo)date.GetValue(null)).GetValue(def)).Year;
                if(year>=first||!(bool)eligibleYear.Invoke(null,new object[]{year,last.GetValue(__2)}))return;
                int[] banned;
                if(((Dictionary<string,int[]>)excluded.GetValue(null)).TryGetValue(id,out banned)&&Array.IndexOf(banned,year)>=0)return;
                var policy=rule.Invoke(null,new object[]{id});
                if(policy!=null){int y=(int)ruleYear.GetValue(policy);if(y!=0&&y!=year)return;}
                if((bool)managed.Invoke(null,new object[]{id})&&!(bool)modern.Invoke(null,null))return;
                if((int)price.Invoke(null,new object[]{year,country,id})!=-1)return;
                var key=new object[]{__0,__1,id,country};
                var valid=allowed.Invoke(null,key);
                if(valid==null||!Equals(unit.GetValue(valid),id)||!Equals(nation.GetValue(valid),country))return;
                __result=(bool)earned.Invoke(null,key);
            }catch(Exception ex){Warn(ex);}
        }
    }
}
