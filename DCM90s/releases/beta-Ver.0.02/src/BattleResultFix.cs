using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using AnchorChain;
using BepInEx.Logging;
using HarmonyLib;

[assembly: AssemblyVersion("0.0.2.0")]
namespace DCM90s.BattleResultFix
{
    [ACPlugin("dcm90s.fix.battleresult", "DCM90s 베타 Ver.0.02 · 전투 결과", "0.0.2", null, new string[] { "dynamiccampaignmod" })]
    public sealed class Entry : IAnchorChainMod
    {
        const string Owner = "dcm90s.fix.battleresult";
        static FieldInfo groups;
        static bool installed;
        static readonly ManualLogSource Log = Logger.CreateLogSource("DCM90s BattleResultFix");

        public void TriggerEntryPoint()
        {
            if (installed) return;
            var dcm = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "DynamicCampaignMod");
            if (dcm == null || dcm.GetName().Version != new Version(1, 0, 4, 0))
            {
                Log.LogWarning("Inactive. Expected DynamicCampaignMod 1.0.4.0.");
                return;
            }

            var exit = dcm.GetType("DynamicCampaignMod.Core.Sim.BattleExit", true);
            var plan = dcm.GetType("DynamicCampaignMod.Core.State.BattlePlan", true);
            var verdict = exit.GetNestedType("LeaveVerdict", AccessTools.all);
            var target = verdict == null ? null : AccessTools.DeclaredMethod(exit, "SettledText",
                new[] { plan, verdict, typeof(double), typeof(ICollection<string>) });
            groups = verdict == null ? null : AccessTools.DeclaredField(verdict, "Groups");
            if (target == null || !target.IsStatic || target.ReturnType != typeof(string) ||
                groups == null || !typeof(ICollection).IsAssignableFrom(groups.FieldType))
            {
                Log.LogWarning("Inactive. The battle summary interface is incompatible.");
                return;
            }

            new Harmony(Owner).Patch(target, prefix: new HarmonyMethod(typeof(Entry), nameof(FormatEmptyVerdict)));
            installed = true;
            Log.LogInfo("READY - DCM90s Beta Ver.0.02 / DCM 1.0.4 battle exit.");
        }

        // Only the summary needs a fallback. Let DCM finish calculating and applying the original loss records.
        static bool FormatEmptyVerdict(object __1, ref string __result)
        {
            if (((ICollection)groups.GetValue(__1)).Count != 0) return true;
            __result = "교전을 종료했습니다.";
            return false;
        }
    }
}
