using System;
using System.Reflection;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using DCM90s.BattleResultFix;
using HarmonyLib;
class Regression
{
    static Assembly dcm;
    static Type exit;
    static MethodInfo summary;
    static object New(Type t) { return Activator.CreateInstance(t,true); }
    static void Require(bool ok,string msg) { if(!ok) throw new Exception(msg); }
    static string Summary(int count, bool early, bool allies) {
        var verdict = New(summary.GetParameters()[1].ParameterType);
        verdict.GetType().GetField("Early").SetValue(verdict,early);
        verdict.GetType().GetField("ToAllies").SetValue(verdict,allies);
        var field=verdict.GetType().GetField("Groups");
        var groups=(IList)field.GetValue(verdict);
        for(int i=0;i<count;i++) groups.Add(New(field.FieldType.GetGenericArguments()[0]));
        try { return (string)summary.Invoke(null,new object[]{New(summary.GetParameters()[0].ParameterType),verdict,1.2,new List<string>()}); }
        catch(TargetInvocationException ex) { if(ex.InnerException is InvalidOperationException) return "EX:"+ex.InnerException.Message; throw; }
    }
    // Recreate the observed intermediate verdict so Settle follows the same path on a plain Mono host.
    // The readback, result builder and loss counting are the real DCM 1.0.4 methods.
    static bool RecordedVerdict(ref object __result) {
        __result=New(summary.GetParameters()[1].ParameterType);
        __result.GetType().GetField("Early").SetValue(__result,true);
        return false;
    }
    static void Set(object o,string name,object val) { o.GetType().GetField(name).SetValue(o,val); }
    static object StockSettlement(int ourLosses, int theirLosses) {
        var m=AccessTools.DeclaredMethod(exit,"Settle");
        var plan=New(m.GetParameters()[0].ParameterType);
        var ef=plan.GetType().GetField("Engagement");
        var engagement=New(ef.FieldType);
        Set(engagement,"PlayerSideId","blue"); ef.SetValue(plan,engagement);
        var uf=plan.GetType().GetField("Units"); var units=(IList)uf.GetValue(plan);
        var losses=new HashSet<string>();
        foreach(bool ours in new[]{true,false}) {
            int sunk=ours?ourLosses:theirLosses;
            for(int i=0;i<=sunk;i++) {
                string side=ours?"blue":"red"; string tag=side+i;
                var unit=New(uf.FieldType.GetGenericArguments()[0]);
                Set(unit,"Tag",tag); Set(unit,"SideId",side); Set(unit,"UnitIni","test_ship");
                Set(unit,"Kind",Enum.ToObject(unit.GetType().GetField("Kind").FieldType,0));
                units.Add(unit); if(i<sunk) losses.Add(tag);
            }
        }
        var readback=New(m.GetParameters()[1].ParameterType);
        Set(readback,"Destroyed",losses); Set(readback,"Hours",1.2);
        var result=m.Invoke(null,new object[]{plan,readback,null});
        var reported=(HashSet<string>)result.GetType().GetField("Destroyed").GetValue(result);
        Require(reported.SetEquals(losses),"Loss identifiers changed.");
        Require((string)result.GetType().GetField("Settled").GetValue(result)=="교전을 종료했습니다.","Expected empty-verdict summary.");
        return result;
    }
    static void Main() {
        dcm=Assembly.LoadFrom("DynamicCampaignMod.dll");
        exit=dcm.GetType("DynamicCampaignMod.Core.Sim.BattleExit",true);
        summary=AccessTools.DeclaredMethod(exit,"SettledText");
        var baseline=new Dictionary<string,string>();
        foreach(int n in new[]{0,1,2}) foreach(bool e in new[]{false,true}) foreach(bool a in new[]{false,true}) {
            var s=Summary(n,e,a); baseline[n+" "+e+" "+a]=s;
            Require((n==0)==s.StartsWith("EX:"),"Unexpected stock result: "+s);
        }
        Console.WriteLine("Stock 1.0.4 verified: four empty cases fail; eight nonempty cases return text.");
        var fixture=new Harmony("qa.recorded.verdict");
        fixture.Patch(AccessTools.DeclaredMethod(exit,"Verdict"),prefix:new HarmonyMethod(typeof(Regression),"RecordedVerdict"));
        try { StockSettlement(2,0); throw new Exception("Expected stock failure in Settle"); }
        catch(TargetInvocationException ex) {
            Require(ex.InnerException is InvalidOperationException && ex.InnerException.StackTrace.Contains("SettledText"),"Unexpected fixture exception: "+ex.InnerException);
        }
        var entry=new Entry(); entry.TriggerEntryPoint(); entry.TriggerEntryPoint();
        var patches=Harmony.GetPatchInfo(summary);
        Require(patches!=null && patches.Prefixes.Count(p=>p.owner=="dcm90s.fix.battleresult")==1,"Hotfix did not attach once.");
        foreach(int n in new[]{0,1,2}) foreach(bool e in new[]{false,true}) foreach(bool a in new[]{false,true}) {
            string expected=n==0?"교전을 종료했습니다.":baseline[n+" "+e+" "+a];
            Require(Summary(n,e,a)==expected,"Patched case failed "+n+" "+e+" "+a);
        }
        StockSettlement(2,0); StockSettlement(0,2); StockSettlement(1,1);
        Console.WriteLine("PASS real Settle with recorded zero-group verdict: two friendly, two enemy, and one on each side; only destroyed identifiers persisted in result.");
        Console.WriteLine("PASS live Harmony hook: 4 empty verdicts return safely, 8 normal reports equal stock; repeat boot installs one prefix.");
    }
}
