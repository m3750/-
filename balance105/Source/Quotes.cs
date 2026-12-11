using System;
using System.Reflection;
using System.Runtime.CompilerServices;
using HarmonyLib;
using static DCM90s.OrderGate04.Entry;

namespace DCM90s.OrderGate04 {
    internal static class Quotes {
        sealed class Quote {
            internal object State, Row, Item;
            internal string Nation, Unit, Side, Port, Blocked;
            internal int Base, Total;
            internal bool External;
            internal bool Same(Quote q) {
                return q!=null && State==q.State && Row==q.Row && Item==q.Item &&
                    Nation==q.Nation && Unit==q.Unit && Side==q.Side && Port==q.Port &&
                    Base==q.Base && Total==q.Total && External==q.External;
            }
        }
        sealed class Screen {internal Quote Display;}
        static readonly ConditionalWeakTable<object,Screen> screens=new ConditionalWeakTable<object,Screen>();
        static MethodInfo pick,needs,premium,grant,getOrCreate,lookup,draw,message;
        static object table;
        static FieldInfo chosenRow,sim,shownCost;
        internal static void Install(Harmony h,Assembly native,Assembly yards){
            Type addon=yards.GetType("DCM90s.AlliedYards.Entry",true);
            if(!(bool)Field(addon,"installed").GetValue(null))throw new InvalidOperationException("AlliedYards has not initialized");
            pick=Method(addon,"Pick",3);needs=Method(addon,"NeedsResearch",2);premium=Method(addon,"Premium",1);
            table=Field(addon,"quotes").GetValue(null);getOrCreate=Method(table.GetType(),"GetOrCreateValue",1);
            lookup=Method(table.GetType(),"TryGetValue",2);
            Type view=native.GetType("DynamicCampaignMod.UI.Strategy.ProcurementViewModel",true);
            chosenRow=Field(view,"_asked");sim=Field(view,"_sim");shownCost=Field(view,"_cost");
            grant=Method(native.GetType("DynamicCampaignMod.Core.Sim.Shipyards",true),"GrantCostOf",2);
            draw=Method(view,"BuildAskDetail",1);message=Method(view,"set_Message",1);
            h.Patch(Method(native.GetType("DynamicCampaignMod.Core.Sim.Admiralty",true),"RequestList",2),
                postfix:new HarmonyMethod(typeof(Quotes),"ListPrices"){priority=Priority.Last,after=new[]{"dcm90s.balance105.yards"}});
            h.Patch(draw,prefix:Hook("BeforeDraw"),postfix:Hook("AfterDraw"));
            h.Patch(Method(view,"AskSelected",0),prefix:Hook("BeforeClick"));
        }
        static HarmonyMethod Hook(string n){return new HarmonyMethod(typeof(Quotes),n){priority=Priority.First+100};}
        static Quote Read(object view,Quote previous) {
            return ReadRow(Get(sim.GetValue(view),"Admiralty"),chosenRow.GetValue(view),previous);
        }
        static Quote ReadRow(object adm,object row,Quote previous=null) {
            if(row==null||(bool)Get(row,"Aircraft")||(int)Get(row,"Count")!=1)return null;
            var state=Get(adm,"_state");
            if(Convert.ToString(Get(state,"Mode"))!="Career")return null;
            var item=Get(row,"Entry");if(item==null)return null;
            var nation=(string)Get(row,"Nation");var unit=(string)Get(row,"Unit");var side=(string)Get(state,"PlayerSideId");
            if(!Equals(Get(item,"nation"),nation)||!Equals(Get(item,"unit"),unit)||!Equals(Get(item,"side"),side))return null;
            var args=new object[]{state,row,false};
            var port=pick.Invoke(null,args);bool external=(bool)args[2];
            if(!external && (previous==null||previous.Row!=row||previous.State!=state||previous.Item!=item))
                return null;
            if(external) {
                if((bool)needs.Invoke(null,new[]{state,row}))
                    return new Quote{External=true,Blocked="이 함급의 연구를 먼저 완료하세요."};
                if(port==null)return new Quote{External=true,Blocked="현재 발주할 수 있는 아군 조선소가 없습니다."};
            }
            var shipyards=Get(adm,"Yards");
            // The native surface-ship request list uses GrantCostOf(entry,0) for one hull.
            int baseCost=(int)grant.Invoke(shipyards,new object[]{item,0});
            if(baseCost<0)throw new InvalidOperationException("Invalid native grant cost");
            if(external) {
                int rowCost=(int)Get(row,"Cost");
                var argsOld=new object[]{row,null};
                bool hasOld=(bool)lookup.Invoke(table,argsOld);
                if(rowCost!=baseCost && !(hasOld&&rowCost==(int)Get(argsOld[1],"Price")))
                    throw new InvalidOperationException("Unrecognized request price; reopen the yard");
            }
            return new Quote{Row=row,Item=item,State=state,Unit=unit,Nation=nation,Side=side,External=external,
                Port=port==null?null:(string)Get(port,"id"),Base=baseCost,
                Total=external?(int)premium.Invoke(null,new object[]{baseCost}):baseCost};
        }
        static void Register(Quote q) {
            // Same object as the real AlliedYards.Begin lookup. Never grant here.
            object cached=getOrCreate.Invoke(table,new[]{q.Row});
            Set(cached,"Base",q.Base);Set(cached,"Price",q.Total);Set(q.Row,"Cost",q.Total);
        }
        static void ListPrices(object __instance,object __result) {
            if(__result==null||Convert.ToString(Get(Get(__instance,"_state"),"Mode"))!="Career")return;
            foreach(object r in (System.Collections.IEnumerable)__result){
                try{var q=ReadRow(__instance,r);if(q!=null&&q.External&&q.Blocked==null)Register(q);}
                catch(Exception ex){Warn(ex);}
            }
        }
        static void BeforeDraw(object __instance,out Quote __state) {
            __state=null;
            var screen=screens.GetOrCreateValue(__instance);
            var previous=screen.Display;
            bool wasExternal=previous!=null&&previous.External;
            screen.Display=null;
            try {
                var q=Read(__instance,previous);
                if(q==null||q.Blocked!=null||(!q.External&&!wasExternal))return;
                Register(q);
                __state=q;
            } catch(Exception ex){Warn(ex);}
        }
        static void AfterDraw(object __instance,Quote __state) {
            if(__state!=null && chosenRow.GetValue(__instance)==__state.Row &&
               (int)shownCost.GetValue(__instance)==__state.Total)
                screens.GetOrCreateValue(__instance).Display=__state;
        }
        static bool BeforeClick(object __instance) {
            var screen=screens.GetOrCreateValue(__instance);
            var old=screen.Display;
            try {
                var q=Read(__instance,old);
                if(q!=null&&q.Blocked!=null) {
                    screen.Display=null;
                    message.Invoke(__instance,new object[]{q.Blocked});
                    return false;
                }
                if(old==null&&(q==null||!q.External))return true;
                if(q!=null&&q.Same(old)&&(int)shownCost.GetValue(__instance)==q.Total &&
                   (int)Get(q.Row,"Cost")==q.Total) {
                    // Consume the displayed quote. A second click requires a new displayed quote.
                    if(q.External)Register(q);
                    screen.Display=null;
                    return true;
                }
                var state=Get(sim.GetValue(__instance),"State");
                draw.Invoke(__instance,new[]{state});
                message.Invoke(__instance,new object[]{"발주 조건이 바뀌었습니다. 표시된 항구와 비용을 다시 확인하세요."});
            } catch(Exception ex){Warn(ex);message.Invoke(__instance,new object[]{"견적 확인 실패. 조선소를 다시 열어 주세요."});}
            return false;
        }
    }
}
