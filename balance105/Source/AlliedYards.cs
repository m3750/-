using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using AnchorChain;
using HarmonyLib;
using BepInEx.Logging;

namespace DCM90s.AlliedYards {
    [ACPlugin("dcm90s.balance105.yards","DCM90s Captain Allied Yards 1.0.5","0.4.1",new string[]{},new string[]{"dynamiccampaignmod","sonssam.seapower.dcm.kotlinunlock"})]
    public class Entry:IAnchorChainMod {
        const BindingFlags B=BindingFlags.Instance|BindingFlags.Static|BindingFlags.NonPublic|BindingFlags.Public;
        static readonly ManualLogSource Log=Logger.CreateLogSource("DCM90s Allied Yards");
        static MethodInfo owned,knownOwner,registered,ready;static bool installed;
        [ThreadStatic] static bool probing;
        [ThreadStatic] static object chosen;
        sealed class Quote { internal int Base; internal int Price; }
        static readonly ConditionalWeakTable<object,Quote> quotes=new ConditionalWeakTable<object,Quote>();
        static object V(object o,string name){return o.GetType().GetField(name,B).GetValue(o);}
        static void Set(object o,string name,object v){o.GetType().GetField(name,B).SetValue(o,v);}
        static MethodInfo M(Type type,string name,int n){return type.GetMethods(B).Single(x=>x.Name==name&&x.GetParameters().Length==n);}
        static void Patch(Harmony h,MethodInfo target,string prefix,string postfix,string finalizer=null) {
            Func<string,HarmonyMethod> hook=s=>{ if(s==null)return null;var m=typeof(Entry).GetMethod(s,B);return new HarmonyMethod(m.IsGenericMethodDefinition?m.MakeGenericMethod(target.ReturnType):m); };
            var pre=hook(prefix);if(pre!=null)pre.priority=Priority.First;
            h.Patch(target,pre,hook(postfix),null,hook(finalizer),null);
        }
        public void TriggerEntryPoint(){
            if(installed)return;
            var all=AppDomain.CurrentDomain.GetAssemblies();
            var native=all.FirstOrDefault(a=>a.GetName().Name=="DynamicCampaignMod");
            var mod=all.FirstOrDefault(a=>a.GetName().Name=="SeaPower.UnitUnlock");
            if(!DCM90s.Balance105.Compat.Matches(native,DCM90s.Balance105.Compat.NativeHash)||!DCM90s.Balance105.Compat.Matches(mod,DCM90s.Balance105.Compat.HostHash))return;
            var h=new Harmony("dcm90s.balance105.yards");
            try {
                var ports=mod.GetType("SeaPower.UnitUnlock.NationalPorts",true);
                owned=M(ports,"Owned",4);knownOwner=M(mod.GetType("SeaPower.UnitUnlock.Economy",true),"CaptainOwner",2);
                registered=M(mod.GetType("SeaPower.UnitUnlock.ResearchPolicy",true),"Find",2);
                ready=M(mod.GetType("SeaPower.UnitUnlock.Economy",true),"ProjectReadyForOrder03",4);
                var adm=native.GetType("DynamicCampaignMod.Core.Sim.Admiralty",true);
                Patch(h,owned,null,"AddPorts");
                Patch(h,M(adm,"RequestList",2),null,"Prices");
                Patch(h,M(adm,"Ask",2),"Begin",null,"End");
                Patch(h,M(adm,"RequestPort",1),null,"DeliverHere");
                Patch(h,M(ports,"BookedOpen",2),null,"Booked");
                installed=true;Log.LogInfo("READY · 함장 동맹 조선소");
            }catch(Exception e){h.UnpatchSelf();Log.LogError(e);}
        }
        static bool Own(object state,string side,string nation){
            return state!=null&&!String.IsNullOrEmpty(nation)&&Equals(knownOwner.Invoke(null,new object[]{state,side}),nation);
        }
        static object Port(object state,object def,string side,string nation,string booked=null){
            var names=(IDictionary)V(def,"yards");var bases=(IEnumerable)V(def,"bases");
            if(names==null||bases==null)return null;
            var own=names[nation] as string;
            var ids=new List<string>();
            Action<string> add=line=>{if(line!=null)foreach(string id in line.Split(',')){string key=id.Trim();if(key.Length!=0&&!ids.Contains(key))ids.Add(key);}};
            add(own);
            foreach(string country in names.Keys.Cast<string>().OrderBy(x=>x,StringComparer.Ordinal))add(names[country] as string);
            MethodInfo holder=M(state.GetType(),"OwnerOf",1);
            foreach(string id in ids){
                if(booked!=null&&booked!=id)continue;
                foreach(object b in bases){
                    if(!Equals(V(b,"id"),id))continue;
                    var kind=V(b,"kind");
                    if(!kind.Equals(Enum.Parse(kind.GetType(),"Port"))&&!kind.Equals(Enum.Parse(kind.GetType(),"NavalBase")))break;
                    // Require a friendly yard, currently held, in an allied country's territory.
                    if(!Equals(V(b,"side"),side)||Equals(V(b,"nation"),nation)||!Equals(holder.Invoke(state,new object[]{id}),side))break;
                    return b;
                }
            }
            return null;
        }
        static bool HasOrdinaryPort(object state,object def,string side,string nation){
            bool prior=probing;probing=true;
            try{return ((IList)owned.Invoke(null,new object[]{def,state,side,nation})).Count>0;}
            finally{probing=prior;}
        }
        static void AddPorts(object __0,object __1,string __2,string __3,List<object> __result){
            if(probing||__result==null||__result.Count!=0||!Own(__1,__2,__3))return;
            object port=Port(__1,__0,__2,__3);if(port!=null)__result.Add(port);
        }
        internal static int Premium(int cost){return cost<=0?cost:checked(cost+(int)(((long)cost+3)/4));}
        static bool NeedsResearch(object state,object r){
            string n=(string)V(r,"Nation"), unit=(string)V(r,"Unit"),side=(string)V(state,"PlayerSideId");
            return registered.Invoke(null,new object[]{n,unit})!=null&&!(bool)ready.Invoke(null,new object[]{state,side,unit,n});
        }
        static object Pick(object state,object r,out bool outsourced){
            outsourced=false;
            if(r==null||(bool)V(r,"Aircraft"))return null;
            string side=(string)V(state,"PlayerSideId"),nation=(string)V(r,"Nation");
            object entry=V(r,"Entry");
            if(entry==null || !Equals(V(entry,"nation"),nation)||!Equals(V(entry,"side"),side)||!Own(state,side,nation))return null;
            object d=V(state,"Definition");
            if(HasOrdinaryPort(state,d,side,nation))return null;
            outsourced=true;return Port(state,d,side,nation);
        }
        static void Prices(object __instance,object __result){
            object state=V(__instance,"_state");if(__result==null||Convert.ToString(V(state,"Mode"))!="Career")return;
            foreach(object r in (IEnumerable)__result){
                bool external;object p=Pick(state,r,out external);
                if(!external)continue;
                if(NeedsResearch(state,r)){Set(r,"Barred","이 함급의 연구를 먼저 완료하세요.");continue;}
                if(p==null){Set(r,"Barred","현재 발주할 수 있는 아군 조선소가 없습니다.");continue;}
                var q=quotes.GetValue(r,x=>new Quote{Base=(int)V(x,"Cost")});q.Price=Premium(q.Base);
                Set(r,"Cost",q.Price);
            }
        }
        static void Begin(object __instance,object __0,out object __state){
            __state=chosen;chosen=null;if(__0==null)return;
            var state=V(__instance,"_state");bool external;var p=Pick(state,__0,out external);
            Quote q;
            if(!external){
                if(quotes.TryGetValue(__0,out q))Set(__0,"Cost",q.Base);
                return;
            }
            if(NeedsResearch(state,__0)){Set(__0,"Barred","이 함급의 연구를 먼저 완료하세요.");return;}
            if(p==null){Set(__0,"Barred","현재 발주할 수 있는 아군 조선소가 없습니다.");return;}
            if(!quotes.TryGetValue(__0,out q)){Set(__0,"Barred","발주 조건이 바뀌었습니다. 조선소를 다시 열어 위탁 비용을 확인하세요.");return;}
            Set(__0,"Cost",q.Price);chosen=p;
        }
        static Exception End(object __state,Exception __exception){chosen=__state;return __exception;}
        // Bind the native return type at installation time using a closed generic postfix.
        static void DeliverHere<T>(bool __0,ref T __result) where T:class{
            if(!__0&&chosen!=null)__result=(T)chosen;
        }
        static void Booked(object __0,object __1,ref object __result){
            if(__result!=null||__1==null||!(bool)V(__1,"Requested")||(bool)V(__1,"Aircraft"))return;
            string side=(string)V(__1,"SideId"),n=(string)V(__1,"Nation");
            if(!Own(__0,side,n))return;
            string id=V(__1,"YardId") as string;if(String.IsNullOrEmpty(id))return;
            __result=Port(__0,V(__0,"Definition"),side,n,id);
        }
    }
}
