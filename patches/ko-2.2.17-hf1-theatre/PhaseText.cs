using System;
using System.Globalization;
using System.Reflection;

public static class PhaseText {
    public static MethodInfo DisplayGetter(MethodBase method) {
        if (method.Name != "MarkGiven" || method.DeclaringType.FullName != "DynamicCampaignMod.UI.Strategy.AdmiraltyViewModel"
            || method.Module.ModuleVersionId.ToString() != "5a13d34e-a1ed-413a-b2a0-c15bc3987794") return null;
        return method.DeclaringType.Assembly.GetType("DynamicCampaignMod.UI.Strategy.FactLine", true)
            .GetProperty("Extra").GetGetMethod();
    }

    public static void PhaseExtraPostfix(ref string __result) {
        const string start = "   +";
        const string end = " h given";
        if (__result == null || !__result.StartsWith(start, StringComparison.Ordinal)
            || !__result.EndsWith(end, StringComparison.Ordinal) || __result.Length <= start.Length + end.Length) return;
        string hours = __result.Substring(start.Length, __result.Length - start.Length - end.Length);
        int parsed;
        if (int.TryParse(hours, NumberStyles.None, CultureInfo.InvariantCulture, out parsed))
            __result = "   기한 +" + hours + "시간";
    }
}
