using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using AnchorChain;
using HarmonyLib;
using BepInEx.Logging;


namespace DCM90s.TigerStart {
    [ACPlugin("dcm90s.balance105.tiger","DCM90s West German Tiger Starter","0.0.3",
        new string[]{},new string[]{"dynamiccampaignmod","sonssam.seapower.dcm.kotlinunlock"})]
    public class Entry : IAnchorChainMod {
        const string Tiger="dcm90_if_de_tiger", Proxy="ir_ffg_alvand", Germany="Germany";
        const BindingFlags Flags=BindingFlags.Static|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
        static readonly ManualLogSource Log=Logger.CreateLogSource("DCM90s Tiger Starter");
        static MethodInfo captainOwner, sideOf, makeClass;
        static Type factoryContext, factory;
        static FieldInfo contextDef, contextDb, contextNation, factoryOuter, factorySide, researchUnit;
        static Type definition,dbType,startClass;
        static MethodInfo ship, known;
        static FieldInfo unit,price,cost,submarine;
        static bool installed;
        static object Field(object obj,string key) {return obj.GetType().GetField(key,Flags).GetValue(obj);}

        static bool Applies(object def,string nation) {
            return nation==Germany && def!=null && !(bool)Field(def,"tutorial") && ((DateTime)Field(def,"start")).Year==1972 &&
                (string)Field(def,"id")=="bungalow.atlantic_1972_hold_the_gap";
        }
        static bool GermanCaptain(object state,string side) {
            var save=state;
            return save!=null && Applies(Field(save,"Definition"),Germany) && Equals(side,Field(save,"PlayerSideId")) &&
                Equals(captainOwner.Invoke(null,new object[]{save,side}),Germany);
        }
        static bool Starter(object state,string side,string unit,string nation) {
            return unit==Tiger && (nation==Germany || String.IsNullOrEmpty(nation)) && GermanCaptain(state,side);
        }
        static void Before(MethodInfo method, string hook, Harmony h) {
            h.Patch(method,new HarmonyMethod(typeof(Entry).GetMethod(hook,Flags)){priority=Priority.First});
        }
        public void TriggerEntryPoint() {
            if(installed)return;
            var host=AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a=>a.GetName().Name=="SeaPower.UnitUnlock");
            var game=AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a=>a.GetName().Name=="DynamicCampaignMod");
            if(!DCM90s.Balance105.Compat.Matches(game,DCM90s.Balance105.Compat.NativeHash) || !DCM90s.Balance105.Compat.Matches(host,DCM90s.Balance105.Compat.HostHash))return;
            var h=new Harmony("dcm90s.balance105.tiger");
            try {
                var native=game.GetType("DynamicCampaignMod.Core.Sim.CareerStarts",true);
                definition=game.GetType("DynamicCampaignMod.Core.Data.CampaignDefinition",true);
                dbType=game.GetType("DynamicCampaignMod.Core.Data.IUnitCatalog",true);
                startClass=native.GetNestedType("StartClass",Flags);
                unit=startClass.GetField("Unit",Flags);price=startClass.GetField("Price",Flags);
                cost=startClass.GetField("Cost",Flags);submarine=startClass.GetField("Submarine",Flags);
                ship=dbType.GetMethod("Ship",Flags);
                known=game.GetType("DynamicCampaignMod.Game.Units.UnitCatalog",true).GetMethod("Known",Flags,null,new[]{typeof(string)},null);
                if(ship==null||known==null||unit.FieldType!=typeof(string)||price.FieldType!=typeof(int)||cost.FieldType!=typeof(int)||submarine.FieldType!=typeof(bool))throw new MissingMemberException();
                factoryContext=native.GetNestedType("<>c__DisplayClass23_0",Flags);
                factory=native.GetNestedType("<>c__DisplayClass23_1",Flags);
                contextDef=factoryContext.GetField("definition",Flags); contextDb=factoryContext.GetField("catalog",Flags);
                contextNation=factoryContext.GetField("nation",Flags); factoryOuter=factory.GetField("CS$<>8__locals1",Flags);
                factorySide=factory.GetField("side",Flags); sideOf=native.GetMethod("SideOf",Flags);
                makeClass=factory.GetMethod("<Catalogue>b__6",Flags,null,new[]{typeof(ValueTuple<string,bool>)},null);
                if(contextDef.FieldType!=definition||contextDb.FieldType!=dbType||
                    contextNation.FieldType!=typeof(string)||factoryOuter.FieldType!=factoryContext||
                    factorySide.FieldType!=sideOf.ReturnType||makeClass.ReturnType!=startClass)
                    throw new InvalidOperationException("Unexpected CareerStarts catalogue factory");
                var economy=host.GetType("SeaPower.UnitUnlock.Economy",true);
                captainOwner=economy.GetMethod("CaptainOwner",Flags);
                var rows=host.GetType("SeaPower.UnitUnlock.Catalog",true).GetMethod("Researchable",Flags);
                var rowType=rows.ReturnType.GetElementType();
                researchUnit=rowType.GetField("Unit",Flags);
                if(captainOwner==null || researchUnit.FieldType!=typeof(string))throw new MissingMemberException();
                var legacy=host.GetType("SeaPower.UnitUnlock.CampaignRules03",true).GetMethod("GermanRoster",Flags);
                Before(legacy,"UseNativeRoster",h);
                var catalogue=native.GetMethod("Catalogue",Flags);
                h.Patch(catalogue,postfix:new HarmonyMethod(typeof(Entry).GetMethod("StartingShips",Flags).MakeGenericMethod(startClass)){priority=Priority.Last,after=new[]{"sonssam.seapower.dcm.kotlinunlock.formation"}});
                Before(economy.GetMethod("IsUnlockedFor",Flags),"AlreadyUnlocked",h);
                Before(economy.GetMethod("PriceFor",Flags),"FreeUnlock",h);
                Before(host.GetType("SeaPower.UnitUnlock.FleetCatalog",true).GetMethod("IsResearchOnly",Flags),"NotResearchOnly",h);
                h.Patch(rows,postfix:new HarmonyMethod(typeof(Entry).GetMethod("Projects",Flags).MakeGenericMethod(rowType)));
                installed=true;
                Log.LogInfo("READY · 서독 1972 티거급 조기 도입");
            } catch(Exception ex){h.UnpatchSelf();Log.LogError(ex);}
        }
        // The old hook expected a CatalogueEntry with lowercase 'side' and 'nation'.
        // Native StartClass rows have neither. Keep the native cached list intact.
        static bool UseNativeRoster(object __0,ref object __result) {
            if(__0==null || !__0.GetType().IsGenericType || __0.GetType().GetGenericArguments()[0]!=startClass)return true;
            __result=__0;
            return false;
        }
        static void StartingShips<T>(object __0,object __1,string __2,ref List<T> __result) where T:class {
            if(!Applies(__0,__2)||__result==null||__1==null)return;
            if(known.DeclaringType.IsInstanceOfType(__1) && !(bool)known.Invoke(__1,new object[]{Tiger}))return;
            if(ship.Invoke(__1,new object[]{Tiger})==null)return;
            var side=sideOf.Invoke(null,new object[]{__0,__2});
            if(side==null)return;
            var outer=Activator.CreateInstance(factoryContext,true);
            contextDef.SetValue(outer,__0);contextDb.SetValue(outer,__1);contextNation.SetValue(outer,__2);
            var inner=Activator.CreateInstance(factory,true);
            factoryOuter.SetValue(inner,outer);factorySide.SetValue(inner,side);
            // Always build an ordinary row. A previous extension can mark an existing Tiger
            // object as requiring a research purchase during first formation.
            var row=(T)makeClass.Invoke(inner,new object[]{new ValueTuple<string,bool>(Tiger,false)});
            if(!Equals(unit.GetValue(row),Tiger) || (int)price.GetValue(row)<=0 || (int)cost.GetValue(row)<=0 || (bool)submarine.GetValue(row))return;
            var list=new List<T>(__result.Count+1);
            bool added=false;
            foreach(var item in __result){
                var key=item==null?null:(string)unit.GetValue(item);
                if(key==Proxy||key==Tiger){
                    if(!added)list.Add(row);
                    added=true;
                }else list.Add(item);
            }
            if(!added)list.Add(row);
            __result=list;
        }
        static bool AlreadyUnlocked(object __0,string __1,string __2,string __3,ref bool __result) {
            if(!Starter(__0,__1,__2,__3))return true;
            __result=true;return false;
        }
        static bool FreeUnlock(object __0,string __1,string __2,string __3,ref int __result) {
            if(!Starter(__0,__1,__2,__3))return true;
            __result=0;return false;
        }
        static bool NotResearchOnly(object __0,string __1,string __2,string __3,ref bool __result) {
            if(!Starter(__0,__1,__2,__3))return true;
            __result=false;return false;
        }
        static void Projects<T>(object __0,string __1,ref T[] __result) where T:class {
            if(__result==null||__result.Length==0||!GermanCaptain(__0,__1))return;
            if(__result.Any(row=>row!=null&&Equals(researchUnit.GetValue(row),Tiger)))
                __result=__result.Where(row=>row==null||!Equals(researchUnit.GetValue(row),Tiger)).ToArray();
        }
    }
}
