using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Runtime.CompilerServices;
using System.Collections;
using System.Collections.Generic;
using AnchorChain;
using HarmonyLib;
using BepInEx.Logging;

namespace DCM90s.Balance105 {
    [ACPlugin("dcm90s.balance105.captains","DCM90s Minor Captain Balance","0.4.1",
        new string[0],new[]{"dynamiccampaignmod","sonssam.seapower.dcm.kotlinunlock","dcm90s.balance105.contract"})]
    public class MinorPolicy : IAnchorChainMod {
        const BindingFlags Fields=BindingFlags.Instance|BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic;
        static readonly Harmony Hooks=new Harmony("dcm90s.balance105.captains");
        static readonly ManualLogSource Log=Logger.CreateLogSource("DCM90s Minor Captains");
        static readonly Dictionary<string,int> Fees=new Dictionary<string,int>();
        static readonly HashSet<string> Campaigns=new HashSet<string>{
            "bungalow.atlantic_1972_hold_the_gap","bungalow.atlantic_1972_red_storm_rising",
            "bungalow.east_asia_1985","bungalow.pacific_1985_red_tide"};
        static Type economy, rowType;
        static MethodInfo price, owner, sponsored;
        sealed class Pool {internal int Old, Cap; internal string[] Members;}
        static readonly Dictionary<string,Pool> Pools=new Dictionary<string,Pool>();
        static readonly HashSet<string> PoolUnits=new HashSet<string>();
        static readonly ConditionalWeakTable<object,Pool> Copies=new ConditionalWeakTable<object,Pool>();
        static bool attached, projectAttached;
        static readonly MethodInfo Clone=typeof(object).GetMethod("MemberwiseClone",Fields);
        static object Field(object o,string key){return o.GetType().GetField(key,Fields).GetValue(o);}
        static MethodInfo Method(Type t,string name){return t.GetMethod(name,Fields);}
        static HarmonyMethod Hook(string name){return new HarmonyMethod(Method(typeof(MinorPolicy),name));}

        public void TriggerEntryPoint(){
            if(attached)return;
            var assemblies=AppDomain.CurrentDomain.GetAssemblies();
            var native=assemblies.FirstOrDefault(a=>a.GetName().Name=="DynamicCampaignMod");
            var host=assemblies.FirstOrDefault(a=>a.GetName().Name=="SeaPower.UnitUnlock");
            if(!Compat.Matches(native,Compat.NativeHash)||!Compat.Matches(host,Compat.HostHash))return;
            try {
                var policy=host.GetType("SeaPower.UnitUnlock.ResearchPolicy",true);
                economy=host.GetType("SeaPower.UnitUnlock.Economy",true);
                owner=Method(economy,"CaptainOwner");price=Method(policy,"Price");
                sponsored=Method(policy,"Sponsored");rowType=policy.GetNestedType("Row",Fields);
                Fees.Clear();
                using(var reader=new StreamReader(typeof(MinorPolicy).Assembly.GetManifestResourceStream("minor_fees.tsv"))){
                    string line;
                    while((line=reader.ReadLine())!=null){
                        var cols=line.Split('\t');Fees.Add(String.Join("\t",cols.Take(3)),int.Parse(cols[3]));
                    }
                }
                Pools.Clear();PoolUnits.Clear();
                using(var reader=new StreamReader(typeof(MinorPolicy).Assembly.GetManifestResourceStream("pools.tsv"))){
                    string line;
                    while((line=reader.ReadLine())!=null){
                        var c=line.Split('\t');PoolUnits.Add(c[2]);
                        Pools.Add(String.Join("\t",c.Take(3)),new Pool{Old=int.Parse(c[3]),Cap=int.Parse(c[4]),Members=c[5].Split(',')});
                    }
                }
                foreach(string name in new[]{"Quote","Preview"})
                    Hooks.Patch(Method(economy,name),transpiler:Hook("AdjustFeeCalls"));
                Hooks.Patch(Method(economy,"InitProjects"),postfix:Hook("AttachProjects"));
                AttachProjects();
                var entry=native.GetType("DynamicCampaignMod.Core.Data.CatalogueEntry",true);
                var yards=native.GetType("DynamicCampaignMod.Core.Sim.Shipyards",true);
                var limits=native.GetType("DynamicCampaignMod.Core.Sim.ClassLimits",true);
                var catalogueHook=new HarmonyMethod(Method(typeof(MinorPolicy),"Catalogue").MakeGenericMethod(entry)){
                    priority=Priority.Last, after=new[]{"sonssam.seapower.dcm.kotlinunlock"}};
                Hooks.Patch(Method(yards,"CatalogueOf"),postfix:catalogueHook);
                Hooks.Patch(Method(limits,"Full"),prefix:new HarmonyMethod(Method(typeof(MinorPolicy),"CapacityCheck").MakeGenericMethod(entry)));
                Hooks.Patch(Method(limits,"UnitsOf"),postfix:Hook("IncludeVariants"));
                attached=true;Log.LogInfo("READY minor fees and class limits");
            }catch(Exception ex){Hooks.UnpatchSelf();attached=false;projectAttached=false;Log.LogError(ex);}
        }

        // The project screen lives in the verified host's embedded assembly.
        static void AttachProjects(){
            if(projectAttached)return;
            var view=economy.GetField("ProjectView",Fields).GetValue(null) as Delegate;
            if(view==null)return;
            var board=view.Method.DeclaringType.Assembly.GetType("DCM90s.Projects.Board",true);
            Hooks.Patch(Method(board,"AdjustResearchQuote"),prefix:Hook("ProjectQuote"));
            projectAttached=true;
        }
        static bool OwnCampaign(object state,string side,string nation,out int year){
            year=0;
            if(state==null || side==null || !Equals(Field(state,"PlayerSideId"),side) ||
                Field(state,"Mode").ToString()!="Career")return false;
            var def=Field(state,"Definition");
            if(def==null || !Campaigns.Contains((string)Field(def,"id")))return false;
            year=((DateTime)Field(def,"start")).Year;
            return (year==1972||year==1985) && Equals(owner.Invoke(null,new object[]{state,side}),nation);
        }
        static int Fee(int cost,object state,string side,object row){
            if(cost<=0||row==null)return cost;
            string nation=(string)Field(row,"Nation"),unit=(string)Field(row,"Unit");
            int year,baseFee;
            if(!OwnCampaign(state,side,nation,out year)||!Fees.TryGetValue(year+"\t"+nation+"\t"+unit,out baseFee))return cost;
            if(!Equals(price.Invoke(null,new object[]{year,nation,unit}),baseFee))return cost;
            return Math.Min(cost,(4*baseFee+2)/5);
        }
        static IEnumerable<CodeInstruction> AdjustFeeCalls(IEnumerable<CodeInstruction> instructions,MethodBase original){
            int count=0;bool preview=original.Name=="Preview";
            if(preview && original.GetMethodBody().LocalVariables[12].LocalType!=rowType)
                throw new InvalidDataException("Unexpected research preview row");
            foreach(var il in instructions){
                yield return il;
                if(!il.Calls(sponsored))continue;
                count++;
                yield return new CodeInstruction(OpCodes.Ldarg_0);
                yield return new CodeInstruction(OpCodes.Ldarg_1);
                yield return preview?new CodeInstruction(OpCodes.Ldloc_S,(byte)12):new CodeInstruction(OpCodes.Ldarg_2);
                yield return new CodeInstruction(OpCodes.Call,Method(typeof(MinorPolicy),"Fee"));
            }
            if(count!=(preview?3:1))throw new InvalidDataException("Unexpected research fee call sites");
        }
        static void ProjectQuote(ref int __0,object __1,string __2,object __3,bool __4){
            if(!__4)__0=Fee(__0,__1,__2,__3);
        }

        // Make a per-request copy so mod toggles, saves and other commanders keep their original entries.
        static T ForCaptain<T>(object state,string side,T entry) where T:class {
            if(entry==null)return null;
            string id=(string)Field(entry,"unit");
            Pool pool;
            if(Copies.TryGetValue(entry,out pool))return entry;
            int oldLimit,newLimit;
            string nation=(string)Field(entry,"nation");
            if(!PoolUnits.Contains(id)&&id!="dcm90_if_de_tiger"&&id!="d9_review_039_ara_meko360h2")return entry;
            int year;
            if(!Equals(Field(entry,"side"),side)||!OwnCampaign(state,side,nation,out year))return entry;
            if(Pools.TryGetValue(year+"\t"+nation+"\t"+id,out pool)){oldLimit=pool.Old;newLimit=pool.Cap;}
            else if(id=="dcm90_if_de_tiger"&&nation=="Germany"){oldLimit=1;newLimit=12;}
            else if(id=="d9_review_039_ara_meko360h2"&&nation=="Argentina"&&year==1985){oldLimit=6;newLimit=4;}
            else return entry;
            if(!String.IsNullOrEmpty((string)Field(entry,"pool")) || ((Field(entry,"poolAlso") as IEnumerable)?.Cast<object>().Any()??false))
                return entry;
            if(!Equals(entry.GetType().GetProperty("Limit",Fields).GetValue(entry,null),oldLimit))return entry;
            var adjusted=(T)Clone.Invoke(entry,null);
            adjusted.GetType().GetField("limit",Fields).SetValue(adjusted,newLimit);
            if(pool!=null)Copies.Add(adjusted,pool);
            return adjusted;
        }
        static void Catalogue<T>(object __instance,string __0,ref IEnumerable<T> __result) where T:class {
            if(__result==null)return;
            var state=Field(__instance,"_state");
            __result=__result.Select(entry=>ForCaptain(state,__0,entry));
        }
        static void IncludeVariants(object __1,ref List<string> __result){
            Pool group;
            if(__1!=null && Copies.TryGetValue(__1,out group))
                __result=__result.Concat(group.Members).Distinct(StringComparer.OrdinalIgnoreCase).ToList();
        }
        static void CapacityCheck<T>(object __0,ref T __2) where T:class {
            if(__2!=null)__2=ForCaptain(__0,(string)Field(__2,"side"),__2);
        }
    }
}
