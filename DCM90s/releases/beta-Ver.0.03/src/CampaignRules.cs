using System;
using System.Collections;
using System.Reflection;

namespace SeaPower.UnitUnlock {
    internal static class CampaignRules03 {
        internal static Array ResearchRows(Array rows, string captain) {
            if (rows == null || rows.Length == 0 || String.IsNullOrEmpty(captain)) return rows;
            Type rowType = rows.GetType().GetElementType();
            FieldInfo nation = rowType.GetField("Nation", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            ArrayList own = new ArrayList();
            foreach (object row in rows)
                if (row != null && captain.Equals(nation.GetValue(row))) own.Add(row);
            return own.Count == rows.Length ? rows : own.ToArray(rowType);
        }

        internal static bool GermanStart(int year, string owner, string campaign) {
            return year == 1972 && owner == "Germany" && campaign == "bungalow.atlantic_1972_hold_the_gap";
        }

        internal static object GermanRoster(object rows, string campaign, string owner, int year, FieldInfo unit) {
            IList original = rows as IList;
            if (original == null || !GermanStart(year, owner, campaign)) return rows;
            const string tiger = "dcm90_if_de_tiger";
            bool hasTiger = false;
            bool hasProxy = false;
            foreach (object entry in original) {
                if (entry == null) continue;
                string key = unit.GetValue(entry) as string;
                hasTiger |= key == tiger;
                hasProxy |= key == "ir_ffg_alvand";
            }
            if (!hasProxy) return rows;
            IList result = (IList)Activator.CreateInstance(rows.GetType());
            foreach (object entry in original) {
                if (entry == null || !Object.Equals(unit.GetValue(entry), "ir_ffg_alvand")) {
                    result.Add(entry);
                } else if (!hasTiger) {
                    // A fresh entry lets the native price and hull-name lookups use the Tiger class.
                    object next = Activator.CreateInstance(entry.GetType());
                    foreach (string field in new string[] {"side","nation"}) {
                        FieldInfo attr = entry.GetType().GetField(field);
                        attr.SetValue(next, attr.GetValue(entry));
                    }
                    unit.SetValue(next,tiger);
                    result.Add(next);
                    hasTiger=true;
                }
            }
            return result;
        }
    }
}
