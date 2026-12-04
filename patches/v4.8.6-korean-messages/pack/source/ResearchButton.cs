using System;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using HarmonyLib;
class ResearchButton {
    const BindingFlags All=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
    static void Main(string[] args) {
        var game=Assembly.LoadFrom(args[0]);
        var host=Assembly.LoadFrom(args[1]);
        var vm=game.GetType("DynamicCampaignMod.UI.Strategy.ProcurementViewModel",true);
        var fleet=host.GetType("SeaPower.UnitUnlock.FleetCatalog");
        var shop=host.GetType("SeaPower.UnitUnlock.ShopUi");
        var career=host.GetType("SeaPower.UnitUnlock.CareerUi");
        var asks=vm.GetField("_asks",All);
        shop.GetField("fAsks",All).SetValue(null,asks);
        var h=new Harmony("qa.dcm486.navigation");
        h.Patch(vm.GetMethod("OrderSelected",All),new HarmonyMethod(shop.GetMethod("OrderPrefix",All)));
        h.Patch(vm.GetMethod("AskSelected",All),new HarmonyMethod(career.GetMethod("Click",All)));
        var data=FormatterServices.GetUninitializedObject(vm);
        var action=(Action)Delegate.CreateDelegate(typeof(Action),data,vm.GetMethod("OrderSelected",All));
        var command=game.GetType("DynamicCampaignMod.UI.Kit.ViewModel").GetMethod("Command",All).Invoke(null,new object[]{"Order",action});
        foreach(var department in new[]{true,false}) {
            int visits=0; bool actualChannel=!department;
            fleet.GetField("Navigate482",All).SetValue(null,(Func<object,bool,bool>)((instance,channel)=>{
                if(!ReferenceEquals(instance,data))throw new Exception("Wrong procurement view");
                actualChannel=channel;
                visits++;
                return false;
            }));
            asks.SetValue(data,department);
            // DelegateCommand in Sea Power implements ICommand.
            command.GetType().GetMethod("Execute",All).Invoke(command,new object[]{null});
            if(actualChannel!=department)throw new Exception("Wrong research context: career="+department+", callback career="+actualChannel);
            if(visits!=1)throw new Exception("button routed "+visits+" times: career="+department);
        }
        Console.WriteLine("PASS DCM Order command > OrderSelected > correct navigation callback, both modes, exactly once.");
    }
}
