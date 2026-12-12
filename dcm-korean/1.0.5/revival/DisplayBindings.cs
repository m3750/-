using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;

namespace DcmKorean105 {
    public sealed partial class Entry {
        const string StartType = "DynamicCampaignMod.UI.Start.StartScreenViewModel";
        static readonly Dictionary<string, Dictionary<string,string>> displayRules =
            new Dictionary<string, Dictionary<string,string>>(StringComparer.Ordinal);
        static FieldInfo activeCampaign, campaignId;

        static string DisplayWord(string value) {
            string localized;
            return value != null && value != "Hold" && displayRules["word"].TryGetValue(value, out localized) ? localized : value;
        }

        static void ChoiceName(ref string __0) {
            // Only difficulty captions are derived from enum names. Their IDs stay in English.
            if (__0 == "Easy" || __0 == "Normal" || __0 == "Hard") __0 = DisplayWord(__0);
        }

        static void GroupTitle(ref string __0) { __0 = DisplayWord(__0); }

        static void CountDisplay(int __0, string __1, ref string __result) {
            switch (__1) {
                case "함대": case "fleet": __result = "함대 " + __0; break;
                case "기지": case "base": __result = "기지 " + __0; break;
                case "전선": case "front": __result = "전선 " + __0; break;
            }
        }

        static string ShortTitle(string title) {
            return title.StartsWith("DCM ", StringComparison.Ordinal) ? title.Substring(4) : title;
        }

        static void StartText(object __instance, MethodBase __originalMethod, ref string __result) {
            var definition = activeCampaign.GetValue(__instance);
            var id = definition == null ? null : (string)campaignId.GetValue(definition);
            Campaign c;
            if (__result == null || id == null || !entries.TryGetValue(id, out c)) return;
            if (__originalMethod.Name == "get_Title") {
                if (__result == ShortTitle(c.Title)) __result = ShortTitle(c.KoTitle);
            } else if (Markup(__result) == c.Brief) {
                __result = c.KoBrief.Replace("<LineBreak/>", "\n");
            }
        }

        static bool IsDisplayNameRead(CodeInstruction instruction) {
            var call = instruction.operand as MethodInfo;
            if (call != null && (instruction.opcode == OpCodes.Call || instruction.opcode == OpCodes.Callvirt)
                    && call.ReturnType == typeof(string)) {
                var type = call.DeclaringType.FullName;
                if (call.Name == "RankName" && (type == "DynamicCampaignMod.Core.Sim.Promotions"
                        || type == "DynamicCampaignMod.Core.Sim.PlayerCommander")) return true;
                if (type.StartsWith("DynamicCampaignMod.UI.TopBar.TopBarViewModel", StringComparison.Ordinal))
                    return call.Name == "get_ProgressLabel" || call.Name == "<Plate>g__Short|6";
            }
            var field = instruction.operand as FieldInfo;
            return instruction.opcode == OpCodes.Ldfld && field != null && field.FieldType == typeof(string)
                && ((field.DeclaringType.FullName == "DynamicCampaignMod.Core.Sim.RequestClass" && field.Name == "NeedsRank")
                    || (field.DeclaringType.FullName == "DynamicCampaignMod.Core.Data.RankDefinition" && field.Name == "name"));
        }

        static IEnumerable<CodeInstruction> Display(IEnumerable<CodeInstruction> instructions, MethodBase __originalMethod) {
            var key = __originalMethod.DeclaringType.FullName + "::" + __originalMethod.Name;
            Dictionary<string,string> rules;
            displayRules.TryGetValue(key, out rules);
            var word = typeof(Entry).GetMethod("DisplayWord", All);
            var code = instructions.ToList();
            for (int i = 0; i < code.Count; i++) {
                var instruction = code[i];
                var next = i + 1 < code.Count ? code[i + 1] : null;
                string translated;
                if (instruction.opcode == OpCodes.Ldstr && rules != null &&
                    rules.TryGetValue((string)instruction.operand, out translated) && CanTranslateLiteral(key, (string)instruction.operand, next)) {
                    var copy = new CodeInstruction(instruction);
                    copy.operand = translated;
                    yield return copy;
                } else {
                    yield return instruction;
                    if (IsDisplayNameRead(instruction) || IsCareerWord(key, instruction))
                        yield return new CodeInstruction(OpCodes.Call, word);
                    if (key == CareerType + "::.ctor" && Calls(instruction, Data + "CampaignDefinition", "WithoutPrefix")) {
                        yield return new CodeInstruction(OpCodes.Ldarg_1);
                        yield return new CodeInstruction(OpCodes.Call, typeof(Entry).GetMethod("CareerTitle", All));
                    }
                }
            }
        }

        static void AttachDisplay(Assembly dcm) {
            using (var lines = new StreamReader(typeof(Entry).Assembly.GetManifestResourceStream("bindings.tsv"), UTF8)) {
                string line;
                while ((line = lines.ReadLine()) != null) {
                    var parts = line.Split('\t');
                    Dictionary<string,string> rules;
                    if (!displayRules.TryGetValue(parts[0], out rules))
                        displayRules.Add(parts[0], rules = new Dictionary<string,string>(StringComparer.Ordinal));
                    rules.Add(Dec(parts[1]), Dec(parts[2]));
                }
            }
            // In 1.0.5 BuildDetail delegates the caption construction to these two methods.
            foreach (var helper in new[]{"FillCommanderHead", "FillDetailRest"})
                displayRules[AdmiraltyVm + "::" + helper] = displayRules[AdmiraltyVm + "::BuildDetail"];
            var career = new[]{"Record","Group","get_RankTitle","get_StrengthName","get_FlawName","get_StrengthKind","get_FlawKind"};
            var methods = displayRules.Keys.Where(key => key != "word").Concat(new[]{StartType + "::Ladder"})
                .Concat(career.Select(name => CareerType + "::" + name)).Distinct();
            foreach (var key in methods) {
                var split = key.Split(new[]{"::"}, StringSplitOptions.None);
                Install("display." + split[0].Substring(split[0].LastIndexOf('.') + 1) + "." + split[1], h => {
                    var type = dcm.GetType(split[0], true);
                    MethodBase method = split[1] == ".ctor" ? (MethodBase)type.GetConstructors(All).Single(c => !c.IsStatic)
                        : type.GetMethod(split[1], All);
                    h.Patch(method, transpiler:Hook("Display"));
                });
            }
            AttachRevival(dcm);
            Install("start-captions", h => {
                var type = dcm.GetType(StartType, true);
                activeCampaign = type.GetField("_campaign", All);
                campaignId = activeCampaign.FieldType.GetField("id", All);
                if (campaignId == null) throw new MissingFieldException("CampaignDefinition.id");
                h.Patch(type.GetMethod("get_Title", All), postfix:Hook("StartText"));
                h.Patch(type.GetMethod("get_Briefing", All), postfix:Hook("StartText"));
                h.Patch(type.GetMethod("Count", All), postfix:Hook("CountDisplay"));
                h.Patch(dcm.GetType("DynamicCampaignMod.UI.Start.StartChoice", true).GetMethod("set_Name", All),
                    prefix:Hook("ChoiceName"));
            });
            Install("yard-categories", h => h.Patch(dcm.GetType("DynamicCampaignMod.UI.Strategy.ShipyardGroup", true)
                .GetMethod("set_Title", All), prefix:Hook("GroupTitle")));
        }
    }
}
