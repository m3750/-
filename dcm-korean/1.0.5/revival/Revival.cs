using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;

namespace DcmKorean105 {
    public sealed partial class Entry {
        const string Root = "DynamicCampaignMod.";
        const string Data = Root + "Core.Data.";
        const string Sim = Root + "Core.Sim.";
        const string State = Root + "Core.State.";
        const string CareerType = Root + "UI.Start.CareerSetupViewModel";
        const string AdmiraltyVm = Root + "UI.Strategy.AdmiraltyViewModel";

        static bool Calls(CodeInstruction instruction, string type, string name) {
            var m = instruction.operand as MethodInfo;
            return (instruction.opcode == OpCodes.Call || instruction.opcode == OpCodes.Callvirt)
                && m != null && m.Name == name && m.DeclaringType.FullName == type;
        }

        static bool CanTranslateLiteral(string key, string value, CodeInstruction next) {
            // The same word is also the window ID for IsOpen, Show, ViewOf and Fallbacks.
            if (key != Root + "UI.CampaignUI::ShowAward" || value != "citation") return true;
            return next != null && (next.opcode == OpCodes.Br_S || next.opcode == OpCodes.Br);
        }

        static bool IsCareerWord(string key, CodeInstruction instruction) {
            if (!key.StartsWith(CareerType + "::", StringComparison.Ordinal)) return false;
            var field = instruction.operand as FieldInfo;
            if (instruction.opcode == OpCodes.Ldfld && field != null)
                return (field.DeclaringType.FullName == Sim + "PlayerCommander+Background" && field.Name == "Branch")
                    || (field.DeclaringType.FullName == Data + "TraitDefinition" && field.Name == "name");
            if (key == CareerType + "::Group") {
                var m = instruction.operand as MethodInfo;
                return instruction.opcode == OpCodes.Callvirt && m != null && m.Name == "get_Key"
                    && m.DeclaringType.IsGenericType && m.DeclaringType.GetGenericTypeDefinition() == typeof(IGrouping<,>);
            }
            if (key == CareerType + "::ListModPortraits")
                return instruction.opcode == OpCodes.Ldstr && Equals(instruction.operand, "Portrait");
            return Calls(instruction, Sim + "CareerRecord", "TraitGroup");
        }

        static string CareerTitle(string title, object definition) {
            var id = definition == null || campaignId == null ? null : (string)campaignId.GetValue(definition);
            Campaign campaign;
            return id != null && entries.TryGetValue(id, out campaign) && title == ShortTitle(campaign.Title)
                ? ShortTitle(campaign.KoTitle) : title;
        }

        static string PostureText(string text) { return text == "Hold" ? displayRules["word"][text] : text; }
        static void RangeText(ref string __0) {
            if (__0 == "Hold") __0 = "거리 유지";
            else if (__0 == "Hold next") __0 = "다음 구간부터 거리 유지";
        }

        static readonly Dictionary<string,string> openings = new Dictionary<string,string>(StringComparer.Ordinal);
        static readonly Dictionary<string,string> titles = new Dictionary<string,string>(StringComparer.Ordinal);

        static List<string> OpeningText(List<string> input) {
            if (input == null) return null;
            List<string> copy = null;
            for (var i = 0; i < input.Count; ++i) {
                string ko;
                if (input[i] == null || !openings.TryGetValue(input[i], out ko)) continue;
                if (copy == null) copy = new List<string>(input);
                copy[i] = ko;
            }
            return copy ?? input;
        }

        static string OrderTitle(string text) {
            string ko;
            return text != null && titles.TryGetValue(text, out ko) ? ko : text;
        }

        static IEnumerable<CodeInstruction> Posture(IEnumerable<CodeInstruction> instructions) {
            var hook = typeof(Entry).GetMethod("PostureText", All);
            foreach (var i in instructions) {
                yield return i;
                if (!Calls(i, State + "CommandRules", "Describe")) continue;
                var parameters = ((MethodInfo)i.operand).GetParameters();
                if (parameters.Length == 1 && parameters[0].ParameterType.FullName == State + "Stance")
                    yield return new CodeInstruction(OpCodes.Call, hook);
            }
        }

        static IEnumerable<CodeInstruction> StoryText(IEnumerable<CodeInstruction> instructions, MethodBase __originalMethod) {
            foreach (var i in instructions) {
                yield return i;
                var f = i.operand as FieldInfo;
                if (i.opcode != OpCodes.Ldfld || f == null) continue;
                bool opening = f.DeclaringType.FullName == Data + "OpeningStory" && f.Name == "situation";
                bool paper = __originalMethod.Name == "Paper" && f.DeclaringType == typeof(ValueTuple<string,List<string>>)
                    && f.Name == "Item2";
                bool title = (f.DeclaringType.FullName == Data + "FirstOrderDefinition" && f.Name == "title")
                    || (f.DeclaringType.FullName == State + "AdmiraltyOrder" && f.Name == "Title");
                if (opening || paper || title)
                    yield return new CodeInstruction(OpCodes.Call, typeof(Entry).GetMethod(title ? "OrderTitle" : "OpeningText", All));
            }
        }

        static void AttachRevival(Assembly dcm) {
            Install("command-posture", h => {
                var t = dcm.GetType(AdmiraltyVm, true);
                foreach (var name in new[]{"FillHanded","MakeOrganigram","StateOf","FillDetailRest"})
                    h.Patch(t.GetMethod(name, All), transpiler:Hook("Posture"));
                h.Patch(t.GetMethods(All).Single(m => m.Name == "FillRow" && m.GetParameters().Length == 4),
                    transpiler:Hook("Posture"));
                var mission = dcm.GetType(Root + "UI.Mission.MissionPanelViewModel", true);
                h.Patch(mission.GetConstructors(All).Single(c => !c.IsStatic), transpiler:Hook("Posture"));
            });
            Install("battle-range", h => h.Patch(dcm.GetType(Root + "UI.Viewer.RowItem", true)
                .GetMethod("set_HoldText", All), prefix:Hook("RangeText")));
            Install("story", h => {
                using (var reader = new StreamReader(typeof(Entry).Assembly.GetManifestResourceStream("story.tsv"), UTF8)) {
                    string line;
                    while ((line = reader.ReadLine()) != null) {
                        var r = line.Split('\t');
                        if (r.Length != 3 || (r[0] != "story.opening" && r[0] != "firstOrder.title"))
                            throw new InvalidDataException("Unknown story row");
                        (r[0] == "story.opening" ? openings : titles).Add(Dec(r[1]), Dec(r[2]));
                    }
                }
                foreach (var pair in new[]{new[]{Sim + "Story","BuildOpening"},new[]{Sim + "BriefingPaper","Paper"},
                    new[]{Sim + "Admiralty","FirstOrderOf"},new[]{Root + "UI.Map.AdmiraltyMarks","Mark"}})
                    h.Patch(dcm.GetType(pair[0], true).GetMethod(pair[1], All), transpiler:Hook("StoryText"));
            });
        }
    }
}
